"""Provider 注册表：按环境变量切换供应商，并强制数据授权校验（fail-closed）。

四类可插拔角色：
  AuthorizedMarketDataProvider  authorized_market_data  授权数据源角色（本地保留）
  ThsPublicProvider             ths_public              同花顺公开行情接口 + 腾讯公开报价（真实行情，线上默认）
  HistoricalDatasetProvider     gsas_open_benchmark      GSAS 开放基准数据集本地加载器（禁止公网发布）
  DemoDataProvider              demo                     离线演示数据集（仅供本地单元测试）
  LocalResearchProvider         local_research           本地研究版数据（禁止公网发布）
"""
from __future__ import annotations
from functools import lru_cache

from app.core.config import settings
from app.providers.authorized import AuthorizedMarketDataProvider
from app.providers.base import MarketDataProvider
from app.providers.baostock_provider import BaoStockProvider
from app.providers.demo import DemoDataProvider
from app.providers.historical_dataset import HistoricalDatasetProvider
from app.providers.hithink import HithinkProvider
from app.providers.local_research import LocalResearchProvider
from app.providers.tencent import TencentProvider
from app.providers.ths_public import ThsPublicProvider

_FACTORIES: dict[str, type[MarketDataProvider]] = {
    "ths_public": ThsPublicProvider,
    "demo": DemoDataProvider,
    "authorized_market_data": AuthorizedMarketDataProvider,
    "gsas_open_benchmark": HistoricalDatasetProvider,
    "local_research": LocalResearchProvider,
    # 兼容 Phase 1 的环境变量名称
    "tencent": TencentProvider,
    "baostock": BaoStockProvider,
    "hithink": HithinkProvider,
}


def public_deploy_violation(provider: MarketDataProvider | None = None) -> str:
    """公网演示环境加载未授权数据源时返回具体原因，供启动期与接口层共用。"""
    p = provider or _FACTORIES.get(settings.provider.lower(), DemoDataProvider)()
    if settings.is_public_deploy and not p.public_display_allowed:
        return (f"数据源授权拦截：线上环境（QUANTLAB_PUBLIC_DEPLOY=1 / env={settings.env}）"
                f"禁止加载未获公开展示授权的数据源 '{p.name}'（role={p.role.value}）。"
                f"请改用 QUANTLAB_DATA_PROVIDER=ths_public。")
    return ""


@lru_cache(maxsize=1)
def get_provider() -> MarketDataProvider:
    key = settings.provider.lower()
    if key not in _FACTORIES:
        raise ValueError(f"未知数据源: {key}")
    p = _FACTORIES[key]()
    violation = public_deploy_violation(p)
    if violation:
        raise RuntimeError(violation)
    return p


def list_providers() -> list[dict]:
    out = []
    for k, factory in _FACTORIES.items():
        p = factory()
        out.append({"name": k, "active": k == settings.provider.lower(),
                    "available_in_public_deploy": p.public_display_allowed,
                    **p.describe()})
    return out


def dataset_manifest() -> dict:
    """对外公开的数据清单：来源、类型、范围、更新时间、授权、隔离状态。"""
    active = get_provider()
    return {
        "environment": settings.env,
        "public_deploy": settings.is_public_deploy,
        "active_provider": active.name,
        "active_manifest": active.manifest(),
        "providers": [p.manifest() for p in (_FACTORIES[k]() for k in _FACTORIES)],
        "isolation": {
            "rule": "线上环境只加载 public_display_allowed=True 的数据源，启动期 fail-closed 校验",
            "active_source": "同花顺公开行情接口 + 腾讯财经公开报价（真实 A 股行情）",
            "local_db": "data/quantlab.duckdb（本地 DuckDB 行情缓存，不进版本库）",
            "public_db": "data/quantlab.duckdb（线上行情缓存，仅公开接口数据）",
            "local_research_db": "本地研究版独立数据库，不进线上镜像",
            "secrets": "线上部署不注入任何第三方数据接口密钥或管理令牌",
        },
    }
