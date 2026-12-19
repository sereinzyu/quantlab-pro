"""BaoStock 适配器（本环境实测被拒，保留实现以便换环境后启用）。"""
from __future__ import annotations
from app.core.models import DataEnvelope, ProviderHealth
from app.providers.base import MarketDataProvider

REJECT_NOTE = "实测登录返回 10001011 黑名单用户，请与管理员联系（本沙箱 IP 被拒）"


class BaoStockProvider(MarketDataProvider):
    name = "baostock"
    license_note = "BaoStock 开源数据服务，需遵守上游服务条款"
    capabilities = {"daily_bars": False, "stock_list": False, "trading_calendar": False}

    def health(self) -> ProviderHealth:
        return ProviderHealth(self.name, False, REJECT_NOTE)

    def fetch_quotes(self, codes):
        return DataEnvelope.unavailable(self.name, REJECT_NOTE)

    def fetch_daily_bars(self, code, start, end, adjust="qfq"):
        return DataEnvelope.unavailable(self.name, REJECT_NOTE)
