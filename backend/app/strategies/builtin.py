"""三种历史研究策略：信号只用截至 T 日收盘可得的数据，撮合时统一 shift(1)。"""
from __future__ import annotations
import numpy as np
from app.indicators import engine


def signals(strategy: str, bars: list[dict], params: dict) -> tuple[np.ndarray, np.ndarray]:
    """返回 (入场布尔, 出场布尔)，长度与 bars 相同；不含未来数据。"""
    c = np.array([b["close"] for b in bars], dtype=float)
    n = len(c)
    entries = np.zeros(n, dtype=bool); exits = np.zeros(n, dtype=bool)
    if strategy == "ma_cross":
        fast, slow = int(params.get("fast", 5)), int(params.get("slow", 20))
        f, s = engine.SMA(c, fast), engine.SMA(c, slow)
        cross_up = np.zeros(n, dtype=bool)
        cross_dn = np.zeros(n, dtype=bool)
        for i in range(1, n):
            if np.isnan(f[i-1]) or np.isnan(s[i-1]) or np.isnan(f[i]) or np.isnan(s[i]): continue
            cross_up[i] = f[i-1] <= s[i-1] and f[i] > s[i]
            cross_dn[i] = f[i-1] >= s[i-1] and f[i] < s[i]
        entries, exits = cross_up, cross_dn
    elif strategy == "rsi":
        p = int(params.get("period", 14)); lo = float(params.get("lower", 30)); hi = float(params.get("upper", 70))
        r = engine.RSI(c, p)
        with np.errstate(invalid="ignore"):
            entries = np.nan_to_num(r < lo, nan=False).astype(bool)
            exits = np.nan_to_num(r > hi, nan=False).astype(bool)
    elif strategy == "boll":
        up, mid, low = engine.BOLL(c, int(params.get("period", 20)), float(params.get("k", 2)))
        with np.errstate(invalid="ignore"):
            entries = np.nan_to_num(c < low, nan=False).astype(bool)
            exits = np.nan_to_num(c > mid, nan=False).astype(bool)
    else:
        raise ValueError(f"不支持的策略: {strategy}")
    return entries, exits
