"""统一数据源适配层接口。"""
from __future__ import annotations
from abc import ABC, abstractmethod
from app.core.models import DataEnvelope, ProviderHealth


class MarketDataProvider(ABC):
    name: str = "base"
    license_note: str = ""
    #: 每项能力声明是否真实可用；不允许静默假装有数据
    capabilities: dict[str, bool] = {}

    @abstractmethod
    def health(self) -> ProviderHealth: ...

    @abstractmethod
    def fetch_quotes(self, codes: list[str]) -> DataEnvelope: ...

    @abstractmethod
    def fetch_daily_bars(self, code: str, start: str, end: str,
                         adjust: str = "qfq") -> DataEnvelope: ...

    def describe(self) -> dict:
        return {"name": self.name, "license_note": self.license_note,
                "capabilities": dict(self.capabilities)}
