"""Provider 注册表：按环境变量切换供应商，并强制公网/本地数据隔离（fail-closed）。

四类可插拔角色：
  AuthorizedMarketDataProvider  authorized_market_data  已获明确公开展示授权（当前无授权，返回 unavailable）
  HistoricalDatasetProvider     gsas_open_benchmark      GSAS 开放基准数据集本地加载器（禁止公网发布）
  DemoDataProvider              demo                     明确标注的模拟 OHLCV（公网演示默认）
  LocalResearchProvider         local_research           本地研究版真实行情（禁止公网发布）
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

_FACTORIES: dict[str, type[MarketDataProvider]] = {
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
        return (f"数据隔离拦截：公网演示环境（QUANTLAB_PUBLIC_DEPLOY=1 / env={settings.env}）"
                f"禁止加载未获公开展示授权的数据源 '{p.name}'（role={p.role.value}）。"
                f"请改用 QUANTLAB_DATA_PROVIDER=demo。")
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
            "rule": "公网演示只加载 public_display_allowed=True 的数据源，启动期 fail-closed 校验",
            "public_db": "data/demo-public.duckdb（仅模拟数据）",
            "local_research_db": "data/research-local.duckdb（本地真实行情，不进公网镜像，且被 .gitignore 排除）",
            "secrets": "公网部署不注入任何第三方数据接口密钥或管理令牌",
        },
    }
