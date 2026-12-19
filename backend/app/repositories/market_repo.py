"""行情与同步日志的数据访问层：增量 upsert、去重、事务。"""
from __future__ import annotations
import json
from datetime import datetime

from app.core.models import DailyBar, Quote
from app.database.connection import get_conn, transaction


def upsert_stock_basic(code: str, name: str, exchange: str, is_index: bool, source: str) -> None:
    with transaction() as con:
        con.execute("""INSERT INTO stock_basic VALUES (?,?,?,?,?,current_timestamp)
            ON CONFLICT (code) DO UPDATE SET name=excluded.name, exchange=excluded.exchange,
            is_index=excluded.is_index, source=excluded.source, updated_at=excluded.updated_at""",
            [code, name, exchange, is_index, source])


def upsert_bars(bars: list[DailyBar], source: str) -> int:
    """主键 (code, trade_date, adjust) 冲突时更新，天然处理重复数据。"""
    if not bars:
        return 0
    with transaction() as con:
        con.executemany("""INSERT INTO daily_bars VALUES (?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT (code, trade_date, adjust) DO UPDATE SET
            open=excluded.open, close=excluded.close, high=excluded.high, low=excluded.low,
            volume=excluded.volume, amount=excluded.amount, source=excluded.source""",
            [[b.code, b.trade_date, b.open, b.close, b.high, b.low, b.volume, b.amount,
              b.adjust, source] for b in bars])
    return len(bars)


def upsert_quotes(quotes: list[Quote], status: str, source: str) -> int:
    if not quotes:
        return 0
    with transaction() as con:
        con.executemany("""INSERT INTO quotes VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,current_timestamp)
            ON CONFLICT (code, fetched_at) DO NOTHING""",
            [[q.code, q.name, q.price, q.prev_close, q.open, q.high, q.low, q.change, q.pct_change,
              q.volume, q.amount, q.turnover_rate, q.pe_ratio, q.total_market_cap,
              q.limit_up, q.limit_down, q.quote_time, status, source] for q in quotes])
    return len(quotes)


def get_bars(code: str, start: str, end: str, adjust: str = "qfq") -> list[dict]:
    con = get_conn()
    rows = con.execute("""SELECT code, CAST(trade_date AS VARCHAR), open, close, high, low, volume, amount, adjust, source
        FROM daily_bars WHERE code=? AND adjust=? AND trade_date BETWEEN CAST(? AS DATE) AND CAST(? AS DATE)
        ORDER BY trade_date""", [code, adjust, start, end]).fetchall()
    keys = ["code", "trade_date", "open", "close", "high", "low", "volume", "amount", "adjust", "source"]
    return [dict(zip(keys, r)) for r in rows]


def get_latest_bars(code: str, limit: int = 300, adjust: str = "qfq") -> list[dict]:
    con = get_conn()
    rows = con.execute("""SELECT code, CAST(trade_date AS VARCHAR), open, close, high, low, volume, amount, adjust, source
        FROM daily_bars WHERE code=? AND adjust=? ORDER BY trade_date DESC LIMIT ?""",
        [code, adjust, limit]).fetchall()
    keys = ["code", "trade_date", "open", "close", "high", "low", "volume", "amount", "adjust", "source"]
    return [dict(zip(keys, reversed(list(r)) if False else list(r))) for r in reversed(rows)]


def coverage() -> dict:
    con = get_conn()
    row = con.execute("""SELECT count(*), count(DISTINCT code), min(trade_date), max(trade_date)
                        FROM daily_bars""").fetchone()
    stocks = con.execute("SELECT count(*) FROM stock_basic").fetchone()[0]
    quotes = con.execute("SELECT count(*) FROM quotes").fetchone()[0]
    return {"bar_rows": row[0], "symbols": row[1],
            "first_date": str(row[2]) if row[2] else None,
            "last_date": str(row[3]) if row[3] else None,
            "stock_basic_rows": stocks, "quote_rows": quotes}


def log_sync(task: str, status: str, rows: int = 0, attempt: int = 1,
             reason: str | None = None, started_at: datetime | None = None) -> None:
    with transaction() as con:
        next_id = con.execute("SELECT coalesce(max(id),0)+1 FROM sync_log").fetchone()[0]
        con.execute("INSERT INTO sync_log VALUES (?,?,?,?,?,?,?,?)",
                    [next_id, task, status, rows, attempt, reason,
                     started_at or datetime.now(), datetime.now()])


def recent_syncs(limit: int = 20) -> list[dict]:
    con = get_conn()
    rows = con.execute("""SELECT id, task, status, rows_written, attempt, reason,
        CAST(started_at AS VARCHAR), CAST(finished_at AS VARCHAR)
        FROM sync_log ORDER BY id DESC LIMIT ?""", [limit]).fetchall()
    keys = ["id", "task", "status", "rows_written", "attempt", "reason", "started_at", "finished_at"]
    return [dict(zip(keys, r)) for r in rows]


def save_backtest(run_id: str, result: dict) -> None:
    with transaction() as con:
        con.execute("""INSERT INTO backtest_results VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,current_timestamp)
            ON CONFLICT (run_id) DO NOTHING""",
            [run_id, result.get("code"), result.get("strategy"), json.dumps(result.get("params"), ensure_ascii=False),
             result.get("start_date"), result.get("end_date"), result.get("initial_capital"),
             result.get("fee_rate"), result.get("tax_rate"), result.get("slippage"),
             result.get("metrics", {}).get("total_return"), result.get("metrics", {}).get("annual_return"),
             result.get("metrics", {}).get("max_drawdown"), result.get("metrics", {}).get("sharpe"),
             result.get("metrics", {}).get("sortino"), result.get("metrics", {}).get("win_rate"),
             result.get("metrics", {}).get("trade_count"),
             json.dumps(result.get("equity_curve"), ensure_ascii=False),
             json.dumps(result.get("trades"), ensure_ascii=False),
             json.dumps(result.get("disclosures"), ensure_ascii=False), result.get("source")])


def list_backtests(limit: int = 20) -> list[dict]:
    con = get_conn()
    rows = con.execute("""SELECT run_id, code, strategy, params, CAST(start_date AS VARCHAR),
        CAST(end_date AS VARCHAR), total_return, annual_return, max_drawdown, sharpe, sortino, win_rate,
        trade_count, CAST(created_at AS VARCHAR) FROM backtest_results ORDER BY created_at DESC LIMIT ?""",
        [limit]).fetchall()
    keys = ["run_id", "code", "strategy", "params", "start_date", "end_date", "total_return",
            "annual_return", "max_drawdown", "sharpe", "sortino", "win_rate", "trade_count", "created_at"]
    return [dict(zip(keys, r)) for r in rows]
