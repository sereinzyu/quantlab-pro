"""API 请求/响应模型（Pydantic v2）。"""
from __future__ import annotations
from pydantic import BaseModel, Field


class QuoteOut(BaseModel):
    code: str
    name: str
    exchange: str
    price: float
    prev_close: float
    open: float
    high: float
    low: float
    change: float
    pct_change: float
    volume: float
    amount: float
    turnover_rate: float | None = None
    pe_ratio: float | None = None
    total_market_cap: float | None = None
    limit_up: float | None = None
    limit_down: float | None = None
    quote_time: str = ""


class EnvelopeOut(BaseModel):
    ok: bool
    status: str
    source: str
    updated_at: str
    license_note: str = ""
    warnings: list[str] = []
    reason: str | None = None
    data: object = None
    #: Phase 2 数据治理标注：类型、覆盖时间范围、是否允许公开展示
    data_type: str = "none"
    date_range: dict[str, str] = {"start": "", "end": ""}
    public_display_allowed: bool = False


class BarOut(BaseModel):
    code: str
    trade_date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    amount: float | None = None
    adjust: str
    source: str | None = None


class SearchResult(BaseModel):
    code: str
    name: str
    exchange: str
    is_index: bool


class SyncRequest(BaseModel):
    code: str = Field(default="600519", pattern=r"^[0-9]{6}$")
    start: str = "2025-01-01"
    end: str = "2026-12-31"
