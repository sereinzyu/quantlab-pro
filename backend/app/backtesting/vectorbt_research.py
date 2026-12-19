"""VectorBT 向量化研究：参数敏感性 / 多策略对比（不承担 A 股规则）。

许可说明：VectorBT 采用 Apache 2.0 附加 Commons Clause 条件，禁止「出售」该软件；
本项目为个人研究与作品集展示，不构成出售行为。
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import vectorbt as vbt

from app.indicators import engine
from app.strategies.builtin import signals


def parameter_sensitivity(bars: list[dict], strategy: str = "ma_cross",
                          fast_grid=(3, 5, 10), slow_grid=(10, 20, 40)) -> list[dict]:
    """真实调用 VectorBT 计算参数网格总收益，用于敏感性分析（不是 A 股规则回测结果）。"""
    close = pd.Series([b["close"] for b in bars],
                      index=pd.to_datetime([b["trade_date"] for b in bars]))
    out = []
    for f in fast_grid:
        for s in slow_grid:
            if f >= s:
                continue
            try:
                ent, ex = signals(strategy, bars, {"fast": f, "slow": s})
                pf = vbt.Portfolio.from_signals(close, pd.Series(ent, index=close.index),
                                                pd.Series(ex, index=close.index),
                                                init_cash=100000, fees=0.0003, slippage=0.001)
                out.append({"fast": f, "slow": s, "vectorbt_total_return": round(float(pf.total_return()), 6),
                            "vectorbt_trades": int(pf.trades.count())})
            except Exception:  # noqa: BLE001
                continue
    return out


def dual_ma_series(bars: list[dict], fast: int = 5, slow: int = 20) -> dict:
    """VectorBT 指标对照（MA 与兼容实现应一致）。"""
    close = pd.Series([b["close"] for b in bars],
                      index=pd.to_datetime([b["trade_date"] for b in bars]))
    vbt_ma = vbt.MA.run(close, window=fast)
    mine = engine.SMA(close.to_numpy(), fast)
    valid = ~np.isnan(mine)
    max_diff = float(np.max(np.abs(vbt_ma.ma.to_numpy()[valid] - mine[valid]))) if valid.any() else 0.0
    return {"max_diff_vs_numpy": max_diff, "points": int(valid.sum())}
