"""受控 Agent 运行时契约：Observation、上下文裁剪、工具协议与降级。

全部用内存替身驱动（stub provider / ledger / emit），不访问数据库与外部模型；
真实 Function calling 关联需在模型预算配置后另行验证。
"""

from __future__ import annotations

import asyncio
import json
import time
from decimal import Decimal

import pytest

from app.plugin.module_verify.budget import BudgetExhausted
from app.plugin.module_verify.config import VerifySettings
from app.plugin.module_verify.runtime.provider import ModelProfile
from app.plugin.module_verify.runtime.runner import execute_verification, model_messages, token_bound
from app.plugin.module_verify.runtime.tools import definitions, observe, validate_action
from app.plugin.module_verify.samples import SampleReferenceAdapter
from app.plugin.module_verify.schema import VerificationInput

AGENT_INPUT = VerificationInput(name="Examplx Acme Ltd", country="US")


def _config(**overrides) -> VerifySettings:
    """预算与价格齐备的受控配置；用例可覆盖单项阈值。"""
    base = {
        "agent_enabled": True,
        "run_budget_usd": Decimal("1"),
        "daily_budget_usd": Decimal("1"),
        "max_model_calls": 4,
        "max_tool_calls": 2,
        "max_tokens": 6000,
        "max_output_tokens": 512,
        "input_window": 4000,
        "timeout_seconds": 30,
        "tool_timeout_seconds": 1.0,
        "observation_limit": 10,
        "observation_chars": 4000,
    }
    base.update(overrides)
    return VerifySettings(_env_file=None, **base)


def _profile() -> ModelProfile:
    return ModelProfile(
        model="stub-model",
        base_url="https://stub.invalid",
        api_key="stub-key",
        input_price=Decimal("0.000001"),
        output_price=Decimal("0.000002"),
    )


class _Function:
    def __init__(self, name: str, arguments: str):
        self.name, self.arguments = name, arguments


class _ToolCall:
    def __init__(self, call_id: str, name: str, arguments: str, call_type: str = "function"):
        self.id, self.type, self.function = call_id, call_type, _Function(name, arguments)


class _Message:
    def __init__(self, tool_calls=None, content=None):
        self.tool_calls, self.content = tool_calls, content


class _Choice:
    def __init__(self, message):
        self.message = message


class _Usage:
    def __init__(self, prompt_tokens, completion_tokens):
        self.prompt_tokens, self.completion_tokens = prompt_tokens, completion_tokens


class _Response:
    def __init__(self, choices, usage):
        self.choices, self.usage = choices, usage


def _call(call_id="call-1", name="search_entities", arguments='{"query": "acme"}', call_type="function") -> _ToolCall:
    return _ToolCall(call_id, name, arguments, call_type)


def _response(tool_calls=None, content=None, prompt_tokens=10, completion_tokens=5) -> _Response:
    return _Response([_Choice(_Message(tool_calls=tool_calls, content=content))], _Usage(prompt_tokens, completion_tokens))


class _Provider:
    """按顺序返回预置响应；抛出的异常按原样传播。"""

    def __init__(self, responses):
        self.responses, self.calls = list(responses), 0

    async def request(self, profile, messages, tools, output_tokens, timeout):
        self.calls += 1
        item = self.responses.pop(0) if self.responses else _response()
        if isinstance(item, Exception):
            raise item
        return item


class _Ledger:
    """记录 reserve/settle 调用；可指定 reserve 抛出的预算异常。"""

    def __init__(self, fail_reserve: Exception | None = None):
        self.reserved, self.settled, self.fail_reserve = [], [], fail_reserve

    async def reserve(self, profile, input_bound, output_bound):
        if self.fail_reserve:
            raise self.fail_reserve
        call_id = f"ledger-{len(self.reserved) + 1}"
        self.reserved.append({"call_id": call_id, "input_bound": input_bound, "output_bound": output_bound})
        return call_id

    async def settle(self, call_id, profile, input_tokens, output_tokens, error=None):
        self.settled.append({"call_id": call_id, "input_tokens": input_tokens, "output_tokens": output_tokens, "error": error})


class _Events:
    def __init__(self):
        self.items = []

    async def __call__(self, phase, payload):
        self.items.append((phase, payload))

    def phases(self) -> list[str]:
        return [phase for phase, _ in self.items]

    def payload(self, phase: str) -> dict:
        return next(payload for name, payload in self.items if name == phase)


def _run(config=None, provider=None, ledger=None, adapter=None, inject_tool_failure=False):
    """执行一次受控核验并返回结果、事件与账本。"""
    events = _Events()
    ledger = ledger or _Ledger()
    provider = provider or _Provider([])
    result = asyncio.run(
        execute_verification(
            AGENT_INPUT,
            adapter or SampleReferenceAdapter(),
            config or _config(),
            [_profile()],
            ledger,
            events,
            provider=provider,
            inject_tool_failure=inject_tool_failure,
        )
    )
    return result, events, ledger, provider


# ── Observation ──────────────────────────────────────────────────────────────


def test_observation_success_carries_call_id_and_evidence_ids() -> None:
    """有结果时状态为 success，保留调用 ID、证据 ID 与保留计数。"""
    observation, entities = asyncio.run(observe(SampleReferenceAdapter(), "search_entities", {"query": "Example Acme"}, "call-1", _config()))
    assert observation["status"] == "success"
    assert observation["tool_call_id"] == "call-1"
    assert observation["source"] == "synthetic-demo-v2"
    assert observation["error_code"] is None
    assert observation["truncated"] is False
    assert observation["items"]
    assert all(item["evidence_id"] == f"synthetic-demo-v2:{item['lei']}" for item in observation["items"])
    assert observation["retained_count"] == len(observation["items"]) == len(entities)


def test_observation_empty_is_distinct_from_error() -> None:
    """无结果时状态为 empty，不产生条目也不报错。"""
    observation, entities = asyncio.run(observe(SampleReferenceAdapter(), "search_entities", {"query": "zzzz"}, "call-2", _config()))
    assert observation["status"] == "empty"
    assert observation["items"] == []
    assert observation["error_code"] is None
    assert entities == []


def test_observation_error_on_injected_tool_failure() -> None:
    """工具异常时状态为 error 并带错误码，不返回条目。"""
    observation, entities = asyncio.run(observe(SampleReferenceAdapter(), "search_entities", {"query": "acme"}, "call-3", _config(), True))
    assert observation["status"] == "error"
    assert observation["error_code"] == "TOOL_ERROR"
    assert observation["items"] == []
    assert entities == []


def test_observation_timeout_is_reported_as_tool_timeout() -> None:
    """工具超过时限时返回 TOOL_TIMEOUT，不阻塞整体执行。"""

    class _SlowAdapter(SampleReferenceAdapter):
        def search(self, name, country=None, limit=200):
            time.sleep(0.5)
            return []

    observation, _ = asyncio.run(observe(_SlowAdapter(), "search_entities", {"query": "acme"}, "call-4", _config(tool_timeout_seconds=0.05)))
    assert observation["status"] == "error"
    assert observation["error_code"] == "TOOL_TIMEOUT"


def test_observation_truncates_to_observation_limit() -> None:
    """超过观察条数上限时截断，并只回填已保留证据。"""
    observation, entities = asyncio.run(observe(SampleReferenceAdapter(), "search_entities", {"query": "Example"}, "call-5", _config(observation_limit=1)))
    assert observation["status"] == "success"
    assert observation["retained_count"] == 1
    assert observation["truncated"] is True
    assert len(entities) == 1


def test_observation_truncates_to_character_window() -> None:
    """超过字符窗口时截断，保留计数与回填实体一致。"""
    observation, entities = asyncio.run(observe(SampleReferenceAdapter(), "search_entities", {"query": "Example"}, "call-6", _config(observation_chars=256)))
    assert observation["status"] == "success"
    assert observation["truncated"] is True
    assert observation["retained_count"] == len(observation["items"]) == len(entities)


def _valid_lei(prefix18: str) -> str:
    """按 ISO 7064 MOD 97-10 生成校验位，得到格式与校验均有效的 LEI。"""
    digits = "".join(str(ord(char) - 55) if char.isalpha() else char for char in f"{prefix18}00")
    return f"{prefix18}{98 - int(digits) % 97:02d}"


def test_observation_get_entity_uses_snapshot_evidence() -> None:
    """按 LEI 读取时证据 ID 指向快照来源，未知 LEI 视为 empty。"""
    found, _ = asyncio.run(observe(SampleReferenceAdapter(), "get_entity", {"lei": "529900T8BM49AURSDO55"}, "call-7", _config()))
    assert found["status"] == "success"
    assert found["items"][0]["evidence_id"] == "synthetic-demo-v2:529900T8BM49AURSDO55"
    absent = _valid_lei("TESTLEI00000000000")
    missing, _ = asyncio.run(observe(SampleReferenceAdapter(), "get_entity", {"lei": absent}, "call-8", _config()))
    assert missing["status"] == "empty"
    assert missing["items"] == []


# ── 上下文裁剪 ───────────────────────────────────────────────────────────────


def _pairs(count: int) -> list[list[dict]]:
    return [
        [
            {"role": "assistant", "content": None, "tool_calls": [{"id": f"c{index}", "type": "function", "function": {"name": "search_entities", "arguments": "{}"}}]},
            {"role": "tool", "tool_call_id": f"c{index}", "content": "x" * 500},
        ]
        for index in range(count)
    ]


FIXED = [{"role": "system", "content": "system"}, {"role": "user", "content": "user"}]


def test_context_window_drops_oldest_pairs_and_keeps_pairing() -> None:
    """超出窗口时丢弃最早的成对消息，assistant 与 tool 始终成对。"""
    pairs = _pairs(4)
    limit = token_bound(FIXED + pairs[-1], definitions()) + 50
    messages, dropped = model_messages(FIXED, pairs, definitions(), limit)
    assert dropped == 3
    assert messages[:2] == FIXED
    assert len(messages) == 2 + 2
    assert messages[2]["role"] == "assistant"
    assert messages[3]["role"] == "tool"
    assert messages[2]["tool_calls"][0]["id"] == messages[3]["tool_call_id"] == "c3"


def test_context_window_keeps_everything_within_limit() -> None:
    """窗口充足时不丢弃任何历史。"""
    messages, dropped = model_messages(FIXED, _pairs(3), definitions(), 10_000_000)
    assert dropped == 0
    assert len(messages) == 2 + 6


def test_context_window_rejects_single_pair_over_limit() -> None:
    """单对消息仍超窗时按预算耗尽终止，不截断半个动作。"""
    with pytest.raises(BudgetExhausted) as excinfo:
        model_messages(FIXED, _pairs(1), definitions(), 10)
    assert str(excinfo.value) == "AGENT_BUDGET_EXHAUSTED"


# ── 工具协议 ─────────────────────────────────────────────────────────────────


def test_validate_action_accepts_whitelisted_tool() -> None:
    """白名单工具与合法参数返回工具名与解析后的参数。"""
    assert validate_action(_call()) == ("search_entities", {"query": "acme"})


@pytest.mark.parametrize(
    ("call", "reason"),
    [
        (_call(name="run_sql"), "AGENT_SECURITY_REJECTED"),
        (_call(name="fetch_url"), "AGENT_SECURITY_REJECTED"),
        (_call(call_type="custom"), "AGENT_OUTPUT_INVALID"),
        (_call(call_id=""), "AGENT_OUTPUT_INVALID"),
        (_call(call_id="x" * 129), "AGENT_OUTPUT_INVALID"),
        (_call(arguments="x" * 4097), "AGENT_OUTPUT_INVALID"),
        (_call(arguments='{"query": ""}'), "AGENT_OUTPUT_INVALID"),
        (_call(arguments='{"query": "acme", "limit": 5}'), "AGENT_OUTPUT_INVALID"),
        (_call(name="get_entity", arguments='{"lei": "529900T8BM49AURSDO56"}'), "AGENT_OUTPUT_INVALID"),
    ],
    ids=["sql", "http", "bad-type", "missing-id", "long-id", "long-args", "empty-query", "extra-field", "bad-lei"],
)
def test_validate_action_rejects_unsafe_or_malformed_calls(call, reason) -> None:
    """越权工具、伪调用与畸形参数均被拒绝并给出对应原因码。"""
    with pytest.raises(ValueError) as excinfo:
        validate_action(call)
    assert str(excinfo.value) == reason


# ── 受控循环与降级 ───────────────────────────────────────────────────────────


def test_missing_budget_configuration_makes_zero_model_calls() -> None:
    """预算或价格未配置时不调用模型，直接以基线收尾。"""
    result, events, ledger, provider = _run(config=_config(run_budget_usd=None))
    assert result["public"]["termination_reason"] == "MODEL_NOT_CONFIGURED"
    assert provider.calls == 0
    assert ledger.reserved == []
    assert result["public"]["agent_used"] is False
    assert result["public"]["final"] == result["public"]["baseline"]
    assert "model" not in events.phases()


def test_multiple_tool_calls_in_one_turn_are_rejected() -> None:
    """单轮多个动作被拒绝，判定保持基线且不执行任何工具。"""
    provider = _Provider([_response(tool_calls=[_call("c1"), _call("c2")])])
    result, _events, _ledger, _provider = _run(provider=provider)
    assert result["public"]["termination_reason"] == "AGENT_OUTPUT_INVALID"
    assert result["tool_calls"] == 0
    assert result["public"]["final"] == result["public"]["baseline"]


def test_unknown_tool_is_security_rejected() -> None:
    """越权工具名按安全拒绝处理，判定保持基线。"""
    provider = _Provider([_response(tool_calls=[_call("c1", name="run_sql", arguments="{}")])])
    result, _events, _ledger, _provider = _run(provider=provider)
    assert result["public"]["termination_reason"] == "AGENT_SECURITY_REJECTED"
    assert result["tool_calls"] == 0
    assert result["public"]["final"] == result["public"]["baseline"]


def test_repeated_action_is_loop_detected() -> None:
    """同一动作重复提出时判定为循环并停止。"""
    provider = _Provider([_response(tool_calls=[_call("c1")]), _response(tool_calls=[_call("c2")])])
    result, _events, _ledger, _provider = _run(provider=provider)
    assert result["public"]["termination_reason"] == "AGENT_LOOP_DETECTED"
    assert result["tool_calls"] == 1
    assert result["public"]["final"] == result["public"]["baseline"]


def test_tool_error_falls_back_to_baseline() -> None:
    """工具失败时以错误码终止，最终判定不劣于基线。"""
    provider = _Provider([_response(tool_calls=[_call("c1")])])
    result, events, _ledger, _provider = _run(provider=provider, inject_tool_failure=True)
    assert result["public"]["termination_reason"] == "TOOL_ERROR"
    assert result["public"]["final"] == result["public"]["baseline"]
    assert events.payload("tool")["observation"]["error_code"] == "TOOL_ERROR"


def test_non_retryable_model_error_records_unknown_usage() -> None:
    """不可重试的模型错误立即终止，用量按未知记账并回落基线。"""
    import httpx
    from openai import APIStatusError

    failure = APIStatusError(
        "bad request",
        response=httpx.Response(400, request=httpx.Request("POST", "https://stub.invalid/v1/chat/completions")),
        body=None,
    )
    provider = _Provider([failure])
    result, events, ledger, _provider = _run(provider=provider)
    assert provider.calls == 1
    assert result["public"]["termination_reason"] == "MODEL_UNAVAILABLE"
    assert result["public"]["final"] == result["public"]["baseline"]
    assert ledger.settled[0]["input_tokens"] is None
    assert ledger.settled[0]["output_tokens"] is None
    assert ledger.settled[0]["error"] == "MODEL_UNAVAILABLE"
    assert events.payload("fallback")["usage_unknown"] is True


def test_retryable_model_error_retries_until_step_limit() -> None:
    """可重试错误按上限重试，每次失败都按未知用量记账，判定保持基线。"""
    from openai import APIConnectionError

    provider = _Provider([APIConnectionError(request=None), APIConnectionError(request=None)])
    result, _events, ledger, _provider = _run(config=_config(max_model_calls=2, max_tokens=100000), provider=provider)
    assert provider.calls == 2
    assert len(ledger.settled) == 2
    assert all(entry["input_tokens"] is None and entry["error"] == "MODEL_UNAVAILABLE" for entry in ledger.settled)
    assert result["public"]["termination_reason"] == "AGENT_STEP_LIMIT_REACHED"
    assert result["public"]["final"] == result["public"]["baseline"]


def test_missing_usage_marks_usage_unavailable() -> None:
    """模型未返回可用量时按 USAGE_UNAVAILABLE 终止，不虚报零用量。"""
    provider = _Provider([_response(tool_calls=None, content=None, prompt_tokens=None, completion_tokens=None)])
    result, _events, ledger, _provider = _run(provider=provider)
    assert result["public"]["termination_reason"] == "USAGE_UNAVAILABLE"
    assert ledger.settled[0]["input_tokens"] is None
    assert result["public"]["final"] == result["public"]["baseline"]


def test_suggestion_requires_observed_evidence() -> None:
    """引用未观察证据的建议被拒绝，判定保持基线。"""
    advice = json.dumps(
        {
            "candidate_leis": ["529900T8BM49AURSDO55"],
            "recommendation": "candidate_found",
            "reason": "同名候选",
            "evidence_ids": ["synthetic-demo-v2:00000000000000000000"],
            "next_step": "人工复核",
        },
        ensure_ascii=False,
    )
    provider = _Provider([_response(content=advice)])
    result, _events, _ledger, _provider = _run(provider=provider)
    assert result["public"]["termination_reason"] == "AGENT_OUTPUT_INVALID"
    assert result["public"]["suggestion"] is None
    assert result["public"]["final"] == result["public"]["baseline"]


def test_budget_exhausted_keeps_baseline() -> None:
    """预算在调用前被拒绝时以预算原因码终止，判定保持基线。"""
    ledger = _Ledger(fail_reserve=BudgetExhausted("AGENT_BUDGET_EXHAUSTED"))
    result, _events, _ledger, provider = _run(ledger=ledger)
    assert result["public"]["termination_reason"] == "AGENT_BUDGET_EXHAUSTED"
    assert provider.calls == 0
    assert result["public"]["final"] == result["public"]["baseline"]


def test_step_limit_stops_further_model_calls() -> None:
    """达到模型调用上限后停止，最终判定保持基线。"""
    provider = _Provider([_response(tool_calls=[_call("c1")]), _response(tool_calls=[_call("c2")])])
    result, _events, _ledger, _provider = _run(config=_config(max_model_calls=1), provider=provider)
    assert result["public"]["termination_reason"] == "AGENT_STEP_LIMIT_REACHED"
    assert provider.calls == 1
    assert result["public"]["final"] == result["public"]["baseline"]
