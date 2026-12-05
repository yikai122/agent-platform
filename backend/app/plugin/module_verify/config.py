"""名单核验插件配置。

优先级：环境变量 ``VERIFY_*`` > ``backend/env/.env.<ENVIRONMENT>`` > 本文默认值。
作业启动时通过 ``snapshot()`` 落配置快照，保证单作业内阈值不变。
"""

from __future__ import annotations

import os
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.config.path_conf import BASE_DIR, ENV_DIR

DEFAULT_DATA_DIR = BASE_DIR / "data" / "gleif"


class VerifySettings(BaseSettings):
    """插件级配置，不写入脚手架 setting.py。"""

    model_config = SettingsConfigDict(
        env_prefix="VERIFY_",
        env_file=ENV_DIR / f".env.{os.getenv('ENVIRONMENT')}",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ── 规则内核（requirements §4.0.5）──
    auto_threshold: float = Field(default=0.92, ge=0.0, le=1.0)
    multi_threshold: float = Field(default=0.75, ge=0.0, le=1.0)
    auto_gap: float = Field(default=0.03, ge=0.0, le=1.0)
    max_candidates: int = Field(default=50, ge=1)
    rule_version: str = "r2"

    # ── 参考数据（GLEIF 黄金副本）──
    data_dir: str = str(DEFAULT_DATA_DIR)
    jurisdictions: str = "CN,HK,TW,MO,SG,US,GB,JP,KR"
    candidate_limit: int = Field(default=200, ge=1, le=2000)

    # ── 低频抓取 ──
    metadata_url: str = "https://leidata.gleif.org/api/v1/concatenated-files/lei2"
    request_interval_seconds: float = Field(default=5.0, ge=0.0)
    request_timeout_seconds: float = Field(default=120.0, gt=0)
    download_stall_seconds: float = Field(default=30.0, gt=0)
    download_retries: int = Field(default=3, ge=0, le=10)
    user_agent: str = "agent-platform-verify/0.1 (GLEIF LEI golden copy; low-frequency)"

    # 核验运行配置独立于脚手架AI会话；主模型复用受控OPENAI_*配置。
    agent_enabled: bool = True
    max_model_calls: int = Field(default=4, ge=1, le=20)
    max_tool_calls: int = Field(default=2, ge=1, le=20)
    max_tokens: int = Field(default=6000, ge=512, le=100000)
    max_output_tokens: int = Field(default=512, ge=64, le=4096)
    input_window: int = Field(default=4000, ge=512, le=100000)
    timeout_seconds: float = Field(default=30, gt=0, le=300)
    tool_timeout_seconds: float = Field(default=3, gt=0, le=30)
    observation_limit: int = Field(default=10, ge=1, le=50)
    observation_chars: int = Field(default=4000, ge=256, le=20000)
    requests_per_minute: int = Field(default=5, ge=1, le=100)
    run_budget_usd: Decimal | None = Field(default=None, gt=0)
    daily_budget_usd: Decimal | None = Field(default=None, gt=0)
    model_prices: dict[str, tuple[Decimal, Decimal]] = Field(default_factory=dict)
    backup_model: str = ""
    backup_base_url: str = ""
    backup_api_key: SecretStr = Field(default=SecretStr(""), exclude=True)
    executor_enabled: bool = True
    executor_poll_seconds: float = Field(default=1, ge=0.05, le=10)

    @property
    def data_path(self) -> Path:
        """参考数据目录（快照 zip、索引与 manifest 都在这里）。"""
        return Path(self.data_dir).expanduser()

    @property
    def jurisdiction_set(self) -> frozenset[str]:
        """解析辖区白名单；留空表示不做辖区裁剪。"""
        items = {item.strip().upper() for item in self.jurisdictions.split(",") if item.strip()}
        return frozenset(items)

    def snapshot(self) -> dict[str, Any]:
        """进作业快照的字段子集（不含路径与网络参数）。"""
        return {
            "auto_threshold": self.auto_threshold,
            "multi_threshold": self.multi_threshold,
            "auto_gap": self.auto_gap,
            "max_candidates": self.max_candidates,
            "rule_version": self.rule_version,
            "jurisdictions": ",".join(sorted(self.jurisdiction_set)),
            "agent_enabled": self.agent_enabled,
            "max_model_calls": self.max_model_calls,
            "max_tool_calls": self.max_tool_calls,
            "max_tokens": self.max_tokens,
            "max_output_tokens": self.max_output_tokens,
            "input_window": self.input_window,
            "timeout_seconds": self.timeout_seconds,
            "tool_timeout_seconds": self.tool_timeout_seconds,
            "observation_limit": self.observation_limit,
            "observation_chars": self.observation_chars,
            "run_budget_usd": str(self.run_budget_usd) if self.run_budget_usd is not None else None,
            "daily_budget_usd": str(self.daily_budget_usd) if self.daily_budget_usd is not None else None,
            "model_prices": {key: [str(value) for value in rates] for key, rates in sorted(self.model_prices.items())},
        }


@lru_cache
def get_verify_settings() -> VerifySettings:
    """进程内单例；测试可用 ``get_verify_settings.cache_clear()`` 重置。"""
    return VerifySettings()
