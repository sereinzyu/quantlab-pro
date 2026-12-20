"""统一数据源适配层接口与四类可插拔角色。

Phase 2 数据治理要求：
  - 每个 provider 必须声明 role / data_type / public_display_allowed / 覆盖范围；
  - 公网演示只允许加载 public_display_allowed=True 的 provider（registry 强制 fail-closed）；
  - 所有响应带来源、数据类型、时间范围、更新时间、授权说明，禁止把模拟数据冒充真实行情。
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Enum

from app.core.models import DataEnvelope, DataType, ProviderHealth

__all__ = ["MarketDataProvider", "ProviderRole", "DataType"]


class ProviderRole(str, Enum):
    """四类数据源角色，对应需求中的可插拔架构。"""
    AUTHORIZED_MARKET_DATA = "authorized_market_data"   # 已获明确公开展示授权的实时/延迟行情
    HISTORICAL_DATASET = "historical_dataset"            # 开放基准历史数据集（本地研究）
    DEMO = "demo"                                        # 明确标注的模拟 OHLCV（公网演示）
    LOCAL_RESEARCH = "local_research"                    # 本地研究用真实行情（禁止公网发布）


class MarketDataProvider(ABC):
    """所有 provider 的公共契约。"""

    name: str = "base"
    role: ProviderRole = ProviderRole.DEMO
    data_type: DataType = DataType.NONE
    license_note: str = ""
    #: 是否允许把该 provider 的数据自动发布到公网演示环境
    public_display_allowed: bool = False
    #: 覆盖时间范围 [start, end]，ISO 日期；无数据用空字符串
    date_range: tuple[str, str] = ("", "")
    #: 每项能力声明是否真实可用；不允许静默假装有数据
    capabilities: dict[str, bool] = {}

    @abstractmethod
    def health(self) -> ProviderHealth: ...

    @abstractmethod
    def fetch_quotes(self, codes: list[str]) -> DataEnvelope: ...

    @abstractmethod
    def fetch_daily_bars(self, code: str, start: str, end: str,
                         adjust: str = "qfq") -> DataEnvelope: ...

    def universe(self) -> dict[str, str]:
        """研究标的池 code -> name。非全市场清单，必须如实标注。"""
        return {}

    def index_codes(self) -> list[str]:
        return []

    def manifest(self) -> dict:
        """对外公开的数据清单：来源、类型、范围、更新时间、授权与隔离状态。"""
        return {
            "name": self.name,
            "role": self.role.value,
            "data_type": self.data_type.value,
            "source": self.describe().get("source", self.name),
            "date_range": {"start": self.date_range[0], "end": self.date_range[1]},
            "public_display_allowed": self.public_display_allowed,
            "license_note": self.license_note,
            "capabilities": dict(self.capabilities),
            "universe_size": len(self.universe()),
        }

    def describe(self) -> dict:
        return {"name": self.name, "role": self.role.value,
                "data_type": self.data_type.value,
                "public_display_allowed": self.public_display_allowed,
                "license_note": self.license_note,
                "source": self.name,
                "date_range": {"start": self.date_range[0], "end": self.date_range[1]},
                "capabilities": dict(self.capabilities)}
