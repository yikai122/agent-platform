"""静态回放：仅消费已保存证据，无模型、参考库或业务写入依赖。"""

from dataclasses import asdict

from app.plugin.module_verify.kernel.decide import Thresholds, decide
from app.plugin.module_verify.kernel.match import Candidate, rank_candidates
from app.plugin.module_verify.schema import DecisionSchema, VerificationInput


def replay(evidence: dict | None) -> dict:
    required = {"schema_version", "rule_version", "input", "limits", "candidates", "data_available", "data_quality_valid", "expected"}
    if not isinstance(evidence, dict):
        return {"complete": False, "reason": "TRACE_MISSING", "missing": sorted(required), "consistent": None}
    missing = sorted(required - set(evidence))
    if missing:
        return {"complete": False, "reason": "TRACE_MISSING", "missing": missing, "consistent": None}
    if evidence["schema_version"] != "trace-v2" or evidence["rule_version"] != "r2":
        return {"complete": False, "reason": "TRACE_MISSING", "missing": ["matching_rule_version"], "consistent": None}
    try:
        raw = VerificationInput.model_validate(evidence["input"])
        expected = DecisionSchema.model_validate(evidence["expected"]).model_dump()
        if set(evidence["limits"]) != {"auto", "multi", "gap", "max_candidates"}:
            raise ValueError("规则配置不完整")
        if any(type(evidence[key]) is not bool for key in ("data_available", "data_quality_valid")):
            raise ValueError("数据状态无效")
        fields = {"lei", "name", "jurisdiction", "source", "status", "verified"}
        if any(set(item) != fields | {"score"} for item in evidence["candidates"]):
            raise ValueError("候选证据不完整")
        limits = Thresholds(**evidence["limits"])
        candidates = rank_candidates(raw.name, [Candidate(**{key: item[key] for key in fields}) for item in evidence["candidates"]])
        actual = asdict(decide(raw.name, raw.country, candidates, limits, raw_lei=raw.lei,
                               data_available=evidence["data_available"], data_quality_valid=evidence["data_quality_valid"]))
    except (ValueError, TypeError, KeyError):
        return {"complete": False, "reason": "TRACE_MISSING", "missing": ["valid_evidence"], "consistent": None}
    differences = {key: {"expected": value, "actual": actual.get(key)} for key, value in expected.items() if actual.get(key) != value}
    saved_scores = [(item["lei"], item["score"]) for item in evidence["candidates"]]
    actual_scores = [(item.candidate.lei, item.score) for item in candidates]
    if saved_scores != actual_scores:
        differences["candidate_scores"] = {"expected": saved_scores, "actual": actual_scores}
    return {"complete": True, "consistent": not differences, "reason": "REPLAY_MISMATCH" if differences else "matched",
            "differences": differences, "actual": actual, "external_calls": 0, "business_writes": 0}
