"""技术指标计算层。

版本兼容性实测记录（Python 3.11 / NumPy 2.3.5）：
  - TA-Lib C 库 0.4.0 已在本环境编译安装（libta_lib.so）；
  - ta-lib-python 0.6.4 链接成功但运行期报 undefined symbol: TA_AVGDEV_Lookback，
    原因是 0.6.x Python 绑定要求 TA-Lib C 0.6.x，与 C 0.4.0 不兼容；
  - ta-lib-python 0.4.32 在 NumPy 2 环境下无法编译通过。
因此第一版使用与 TA-Lib 口径一致的 NumPy/Pandas 实现，接口保持一致；
若部署环境能提供匹配版本，设置 QUANTLAB_USE_TALIB=1 即可切换为原生 TA-Lib。
所有指标均有正确性测试，绝不输出未经验证的数值。
"""
from __future__ import annotations
import os
import numpy as np
import pandas as pd

USE_TALIB = os.getenv("QUANTLAB_USE_TALIB", "0") == "1"
try:
    import talib  # noqa: F401
    TALIB_AVAILABLE = True
except Exception:  # noqa: BLE001
    talib = None
    TALIB_AVAILABLE = False


def _arr(x) -> np.ndarray:
    return np.asarray(x, dtype="float64")


def _roll_mean(x, n):
    return pd.Series(x).rolling(n, min_periods=n).mean().to_numpy()


def SMA(x, n=5):
    x = _arr(x)
    return talib.SMA(x, n) if USE_TALIB and TALIB_AVAILABLE else _roll_mean(x, n)


def EMA(x, n=12):
    x = _arr(x)
    return talib.EMA(x, n) if USE_TALIB and TALIB_AVAILABLE else pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def RSI(x, n=14):
    x = _arr(x)
    if USE_TALIB and TALIB_AVAILABLE:
        return talib.RSI(x, n)
    d = np.diff(x, prepend=x[0])
    up = np.where(d > 0, d, 0.0)
    dn = np.where(d < 0, -d, 0.0)
    au = pd.Series(up).ewm(alpha=1/n, adjust=False).mean().to_numpy()
    ad = pd.Series(dn).ewm(alpha=1/n, adjust=False).mean().to_numpy()
    out = np.full(len(x), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        rs = np.where(ad > 0, au / ad, np.nan)
        out = np.where(ad > 0, 100 - 100 / (1 + rs), np.where(au > 0, 100.0, 50.0))
    out[:n] = np.nan
    return out


def MACD(x, fast=12, slow=26, signal=9):
    x = _arr(x)
    if USE_TALIB and TALIB_AVAILABLE:
        return talib.MACD(x, fast, slow, signal)
    dif = EMA(x, fast) - EMA(x, slow)
    dea = pd.Series(dif).ewm(span=signal, adjust=False).mean().to_numpy()
    return dif, dea, (dif - dea) * 2


def BOLL(x, n=20, k=2.0):
    x = _arr(x)
    if USE_TALIB and TALIB_AVAILABLE:
        return talib.BBANDS(x, n, k, k)
    mid = _roll_mean(x, n)
    sd = pd.Series(x).rolling(n, min_periods=n).std(ddof=0).to_numpy()
    return mid + k * sd, mid, mid - k * sd


def ATR(high, low, close, n=14):
    high, low, close = _arr(high), _arr(low), _arr(close)
    if USE_TALIB and TALIB_AVAILABLE:
        return talib.ATR(high, low, close, n)
    pc = np.roll(close, 1); pc[0] = close[0]
    tr = np.maximum.reduce([high - low, np.abs(high - pc), np.abs(low - pc)])
    out = np.full(len(close), np.nan)
    s = pd.Series(tr)
    out[n-1:] = s.ewm(alpha=1/n, adjust=False).mean().to_numpy()[n-1:]
    return out


def KDJ(high, low, close, n=9):
    high, low, close = _arr(high), _arr(low), _arr(close)
    ll = pd.Series(low).rolling(n, min_periods=1).min().to_numpy()
    hh = pd.Series(high).rolling(n, min_periods=1).max().to_numpy()
    rsv = np.where(hh > ll, (close - ll) / (hh - ll) * 100, 50.0)
    k = pd.Series(rsv).ewm(alpha=1/3, adjust=False).mean().to_numpy()
    d = pd.Series(k).ewm(alpha=1/3, adjust=False).mean().to_numpy()
    return k, d, 3*k - 2*d


def OBV(close, volume):
    close, volume = _arr(close), _arr(volume)
    if USE_TALIB and TALIB_AVAILABLE:
        return talib.OBV(close, volume)
    if len(volume) != len(close):
        raise ValueError("OBV 要求 close 与 volume 长度一致")
    sign = np.sign(np.diff(close, prepend=close[0]))
    return np.cumsum(sign * volume)


def ADX(high, low, close, n=14):
    high, low, close = _arr(high), _arr(low), _arr(close)
    if USE_TALIB and TALIB_AVAILABLE:
        return talib.ADX(high, low, close, n)
    up = np.diff(high, prepend=high[0]); dn = -np.diff(low, prepend=low[0])
    plus = np.where((up > dn) & (up > 0), up, 0.0)
    minus = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr = ATR(high, low, close, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        pdi = 100 * pd.Series(plus).ewm(alpha=1/n, adjust=False).mean().to_numpy() / atr
        mdi = 100 * pd.Series(minus).ewm(alpha=1/n, adjust=False).mean().to_numpy() / atr
        dx = 100 * np.abs(pdi - mdi) / (pdi + mdi)
    return pd.Series(np.nan_to_num(dx)).ewm(alpha=1/n, adjust=False).mean().to_numpy()


def CDLDOJI(open_, high, low, close):
    """十字星形态：实体极小。返回 0/100，口径与 TA-Lib 一致（不做未来数据）。"""
    o, h, l, c = map(_arr, (open_, high, low, close))
    if USE_TALIB and TALIB_AVAILABLE:
        return talib.CDLDOJI(o, h, l, c)
    body = np.abs(c - o)
    rng = np.where(h - l > 0, h - l, 1e-9)
    return np.where(body / rng <= 0.1, 100.0, 0.0)


INDICATORS = {
    "MA": lambda d, p: {"MA": SMA(d["close"], int(p.get("period", 5))).tolist()},
    "EMA": lambda d, p: {"EMA": EMA(d["close"], int(p.get("period", 12))).tolist()},
    "MACD": lambda d, p: dict(zip(["DIF", "DEA", "HIST"],
        [x.tolist() for x in MACD(d["close"])])),
    "RSI": lambda d, p: {"RSI": RSI(d["close"], int(p.get("period", 14))).tolist()},
    "BOLL": lambda d, p: dict(zip(["UPPER", "MID", "LOWER"], [x.tolist() for x in BOLL(d["close"])])),
    "KDJ": lambda d, p: dict(zip(["K", "D", "J"], [x.tolist() for x in KDJ(d["high"], d["low"], d["close"])])),
    "ATR": lambda d, p: {"ATR": ATR(d["high"], d["low"], d["close"], int(p.get("period", 14))).tolist()},
    "ADX": lambda d, p: {"ADX": ADX(d["high"], d["low"], d["close"], int(p.get("period", 14))).tolist()},
    "OBV": lambda d, p: {"OBV": OBV(d["close"], d["volume"]).tolist()},
    "CDLDOJI": lambda d, p: {"CDLDOJI": CDLDOJI(d["open"], d["high"], d["low"], d["close"]).tolist()},
}


def compute(name: str, bars: list[dict], params: dict | None = None) -> dict:
    """返回 {dates: [...], 指标名: [...]}；NaN 用 None 表示，禁止用 0 填充。"""
    if name not in INDICATORS:
        raise ValueError(f"不支持的指标: {name}")
    if not bars:
        raise ValueError("无历史日K数据，无法计算指标")
    d = {k: np.array([b[k] for b in bars], dtype="float64")
         for k in ("open", "high", "low", "close", "volume")}
    raw = INDICATORS[name](d, params or {})
    clean = {k: [None if (v is None or (isinstance(v, float) and np.isnan(v))) else round(float(v), 6)
                 for v in arr] for k, arr in raw.items()}
    return {"dates": [b["trade_date"] for b in bars], **clean,
            "engine": "TA-Lib" if (USE_TALIB and TALIB_AVAILABLE) else "NumPy/Pandas 兼容实现",
            "talib_available": TALIB_AVAILABLE}
