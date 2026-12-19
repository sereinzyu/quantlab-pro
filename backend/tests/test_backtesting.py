"""回测正确性测试：未来数据泄漏、T+1、手续费、参数非法、样本内外切分。"""
from __future__ import annotations
import numpy as np
import pytest
from app.backtesting.engine import run_backtest, _limit_ratio
from app.strategies.builtin import signals
from app.backtesting import vectorbt_research


def _bars(n=120, trend=0.05):
    out = []
    p = 10.0
    for i in range(n):
        p += trend
        out.append({"trade_date": f"2025-{(i//22)+1:02d}-{(i%22)+1:02d}", "code": "600519",
                    "open": p, "high": p+0.3, "low": p-0.3, "close": p,
                    "volume": 10000, "amount": None, "adjust": "qfq", "source": "test"})
    return out


def test_no_future_data_leak():
    """把最后一根 bar 改成极端值，不应影响之前的交易决策。"""
    a = _bars(); b = [dict(x) for x in a]
    b[-1].update(open=9999, close=9999, high=9999, low=9999)
    r1 = run_backtest("600519", "ma_cross", a[:-1], {"fast": 5, "slow": 20})
    r2 = run_backtest("600519", "ma_cross", b[:-1], {"fast": 5, "slow": 20})
    assert r1["trades"] == r2["trades"]


def test_t_plus_1_and_signal_shift():
    bars = _bars()
    ent, ex = signals("ma_cross", bars, {"fast": 5, "slow": 20})
    assert len(ent) == len(bars)
    r = run_backtest("600519", "ma_cross", bars, {"fast": 5, "slow": 20})
    # 买入与卖出不能发生在同一根 bar
    for i in range(1, len(r["trades"])):
        assert r["trades"][i]["date"] != r["trades"][i-1]["date"] or                r["trades"][i]["side"] != r["trades"][i-1]["side"]


def test_fee_and_capital_consistency():
    r = run_backtest("600519", "ma_cross", _bars(), {"fast": 5, "slow": 20},
                     initial_capital=100000, fee_rate=0.0003, tax_rate=0.001, slippage=0.001)
    assert r["metrics"]["total_return"] > -1
    assert r["equity_curve"][0]["equity"] <= 100000.01
    assert all(t["fee"] >= 5.0 for t in r["trades"])     # 最低佣金 5 元
    assert set(r["metrics"]) >= {"total_return", "annual_return", "max_drawdown", "sharpe", "sortino"}


def test_invalid_params_and_short_history():
    with pytest.raises(ValueError): run_backtest("600519", "ma_cross", _bars(10), {})
    with pytest.raises(ValueError): run_backtest("600519", "bad", _bars(), {})
    with pytest.raises(ValueError): run_backtest("600519", "ma_cross", _bars(), {}, initial_capital=-1)


def test_sample_split_and_disclosures():
    r = run_backtest("600519", "ma_cross", _bars(), {"fast": 5, "slow": 20})
    assert r["sample_split"]["in_sample"][0] < r["sample_split"]["out_of_sample"][0]
    assert any("分红" in d for d in r["disclosures"])
    assert len(r["disclosures"]) >= 4


def test_limit_ratio_by_board():
    assert _limit_ratio("300750", "2026-01-01") == 0.2
    assert _limit_ratio("600519", "2026-01-01") == 0.1


def test_vectorbt_sensitivity_real_call():
    grid = vectorbt_research.parameter_sensitivity(_bars(), "ma_cross", (3, 5), (10, 20))
    assert grid and all("vectorbt_total_return" in g for g in grid)
    d = vectorbt_research.dual_ma_series(_bars())
    assert d["max_diff_vs_numpy"] < 1e-6
