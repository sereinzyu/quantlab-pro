"""Provider 注册表：按环境变量切换供应商，便于未来更换。"""
from __future__ import annotations
from functools import lru_cache
from app.core.config import settings
from app.providers.base import MarketDataProvider
from app.providers.tencent import TencentProvider
from app.providers.baostock_provider import BaoStockProvider
from app.providers.hithink import HithinkProvider
from app.providers.demo import DemoProvider

_FACTORIES = {
    "tencent": TencentProvider,
    "baostock": BaoStockProvider,
    "hithink": HithinkProvider,
    "demo": DemoProvider,
}


@lru_cache(maxsize=1)
def get_provider() -> MarketDataProvider:
    key = settings.provider.lower()
    if key not in _FACTORIES:
        raise ValueError(f"未知数据源: {key}")
    return _FACTORIES[key]()


def list_providers() -> list[dict]:
    return [{"name": k, "active": k == settings.provider.lower(), **_FACTORIES[k]().describe()}
            for k in _FACTORIES]
