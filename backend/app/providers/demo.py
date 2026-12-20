"""DemoDataProvider：明确标注的模拟 OHLCV 数据集（公网演示默认数据源）。

设计目标（Phase 2）：
  - 固定随机种子，可复现；任何进程、任何请求区间返回完全一致的数据。
  - 带趋势（drift/regime）、波动率、成交量、涨跌停约束与多标的关联性（共同市场因子 + beta）。
  - OHLCV 自洽、通过 validate_bars 校验；可直接驱动总览、行情、K线、指标、回测、
    情绪、绩效分析以及 CSV / HTML 报告。
  - 状态恒为 synthetic_demo，所有响应带"模拟数据，非真实行情"标注，绝不冒充真实行情。
  - 模拟交易日历为周一至周五，未包含法定节假日；此限制在 warnings 中如实披露。
"""
from __future__ import annotations
import math
from datetime import date, timedelta

import numpy as np

from app.core.config import settings
from app.core.models import DailyBar, DataEnvelope, DataStatus, DataType, ProviderHealth, Quote
from app.providers.base import DataType, MarketDataProvider, ProviderRole
from app.providers.validation import exchange_of, normalize_code

START = "2023-01-03"
END = "2026-12-18"
GENERATED_AT = "2026-12-20T00:00:00+00:00"

SOURCE = f"模拟数据集 DemoDataProvider（seed={settings.demo_seed}，非真实行情）"
LICENSE_NOTE = ("明确标注的模拟 OHLCV 数据集，由固定随机种子生成，非真实市场行情；"
                "允许公开展示，但不得表述为真实行情或用于投资依据。")
WARNINGS = [
    "模拟数据，非真实行情：价格、成交量、指数点位均为算法生成，不代表任何真实证券",
    "模拟交易日历为周一至周五，未包含法定节假日与停牌日",
    "标的名称仅用于演示分类，模拟价格与对应真实公司无关",
]

#: code -> (name, 基准价, beta, 年化漂移, 个体波动率, 基准成交量(手), 涨跌停比例)
UNIVERSE: dict[str, tuple] = {
    "000001": ("上证指数(模拟)", 3100.0, 1.00, 0.00010, 0.0060, 3_200_000, 0.10),
    "399001": ("深证成指(模拟)", 9800.0, 1.18, 0.00005, 0.0085, 2_800_000, 0.10),
    "399006": ("创业板指(模拟)", 1900.0, 1.35, 0.00002, 0.0115, 1_600_000, 0.20),
    "000688": ("科创50(模拟)", 880.0, 1.30, 0.00012, 0.0110, 480_000, 0.20),
    "600519": ("贵州茅台(模拟)", 1680.0, 0.78, 0.00025, 0.0130, 32_000, 0.10),
    "000858": ("五粮液(模拟)", 138.0, 0.95, 0.00008, 0.0160, 210_000, 0.10),
    "601318": ("中国平安(模拟)", 46.0, 0.92, 0.00010, 0.0140, 680_000, 0.10),
    "300750": ("宁德时代(模拟)", 185.0, 1.32, 0.00018, 0.0210, 260_000, 0.20),
    "002594": ("比亚迪(模拟)", 245.0, 1.20, 0.00016, 0.0185, 190_000, 0.10),
    "601899": ("紫金矿业(模拟)", 12.6, 1.05, 0.00040, 0.0170, 1_900_000, 0.10),
    "600036": ("招商银行(模拟)", 33.5, 0.72, 0.00012, 0.0115, 620_000, 0.10),
    "000333": ("美的集团(模拟)", 58.0, 0.85, 0.00020, 0.0125, 340_000, 0.10),
}
INDEX_CODES = ["000001", "399001", "399006", "000688"]

_CACHE: dict[tuple, dict[str, list[DailyBar]]] = {}


def trading_calendar(start: str, end: str) -> list[str]:
    """模拟交易日历：周一至周五（不含法定节假日，已在 warnings 披露）。"""
    d0, d1 = date.fromisoformat(start), date.fromisoformat(end)
    out, d = [], d0
    while d <= d1:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _build(seed: int) -> dict[str, list[DailyBar]]:
    """用共同市场因子 + 个体因子生成有关联性的多标的 OHLCV。"""
    dates = trading_calendar(START, END)
    n = len(dates)
    rng = np.random.default_rng(seed)

    # 市场共同因子：缓慢变化的牛熊 regime + 日度噪声
    regime = np.sin(np.linspace(0, 9 * math.pi, n)) * 0.0016
    market = rng.normal(0.00018, 0.012, n) + regime

    out: dict[str, list[DailyBar]] = {}
    for code, (name, base, beta, drift, sigma, base_vol, limit) in UNIVERSE.items():
        # beta * 共同市场因子 + 个体噪声，形成稳定的跨标的正相关
        r = beta * market + drift + rng.normal(0, sigma * 0.75, n)
        r = np.clip(r, -limit * 0.95, limit * 0.95)          # 涨跌停约束（近似）
        close = base * np.exp(np.cumsum(r))
        prev = np.concatenate(([base], close[:-1]))
        op = prev * np.exp(np.clip(rng.normal(0, sigma * 0.45, n), -limit, limit))
        op = np.clip(op, prev * (1 - limit), prev * (1 + limit))
        hi = np.maximum(op, close) * (1 + np.abs(rng.normal(0, sigma * 0.42, n)))
        lo = np.minimum(op, close) * (1 - np.abs(rng.normal(0, sigma * 0.42, n)))
        lo = np.maximum(lo, 0.01)
        vol = base_vol * (1 + 3.2 * np.abs(r)) * np.exp(rng.normal(0, 0.22, n))
        amount = vol * 100 * (hi + lo + close) / 3
        out[code] = [
            DailyBar(code=code, trade_date=dates[i],
                     open=round(float(op[i]), 3), close=round(float(close[i]), 3),
                     high=round(float(hi[i]), 3), low=round(float(lo[i]), 3),
                     volume=round(float(vol[i]), 1), amount=round(float(amount[i]), 1),
                     adjust="qfq")
            for i in range(n)
        ]
    return out


def dataset(seed: int | None = None) -> dict[str, list[DailyBar]]:
    key = (seed if seed is not None else settings.demo_seed,)
    if key not in _CACHE:
        _CACHE[key] = _build(key[0])
    return _CACHE[key]


class DemoDataProvider(MarketDataProvider):
    """公网演示数据源：模拟数据，明确标注，允许公开展示。"""

    name = "demo"
    role = ProviderRole.DEMO
    data_type = DataType.SIMULATED_OHLCV
    public_display_allowed = True
    license_note = LICENSE_NOTE
    date_range = (START, END)
    capabilities = {
        "index_quotes": True, "stock_quotes": True, "daily_bars": True,
        "minute_bars": False, "full_stock_list": False, "industry_board": False,
        "limit_up_down_stats": False, "market_breadth": False, "trading_calendar": False,
        "amount": True, "pct_change": True, "limit_price": True,
        "backtest_ready": True, "indicators_ready": True, "report_export": True,
    }

    def __init__(self, seed: int | None = None):
        self.seed = seed if seed is not None else settings.demo_seed

    def health(self) -> ProviderHealth:
        return ProviderHealth(self.name, True,
                              f"模拟数据集已就绪：{len(UNIVERSE)} 标的 / {self.dataset_meta()['trading_days']} 交易日 / seed={self.seed}")

    def dataset_meta(self) -> dict:
        ds = dataset(self.seed)
        return {"seed": self.seed, "symbols": len(ds),
                "trading_days": len(next(iter(ds.values()))),
                "generated_at": GENERATED_AT}

    def universe(self) -> dict[str, str]:
        return {c: v[0] for c, v in UNIVERSE.items()}

    def index_codes(self) -> list[str]:
        return list(INDEX_CODES)

    def describe(self) -> dict:
        return {**super().describe(), "source": f"模拟数据集 DemoDataProvider（seed={self.seed}）",
                "seed": self.seed, "generated_at": GENERATED_AT,
                "is_simulated": True, "calendar_note": "模拟交易日历，周一至周五，不含法定节假日"}

    def manifest(self) -> dict:
        m = super().manifest()
        m.update({"source": f"模拟数据集 DemoDataProvider（seed={self.seed}）",
                  "is_simulated": True, "generated_at": GENERATED_AT,
                  "updated_at": GENERATED_AT, **self.dataset_meta()})
        return m

    def _env(self, data, extra_warnings: list[str] | None = None) -> DataEnvelope:
        return DataEnvelope(data=data, status=DataStatus.SYNTHETIC_DEMO, source=SOURCE,
                            updated_at=GENERATED_AT, warnings=WARNINGS + (extra_warnings or []),
                            license_note=LICENSE_NOTE, data_type=DataType.SIMULATED_OHLCV,
                            date_range={"start": START, "end": END},
                            public_display_allowed=True)

    def _quote_of(self, code: str) -> Quote | None:
        bars = dataset(self.seed).get(code)
        if not bars or len(bars) < 2:
            return None
        last, prev = bars[-1], bars[-2]
        limit = UNIVERSE[code][6]
        return Quote(code=code, exchange=exchange_of(code), name=UNIVERSE[code][0],
                     price=last.close, prev_close=prev.close, open=last.open,
                     high=last.high, low=last.low,
                     change=round(last.close - prev.close, 3),
                     pct_change=round((last.close / prev.close - 1) * 100, 3),
                     volume=last.volume, amount=last.amount or 0.0,
                     turnover_rate=None, pe_ratio=None, total_market_cap=None,
                     limit_up=round(prev.close * (1 + limit), 3),
                     limit_down=round(prev.close * (1 - limit), 3),
                     quote_time=f"{last.trade_date} 15:00:00（模拟收盘）")

    def fetch_quotes(self, codes: list[str]) -> DataEnvelope:
        quotes: list[Quote] = []
        for raw in codes:
            try:
                c = normalize_code(raw)
            except ValueError as e:
                return DataEnvelope.unavailable(self.name, str(e))
            q = self._quote_of(c)
            if q:
                quotes.append(q)
        if not quotes:
            return DataEnvelope.unavailable(self.name, "模拟标的池中无匹配代码")
        return self._env(quotes)

    def fetch_daily_bars(self, code: str, start: str, end: str, adjust: str = "qfq") -> DataEnvelope:
        try:
            c = normalize_code(code)
        except ValueError as e:
            return DataEnvelope.unavailable(self.name, str(e))
        bars = dataset(self.seed).get(c)
        if not bars:
            return DataEnvelope.unavailable(self.name, f"模拟标的池不含 {c}")
        selected = [b for b in bars if start <= b.trade_date <= end]
        if not selected:
            return DataEnvelope.unavailable(self.name, f"区间 {start}~{end} 内无模拟交易日")
        return self._env([DailyBar(**{**b.__dict__, "adjust": adjust}) for b in selected])


#: 向后兼容旧测试/导入路径
DemoProvider = DemoDataProvider
