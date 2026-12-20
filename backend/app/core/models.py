"""标准化数据模型：所有 provider 都必须返回带元数据的 DataEnvelope。"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class DataStatus(str, Enum):
    REALTIME = "realtime"
    DELAYED = "delayed"
    HISTORICAL = "historical"
    SYNTHETIC_DEMO = "synthetic_demo"
    UNAVAILABLE = "unavailable"


class DataType(str, Enum):
    """数据类型标注：禁止把模拟数据冒充真实行情。"""
    REAL_MARKET = "real_market_quotes"
    OPEN_BENCHMARK = "open_benchmark_dataset"
    SIMULATED_OHLCV = "simulated_ohlcv"
    LOCAL_RESEARCH_SNAPSHOT = "local_research_snapshot"
    NONE = "none"


@dataclass
class Quote:
    code: str            # 6 位代码，如 600519
    exchange: str        # sh / sz / bj
    name: str
    price: float
    prev_close: float
    open: float
    high: float
    low: float
    change: float
    pct_change: float
    volume: float        # 手
    amount: float        # 元
    turnover_rate: float | None = None
    pe_ratio: float | None = None
    total_market_cap: float | None = None   # 亿元
    limit_up: float | None = None
    limit_down: float | None = None
    quote_time: str = ""


@dataclass
class DailyBar:
    code: str
    trade_date: str      # YYYY-MM-DD
    open: float
    close: float
    high: float
    low: float
    volume: float        # 手
    amount: float | None = None
    adjust: str = "qfq"  # qfq / hfq / none


@dataclass
class DataEnvelope:
    data: Any
    status: DataStatus
    source: str
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    warnings: list[str] = field(default_factory=list)
    reason: str | None = None
    license_note: str = ""
    #: Phase 2 数据治理标注
    data_type: DataType = DataType.NONE
    date_range: dict[str, str] = field(default_factory=lambda: {"start": "", "end": ""})
    public_display_allowed: bool = False

    @property
    def ok(self) -> bool:
        return self.status is not DataStatus.UNAVAILABLE

    @staticmethod
    def unavailable(source: str, reason: str) -> "DataEnvelope":
        return DataEnvelope(data=None, status=DataStatus.UNAVAILABLE, source=source, reason=reason)


@dataclass
class ProviderHealth:
    name: str
    available: bool
    detail: str
    checked_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
