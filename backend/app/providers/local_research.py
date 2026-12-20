"""LocalResearchProvider：本地研究版真实行情（禁止部署到公网）。

隔离策略：
  - 该 provider 显式声明 public_display_allowed=False；
  - registry 在 QUANTLAB_PUBLIC_DEPLOY=1（或 env=production/demo/public）时拒绝加载；
  - 本地研究版使用独立 DuckDB 文件（QUANTLAB_DB_PATH=data/research-local.duckdb），
    与公网演示的 data/demo-public.duckdb 物理分离，且 *.duckdb 已被 .gitignore 排除；
  - 公网部署镜像不复制本地研究数据库、不设置任何 API 密钥。
"""
from __future__ import annotations

from app.core.models import DataEnvelope, DataType, ProviderHealth
from app.providers.base import MarketDataProvider, ProviderRole
from app.providers.tencent import (INDEX_CODES, RESEARCH_UNIVERSE, TencentProvider,
                                   LICENSE_NOTE as TENCENT_NOTE)

LOCAL_NOTE = ("腾讯公开行情接口未取得书面再分发/公开展示授权；仅用于本地个人研究，"
              "禁止部署到公网演示或对外提供批量行情下载。")


class LocalResearchProvider(TencentProvider):
    """包装腾讯公开行情，但强制标注为本地研究数据、禁止公网发布。"""

    name = "local_research"
    role = ProviderRole.LOCAL_RESEARCH
    data_type = DataType.LOCAL_RESEARCH_SNAPSHOT
    public_display_allowed = False
    license_note = LOCAL_NOTE
    date_range = ("", "")   # 真实行情覆盖范围由上游决定，不臆测
    capabilities = {
        "index_quotes": True, "stock_quotes": True, "daily_bars": True,
        "minute_bars": False, "full_stock_list": False, "industry_board": False,
        "limit_up_down_stats": False, "market_breadth": False, "trading_calendar": False,
        "amount": True, "pct_change": True, "limit_price": True, "public_display": False,
    }

    def universe(self) -> dict[str, str]:
        return {c: n for c, n in RESEARCH_UNIVERSE.items() if len(c) == 6}

    def index_codes(self) -> list[str]:
        return list(INDEX_CODES)

    def health(self) -> ProviderHealth:
        h = super().health()
        return ProviderHealth(self.name, h.available, f"[本地研究版] {h.detail}")

    def describe(self) -> dict:
        return {**MarketDataProvider.describe(self),
                "source": "腾讯公开行情 qt.gtimg.cn / web.ifzq.gtimg.cn（本地研究版）",
                "upstream_note": TENCENT_NOTE,
                "is_simulated": False,
                "isolation": "独立 DuckDB 文件；公网部署 fail-closed 拒绝加载"}

    def _tag(self, env: DataEnvelope) -> DataEnvelope:
        env.license_note = LOCAL_NOTE
        env.data_type = DataType.LOCAL_RESEARCH_SNAPSHOT
        env.public_display_allowed = False
        env.warnings = list(env.warnings) + ["本地研究版数据，禁止发布到公网"]
        env.source = f"[本地研究版] {env.source}"
        return env

    def fetch_quotes(self, codes: list[str]) -> DataEnvelope:
        return self._tag(super().fetch_quotes(codes))

    def fetch_daily_bars(self, code: str, start: str, end: str,
                         adjust: str = "qfq") -> DataEnvelope:
        return self._tag(super().fetch_daily_bars(code, start, end, adjust))
