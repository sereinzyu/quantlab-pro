"""DuckDB 持久化：单数据库实例 + 线程局部连接 + 事务 + 锁 + 备份。

DuckDB 是嵌入式文件数据库。同一进程只打开一次数据库文件（`_CONN`），
每个线程通过 `cursor()` 取得独立连接；DuckDB 连接对象**不是线程安全的**，
若所有线程共用一个连接，并发 `execute()` 会互相覆盖结果集（曾导致
`/api/data/manifest` 的 coverage 查询拿到其它线程的空结果而 500）。
写事务由进程级 RLock 串行化，读操作各用独立连接，互不干扰。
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
_LOCAL = threading.local()
_CONN: duckdb.DuckDBPyConnection | None = None
_ALL_CONNS: list[duckdb.DuckDBPyConnection] = []
SCHEMA = Path(__file__).with_name("schema.sql")


def get_conn() -> duckdb.DuckDBPyConnection:
    """返回当前线程专属连接（与同一数据库实例共享数据）。"""
    global _CONN
    with _LOCK:
        if _CONN is None:
            path = settings.db_file
            path.parent.mkdir(parents=True, exist_ok=True)
            _CONN = duckdb.connect(str(path))
            _CONN.execute(SCHEMA.read_text(encoding="utf-8"))
        con = getattr(_LOCAL, "conn", None)
        if con is None:
            con = _CONN.cursor()
            _LOCAL.conn = con
            _ALL_CONNS.append(con)
        return con


@contextmanager
def transaction():
    """显式事务：异常时回滚，写操作全程串行化。"""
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
        for con in _ALL_CONNS:
            try:
                con.close()
            except Exception:  # noqa: BLE001
                pass
        _ALL_CONNS.clear()
        if _CONN is not None:
            _CONN.close()
            _CONN = None
        _LOCAL.conn = None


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
