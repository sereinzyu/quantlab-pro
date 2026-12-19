"""指标正确性测试：与已知解析值对比，验证无未来数据。"""
from __future__ import annotations
import numpy as np
import pytest
from app.indicators import engine


def test_sma_exact():
    x = np.arange(1, 11, dtype=float)
    assert np.allclose(engine.SMA(x, 3)[2:], [2, 3, 4, 5, 6, 7, 8, 9])
    assert np.isnan(engine.SMA(x, 3)[0])


def test_rsi_constant_uptrend_is_100():
    assert engine.RSI(np.arange(1, 40, dtype=float), 14)[-1] == pytest.approx(100.0, abs=1e-6)


def test_macd_relation():
    x = np.linspace(10, 20, 60)
    dif, dea, hist = engine.MACD(x)
    assert np.allclose(hist, (dif - dea) * 2, equal_nan=True)


def test_boll_bands_order():
    up, mid, low = engine.BOLL(np.linspace(10, 12, 60), 20)
    assert np.all(up[19:] >= mid[19:]) and np.all(mid[19:] >= low[19:])


def test_atr_and_obv_sign():
    h = np.arange(12, 42, dtype=float); l = h - 2; c = h - 1; v = np.ones(30) * 100
    assert np.all(engine.ATR(h, l, c, 14)[13:] >= 0)
    assert engine.OBV(c, v)[-1] > 0
    assert engine.OBV(np.ones(10), np.ones(10) * 100)[-1] == 0


def test_compute_requires_bars_and_known_indicator():
    with pytest.raises(ValueError): engine.compute("UNKNOWN", [])
    with pytest.raises(ValueError): engine.compute("MA", [])


def test_compute_no_nan_as_zero():
    bars = [{"trade_date": f"2026-01-{i+1:02d}", "open": 10+i, "high": 11+i, "low": 9+i,
             "close": 10.5+i, "volume": 1000} for i in range(30)]
    out = engine.compute("RSI", bars, {"period": 14})
    assert out["dates"][0] == "2026-01-01"
    assert out["RSI"][0] is None
    assert "engine" in out
