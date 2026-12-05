"""复用OpenAI公开SDK；工具协议参考OpenAI Agents SDK v0.6.5。"""

from dataclasses import dataclass, field
from decimal import Decimal
from hashlib import sha256

from openai import AsyncOpenAI

from app.plugin.module_verify.config import VerifySettings


@dataclass(frozen=True)
class ModelProfile:
    model: str
    base_url: str
    api_key: str = field(repr=False)
    input_price: Decimal | None = None
    output_price: Decimal | None = None

    def public(self) -> dict:
        return {"model": self.model, "endpoint_hash": sha256(self.base_url.encode()).hexdigest(),
                "priced": self.priced, "configured": bool(self.model and self.api_key and self.base_url)}

    @property
    def priced(self) -> bool:
        return self.input_price is not None and self.output_price is not None and self.input_price >= 0 and self.output_price >= 0


def model_profiles(config: VerifySettings) -> list[ModelProfile]:
    from app.config.setting import settings

    values = [(settings.OPENAI_MODEL, settings.OPENAI_BASE_URL, settings.OPENAI_API_KEY)]
    if config.backup_model:
        values.append((config.backup_model, config.backup_base_url, config.backup_api_key.get_secret_value()))
    profiles = []
    for model, url, key in values:
        prices = config.model_prices.get(model)
        profiles.append(ModelProfile(model=model, base_url=url, api_key=key,
                                     input_price=prices[0] if prices else None, output_price=prices[1] if prices else None))
    return profiles


class ModelProvider:
    async def request(self, profile: ModelProfile, messages: list[dict], tools: list[dict], output_tokens: int, timeout: float):
        # 不使用SDK内置重试，避免不可见的重复计费及预算绕过。
        async with AsyncOpenAI(api_key=profile.api_key, base_url=profile.base_url, timeout=timeout, max_retries=0) as client:
            return await client.chat.completions.create(
                model=profile.model, messages=messages, tools=tools, tool_choice="auto",
                parallel_tool_calls=False, max_tokens=output_tokens, temperature=0,
                response_format={"type": "json_object"},
            )
