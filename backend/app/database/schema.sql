-- QuantLab Pro DuckDB 表结构（幂等）
CREATE TABLE IF NOT EXISTS stock_basic (
    code VARCHAR PRIMARY KEY,
    name VARCHAR NOT NULL,
    exchange VARCHAR NOT NULL,
    is_index BOOLEAN DEFAULT FALSE,
    source VARCHAR,
    updated_at TIMESTAMP DEFAULT current_timestamp
);
CREATE TABLE IF NOT EXISTS quotes (
    code VARCHAR NOT NULL,
    name VARCHAR,
    price DOUBLE, prev_close DOUBLE, open DOUBLE, high DOUBLE, low DOUBLE,
    change DOUBLE, pct_change DOUBLE, volume DOUBLE, amount DOUBLE,
    turnover_rate DOUBLE, pe_ratio DOUBLE, total_market_cap DOUBLE,
    limit_up DOUBLE, limit_down DOUBLE, quote_time VARCHAR,
    status VARCHAR, source VARCHAR, fetched_at TIMESTAMP DEFAULT current_timestamp,
    PRIMARY KEY (code, fetched_at)
);
CREATE TABLE IF NOT EXISTS daily_bars (
    code VARCHAR NOT NULL,
    trade_date DATE NOT NULL,
    open DOUBLE, close DOUBLE, high DOUBLE, low DOUBLE,
    volume DOUBLE, amount DOUBLE, adjust VARCHAR DEFAULT 'qfq',
    source VARCHAR,
    PRIMARY KEY (code, trade_date, adjust)
);
CREATE TABLE IF NOT EXISTS indicator_values (
    code VARCHAR, trade_date DATE, indicator VARCHAR, params VARCHAR,
    value DOUBLE, value2 DOUBLE, value3 DOUBLE,
    PRIMARY KEY (code, trade_date, indicator, params)
);
CREATE TABLE IF NOT EXISTS backtest_results (
    run_id VARCHAR PRIMARY KEY,
    code VARCHAR, strategy VARCHAR, params VARCHAR,
    start_date DATE, end_date DATE,
    initial_capital DOUBLE, fee_rate DOUBLE, tax_rate DOUBLE, slippage DOUBLE,
    total_return DOUBLE, annual_return DOUBLE, max_drawdown DOUBLE,
    sharpe DOUBLE, sortino DOUBLE, win_rate DOUBLE, trade_count INTEGER,
    equity_curve VARCHAR,  -- JSON
    trades VARCHAR,       -- JSON
    disclosures VARCHAR,  -- JSON：数据不足时明确披露的规则
    source VARCHAR, created_at TIMESTAMP DEFAULT current_timestamp
);
CREATE TABLE IF NOT EXISTS market_stats (
    stat_date DATE, metric VARCHAR, value DOUBLE, detail VARCHAR, source VARCHAR,
    PRIMARY KEY (stat_date, metric)
);
CREATE TABLE IF NOT EXISTS sync_log (
    id INTEGER PRIMARY KEY,        -- 由插入时取 max(id)+1，DuckDB 无 autoincrement
    task VARCHAR, status VARCHAR, rows_written INTEGER DEFAULT 0,
    attempt INTEGER DEFAULT 1, reason VARCHAR,
    started_at TIMESTAMP, finished_at TIMESTAMP
);
