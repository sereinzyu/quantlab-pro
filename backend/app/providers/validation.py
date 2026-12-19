"""数据校验：无效代码、空数据、格式异常、重复、非交易日、价格非法。"""
from __future__ import annotations
import re
from datetime import date, datetime
from app.core.models import DailyBar, Quote

CODE_RE = re.compile(r"^(60|68|00|30|39|8[0-9]|4[0-9])[0-9]{4}$")
#: 指数代码与交易所的显式映射（000001 在上交所为上证指数、在深交所为平安银行，存在歧义）
INDEX_EXCHANGE = {"000001": "sh", "000688": "sh", "399001": "sz", "399006": "sz"}


def normalize_code(code: str) -> str:
    c = (code or "").strip().lower()
    for prefix in ("sh", "sz", "bj"):
        if c.startswith(prefix):
            c = c[len(prefix):].lstrip(".")
    c = c.split(".")[0]
    if not CODE_RE.match(c):
        raise ValueError(f"无效的 A 股代码: {code!r}")
    return c


def exchange_of(code: str) -> str:
    c = normalize_code(code)
    if c in INDEX_EXCHANGE:
        return INDEX_EXCHANGE[c]
    if c.startswith("68"):
        return "sh"   # 科创板
    if c.startswith("60"):
        return "sh"
    if c.startswith(("8", "4")):
        return "bj"   # 北交所
    return "sz"


def market_code(code: str) -> str:
    return exchange_of(code) + normalize_code(code)


def is_trading_day(d: date) -> bool:
    """周末判定；A 股节假日需以交易日历数据为准，这里不做臆测。"""
    return d.weekday() < 5


def validate_quote(q: Quote) -> list[str]:
    errs: list[str] = []
    try:
        normalize_code(q.code)
    except ValueError as e:
        errs.append(str(e))
    for k in ("price", "prev_close", "open", "high", "low"):
        v = getattr(q, k)
        if v is None or v <= 0:
            errs.append(f"{k} 非正或缺失: {v}")
    if q.high and q.low and q.high < q.low:
        errs.append("最高价低于最低价")
    if not q.name:
        errs.append("股票名称为空")
    return errs


def validate_bars(bars: list[DailyBar]) -> tuple[list[DailyBar], list[str]]:
    """返回 (去重且按日期升序的合法数据, 问题描述)。"""
    issues: list[str] = []
    seen: set[str] = set()
    out: list[DailyBar] = []
    for b in bars:
        try:
            datetime.strptime(b.trade_date, "%Y-%m-%d")
        except (ValueError, TypeError):
            issues.append(f"非法日期 {b.trade_date!r}")
            continue
        if b.trade_date in seen:
            issues.append(f"重复交易日 {b.trade_date}")
            continue
        if min(b.open, b.close, b.high, b.low) <= 0 or b.high < max(b.open, b.close) \
                or b.low > min(b.open, b.close) or b.volume < 0:
            issues.append(f"OHLCV 异常 {b.trade_date}")
            continue
        seen.add(b.trade_date)
        out.append(b)
    out.sort(key=lambda x: x.trade_date)
    return out, issues
