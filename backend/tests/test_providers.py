"""Phase 02 数据源测试：真实接口 + 异常/空/超时/无效代码/格式异常/非交易日/重复。"""
from __future__ import annotations
import httpx
import pytest

from app.core.models import DataStatus
from app.providers.tencent import TencentProvider
from app.providers.demo import DemoProvider
from app.providers.registry import list_providers
from app.providers.validation import (is_trading_day, market_code, normalize_code,
                                     validate_bars, validate_quote)
from app.core.models import DailyBar, Quote
from datetime import date


@pytest.fixture(scope="module")
def live():
    """真实接口探测；网络不可用时跳过，不伪造结果。"""
    p = TencentProvider(timeout=12)
    h = p.health()
    if not h.available:
        pytest.skip(f"腾讯行情端点当前不可用: {h.detail}")
    return p


def test_live_index_quotes(live):
    env = live.fetch_quotes(["000001", "399001", "399006", "000688"])
    assert env.ok, env.reason
    assert env.status is DataStatus.DELAYED       # 公开快照不声称实时
    assert len(env.data) == 4
    assert all(q.name and q.price > 0 for q in env.data)
    assert "腾讯" in env.source


def test_live_daily_bars(live):
    env = live.fetch_daily_bars("600519", "2026-11-01", "2026-12-20")
    if not env.ok and "501" in (env.reason or ""):
        pytest.skip(f"腾讯 WAF 偶发 501（已重试 6 次），真实网络结果: {env.reason}")
    assert env.ok, env.reason
    assert env.status is DataStatus.HISTORICAL
    assert len(env.data) > 10
    assert env.data == sorted(env.data, key=lambda b: b.trade_date)
    assert all(b.high >= max(b.open, b.close) and b.volume >= 0 for b in env.data)


def test_invalid_code():
    for bad in ["", "ABC", "9999999", "sh60051"]:
        with pytest.raises(ValueError):
            normalize_code(bad)
    env = TencentProvider().fetch_quotes(["BAD"])
    assert env.status is DataStatus.UNAVAILABLE


def test_connection_failure(monkeypatch):
    def boom(*a, **k):
        raise httpx.ConnectError("simulated connection failure")
    monkeypatch.setattr(httpx, "get", boom)
    env = TencentProvider(timeout=0.2).fetch_quotes(["600519"])
    assert env.status is DataStatus.UNAVAILABLE
    assert "失败" in env.reason


def test_timeout(monkeypatch):
    def boom(*a, **k):
        raise httpx.ReadTimeout("simulated timeout")
    monkeypatch.setattr(httpx, "get", boom)
    env = TencentProvider(timeout=0.2).fetch_daily_bars("600519", "2026-01-01", "2026-01-10")
    assert env.status is DataStatus.UNAVAILABLE


def test_empty_and_malformed_payload(monkeypatch):
    class R:
        content = b""
        text = "{}"
        def raise_for_status(self): pass
    monkeypatch.setattr(httpx, "get", lambda *a, **k: R())
    assert TencentProvider().fetch_quotes(["600519"]).status is DataStatus.UNAVAILABLE
    assert TencentProvider().fetch_daily_bars("600519", "2026-01-01", "2026-01-10").status is DataStatus.UNAVAILABLE


def test_duplicate_and_bad_bars():
    good = DailyBar("600519", "2026-01-05", 10, 10.5, 11, 9.5, 1000)
    bad = DailyBar("600519", "2026-01-06", 10, 10.5, 9, 9.5, 1000)  # high < close
    dup = DailyBar("600519", "2026-01-05", 10, 10.5, 11, 9.5, 1000)
    out, issues = validate_bars([good, bad, dup])
    assert len(out) == 1 and any("重复" in i for i in issues) and any("OHLCV" in i for i in issues)


def test_quote_validation():
    q = Quote("600519", "sh", "贵州茅台", 1500, 1490, 1495, 1520, 1480, 10, 0.7, 100, 1e8)
    assert validate_quote(q) == []
    assert validate_quote(Quote("600519", "sh", "", 0, 1490, 1495, 1520, 1480, 10, 0.7, 100, 1e8))


def test_trading_day_weekend_only():
    assert is_trading_day(date(2026, 12, 18))      # 周五
    assert not is_trading_day(date(2026, 12, 19))  # 周六
    assert market_code("600519") == "sh600519"
    assert market_code("000858") == "sz000858"


def test_demo_is_always_labelled():
    env = DemoProvider().fetch_daily_bars("600519", "2026-01-01", "2026-02-01")
    assert env.status is DataStatus.SYNTHETIC_DEMO
    assert any("非真实行情" in w for w in env.warnings)


def test_registry():
    names = [p["name"] for p in list_providers()]
    assert {"tencent", "baostock", "hithink", "demo"} <= set(names)
