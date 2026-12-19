"""DuckDB 持久化：单写连接 + 事务 + 锁 + 备份。

DuckDB 是嵌入式文件数据库；同一文件在进程内用一个连接、外部用 RLock 串行化写操作，
避免并发写冲突。读操作同样经锁，保证一致性。
"""
from __future__ import annotations
import shutil
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from app.core.config import settings

_LOCK = threading.RLock()
_CONN: duckdb.DuckDBPyConnection | None = None
SCHEMA = Path(__file__).with_name("schema.sql")


def get_conn() -> duckdb.DuckDBPyConnection:
    global _CONN
    with _LOCK:
        if _CONN is None:
            path = settings.db_file
            path.parent.mkdir(parents=True, exist_ok=True)
            _CONN = duckdb.connect(str(path))
            _CONN.execute(SCHEMA.read_text(encoding="utf-8"))
        return _CONN


@contextmanager
def transaction():
    """显式事务：异常时回滚。"""
    with _LOCK:
        con = get_conn()
        con.execute("BEGIN TRANSACTION")
        try:
            yield con
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise


def close_conn() -> None:
    global _CONN
    with _LOCK:
        if _CONN is not None:
            _CONN.close()
            _CONN = None


def backup(target_dir: str | Path) -> list[str]:
    """导出核心表为 Parquet，作为可移植备份（真实文件，非伪造）。"""
    out = Path(target_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = []
    with _LOCK:
        con = get_conn()
        for table in ("stock_basic", "daily_bars", "quotes", "backtest_results", "sync_log"):
            p = out / f"{table}.parquet"
            con.execute(f"COPY (SELECT * FROM {table}) TO ? (FORMAT PARQUET)", [str(p)])
            written.append(str(p))
    return written


def snapshot_file_backup() -> str:
    """文件级快照（CHECKPOINT 后复制），用于持久化卷恢复。"""
    with _LOCK:
        con = get_conn()
        con.execute("CHECKPOINT")
    src = settings.db_file
    dst = src.with_name(f"{src.stem}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}.bak")
    shutil.copy2(src, dst)
    return str(dst)
