"""名单核验插件配置。

优先级：环境变量 ``VERIFY_*`` > ``backend/env/.env.<ENVIRONMENT>`` > 本文默认值。
作业启动时通过 ``snapshot()`` 落配置快照，保证单作业内阈值不变。
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field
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
    rule_version: str = "r1"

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
            "jurisdictions": sorted(self.jurisdiction_set),
        }


@lru_cache
def get_verify_settings() -> VerifySettings:
    """进程内单例；测试可用 ``get_verify_settings.cache_clear()`` 重置。"""
    return VerifySettings()
