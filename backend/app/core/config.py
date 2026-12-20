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
    env: str = os.getenv("QUANTLAB_ENV", "development")
    tz: str = os.getenv("QUANTLAB_TZ", "Asia/Shanghai")
    port: int = int(os.getenv("PORT", "8000"))
    #: 公网演示默认使用明确标注的模拟数据集；本地研究版显式切到 local_research
    provider: str = os.getenv("QUANTLAB_DATA_PROVIDER", "demo")
    #: 公网部署开关：开启后 registry 强制拒绝任何未获公开展示授权的数据源
    public_deploy: bool = _flag("QUANTLAB_PUBLIC_DEPLOY", False)
    db_path: str = os.getenv("QUANTLAB_DB_PATH", "data/quantlab.duckdb")
    cache_dir: str = os.getenv("QUANTLAB_CACHE_DIR", "data/cache")
    demo_seed: int = int(os.getenv("QUANTLAB_DEMO_SEED", "20261220"))
    dataset_dir: str = os.getenv("QUANTLAB_DATASET_DIR", "data/datasets")
    hithink_api_key: str = os.getenv("HITHINK_API_KEY", "")
    hithink_base_url: str = os.getenv("HITHINK_BASE_URL", "")
    sync_enabled: bool = _flag("QUANTLAB_SYNC_ENABLED", True)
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
            # 公网演示与本地研究使用不同数据库文件，物理隔离未授权数据
            if self.is_public_deploy and self.db_path == "data/quantlab.duckdb":
                p = Path("data/demo-public.duckdb")
            p = ROOT / p
        return p

    @property
    def dataset_path(self) -> Path:
        p = Path(self.dataset_dir)
        return p if p.is_absolute() else ROOT / p


settings = Settings()
