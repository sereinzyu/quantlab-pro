"""合成演示数据：仅用于离线单元测试与前端空状态演示，状态恒为 synthetic_demo。"""
from __future__ import annotations
import math
from datetime import date, timedelta
from app.core.models import DailyBar, DataEnvelope, DataStatus, ProviderHealth, Quote
from app.providers.base import MarketDataProvider
from app.providers.validation import exchange_of, normalize_code


class DemoProvider(MarketDataProvider):
    name = "demo"
    license_note = "合成演示数据，非真实行情，禁止用于对外数据展示"
    capabilities = {"daily_bars": True, "stock_quotes": True}

    def health(self):
        return ProviderHealth(self.name, True, "合成数据源，仅用于测试")

    def fetch_quotes(self, codes):
        c = normalize_code(codes[0])
        return DataEnvelope(data=[Quote(code=c, exchange=exchange_of(c), name="演示股票", price=10.0,
                                       prev_close=9.9, open=9.95, high=10.1, low=9.85, change=0.1,
                                       pct_change=1.01, volume=10000, amount=10000000, quote_time="")],
                            status=DataStatus.SYNTHETIC_DEMO, source="合成演示数据",
                            warnings=["非真实行情"], license_note=self.license_note)

    def fetch_daily_bars(self, code, start, end, adjust="qfq"):
        c = normalize_code(code)
        d0 = date.fromisoformat(start)
        d1 = date.fromisoformat(end)
        bars = []
        d = d0
        i = 0
        while d <= d1 and i < 500:
            if d.weekday() < 5:
                base = 10 + 2 * math.sin(i / 8)
                bars.append(DailyBar(code=c, trade_date=d.isoformat(), open=base - 0.1,
                                     close=base + 0.05, high=base + 0.3, low=base - 0.3,
                                     volume=10000 + i * 17, adjust=adjust))
                i += 1
            d += timedelta(days=1)
        return DataEnvelope(data=bars, status=DataStatus.SYNTHETIC_DEMO, source="合成演示数据",
                           warnings=["非真实行情"], license_note=self.license_note)
