"""集中配置：全部来自环境变量，密钥不写入代码或日志。"""
from __future__ import annotations
import os
from pathlib import Path
from dataclasses import dataclass

ROOT = Path(__file__).resolve().parents[3]


def _flag(name: str, default: bool) -> bool:
    return os.getenv(name, "1" if default else "0").strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    env: str = os.getenv("QUANTLAB_ENV", "production")
    tz: str = os.getenv("QUANTLAB_TZ", "Asia/Shanghai")
    port: int = int(os.getenv("PORT", "8000"))
    #: 默认使用同花顺公开行情接口（真实 A 股行情）
    provider: str = os.getenv("QUANTLAB_DATA_PROVIDER", "ths_public")
    #: 公网部署开关：开启后 registry 拒绝未获公开展示授权的数据源
    public_deploy: bool = _flag("QUANTLAB_PUBLIC_DEPLOY", True)
    db_path: str = os.getenv("QUANTLAB_DB_PATH", "data/quantlab.duckdb")
    cache_dir: str = os.getenv("QUANTLAB_CACHE_DIR", "data/cache")
    demo_seed: int = int(os.getenv("QUANTLAB_DEMO_SEED", "20261220"))
    dataset_dir: str = os.getenv("QUANTLAB_DATASET_DIR", "data/datasets")
    hithink_api_key: str = os.getenv("HITHINK_API_KEY", "")
    hithink_base_url: str = os.getenv("HITHINK_BASE_URL", "")
    sync_enabled: bool = _flag("QUANTLAB_SYNC_ENABLED", True)
    #: 启动期是否引导真实行情到 DuckDB；测试环境关闭以加速并避免外网依赖
    bootstrap_enabled: bool = _flag("QUANTLAB_BOOTSTRAP_ENABLED", True)
    sync_hour: int = int(os.getenv("QUANTLAB_SYNC_HOUR", "15"))
    sync_minute: int = int(os.getenv("QUANTLAB_SYNC_MINUTE", "30"))
    admin_token: str = os.getenv("QUANTLAB_ADMIN_TOKEN", "")

    @property
    def is_public_deploy(self) -> bool:
        return self.public_deploy or self.env.lower() in {"production", "public", "demo"}

    @property
    def db_file(self) -> Path:
        p = Path(self.db_path)
        if not p.is_absolute():
            p = ROOT / p
        return p

    @property
    def dataset_path(self) -> Path:
        p = Path(self.dataset_dir)
        return p if p.is_absolute() else ROOT / p


settings = Settings()
