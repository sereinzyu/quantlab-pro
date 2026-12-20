"""AuthorizedMarketDataProvider：已获明确公开展示授权的实时/延迟行情接入槽位。

核查结论（2026-12-20）：目前没有一个免费 A 股行情源向本项目提供"可公开展示/再分发"
的书面授权，因此该槽位默认处于未授权状态，任何请求都明确返回 unavailable，
不伪造数据、不静默降级。取得授权后只需实现 _fetch_authorized_quotes /
_fetch_authorized_bars 并填入授权凭据编号即可启用，无需改动上层 API。
"""
from __future__ import annotations

from app.core.models import DataEnvelope, DataStatus, DataType, ProviderHealth
from app.providers.base import MarketDataProvider, ProviderRole

NO_AUTHORIZATION_NOTE = (
    "尚无具备明确书面公开展示/再分发授权的免费 A 股行情源；"
    "腾讯公开行情、BaoStock、同花顺扶摇与 GSAS 开放基准数据集均未给出可公开展示授权，"
    "因此公网演示不自动加载真实行情。"
)


class AuthorizedMarketDataProvider(MarketDataProvider):
    """可插拔的授权行情接入基类（默认未授权，fail-closed）。"""

    name = "authorized_market_data"
    role = ProviderRole.AUTHORIZED_MARKET_DATA
    data_type = DataType.REAL_MARKET
    public_display_allowed = False
    license_note = NO_AUTHORIZATION_NOTE
    date_range = ("", "")
    capabilities = {"index_quotes": False, "stock_quotes": False, "daily_bars": False,
                    "public_display": False}
    #: 取得授权后填入授权协议/凭证编号（仅标识，不含密钥）
    authorization_reference: str = ""

    def health(self) -> ProviderHealth:
        return ProviderHealth(self.name, bool(self.authorization_reference),
                              "已配置授权" if self.authorization_reference else NO_AUTHORIZATION_NOTE)

    def describe(self) -> dict:
        return {**super().describe(),
                "authorization_reference": self.authorization_reference,
                "status": "awaiting_written_authorization"}

    def _unavailable(self) -> DataEnvelope:
        env = DataEnvelope.unavailable(self.name, NO_AUTHORIZATION_NOTE)
        env.license_note = NO_AUTHORIZATION_NOTE
        env.data_type = DataType.NONE
        return env

    def fetch_quotes(self, codes: list[str]) -> DataEnvelope:
        return self._unavailable()

    def fetch_daily_bars(self, code: str, start: str, end: str,
                         adjust: str = "qfq") -> DataEnvelope:
        return self._unavailable()
