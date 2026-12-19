"""同花顺金融数据接口适配器：需自行申请授权，未配置密钥时明确返回不可用。"""
from __future__ import annotations
import os
import httpx
from app.core.models import DataEnvelope, ProviderHealth
from app.providers.base import MarketDataProvider


class HithinkProvider(MarketDataProvider):
    name = "hithink"
    license_note = "同花顺金融数据（扶摇）接口，需官方授权；授权条件、额度与公开展示权限以官方为准"
    capabilities = {"daily_bars": False, "stock_quotes": False, "minute_bars": False}

    def __init__(self):
        self.api_key = os.getenv("HITHINK_API_KEY", "")
        self.base_url = os.getenv("HITHINK_BASE_URL", "")

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.base_url)

    def health(self) -> ProviderHealth:
        if not self.configured:
            return ProviderHealth(self.name, False, "未配置 HITHINK_API_KEY / HITHINK_BASE_URL，未获得授权")
        try:
            r = httpx.get(self.base_url.rstrip("/") + "/health", timeout=8,
                          headers={"Authorization": "Bearer " + self.api_key})
            return ProviderHealth(self.name, r.status_code == 200, f"HTTP {r.status_code}")
        except Exception as e:  # noqa: BLE001
            return ProviderHealth(self.name, False, f"{type(e).__name__}: {e}")

    def fetch_quotes(self, codes):
        return DataEnvelope.unavailable(self.name, "未获得接口授权或尚未实现该端点")

    def fetch_daily_bars(self, code, start, end, adjust="qfq"):
        return DataEnvelope.unavailable(self.name, "未获得接口授权或尚未实现该端点")
