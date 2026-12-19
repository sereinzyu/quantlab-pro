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
    provider: str = os.getenv("QUANTLAB_DATA_PROVIDER", "tencent")
    db_path: str = os.getenv("QUANTLAB_DB_PATH", "data/quantlab.duckdb")
    cache_dir: str = os.getenv("QUANTLAB_CACHE_DIR", "data/cache")
    hithink_api_key: str = os.getenv("HITHINK_API_KEY", "")
    hithink_base_url: str = os.getenv("HITHINK_BASE_URL", "")
    sync_enabled: bool = _flag("QUANTLAB_SYNC_ENABLED", True)
    sync_hour: int = int(os.getenv("QUANTLAB_SYNC_HOUR", "15"))
    sync_minute: int = int(os.getenv("QUANTLAB_SYNC_MINUTE", "30"))
    admin_token: str = os.getenv("QUANTLAB_ADMIN_TOKEN", "")

    @property
    def db_file(self) -> Path:
        p = Path(self.db_path)
        return p if p.is_absolute() else ROOT / p


settings = Settings()
