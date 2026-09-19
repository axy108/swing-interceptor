import os
import sqlite3
import datetime
import logging
from typing import List, Dict, Any, Optional
import pandas as pd
from src.config import get_settings

logger = logging.getLogger("swing-interceptor")

_DB_INITIALIZED = set()

def get_db_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Creates a thread-safe SQLite connection with WAL mode enabled and ensures schema is initialized."""
    if db_path is None:
        settings = get_settings()
        db_path = settings.database_path

    abs_path = os.path.abspath(db_path)
    os.makedirs(os.path.dirname(abs_path), exist_ok=True)
    conn = sqlite3.connect(abs_path, timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA foreign_keys=ON;")

    if abs_path not in _DB_INITIALIZED:
        _create_tables(conn)
        _DB_INITIALIZED.add(abs_path)

    return conn

def _create_tables(conn: sqlite3.Connection) -> None:
    """Internal helper to initialize all tables and indexes."""
    cursor = conn.cursor()

    # 1. Multi-Timeframe OHLCV Bar Cache
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bars (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        timeframe TEXT NOT NULL,
        timestamp TEXT NOT NULL,
        open REAL NOT NULL,
        high REAL NOT NULL,
        low REAL NOT NULL,
        close REAL NOT NULL,
        volume REAL NOT NULL,
        turnover REAL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(symbol, timeframe, timestamp)
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bars_sym_tf_time ON bars (symbol, timeframe, timestamp DESC);")

    # 2. Watchlist & Tracked Symbols
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS watchlists (
        symbol TEXT PRIMARY KEY,
        name TEXT DEFAULT 'Default',
        sector TEXT DEFAULT 'Unknown',
        industry TEXT DEFAULT 'Unknown',
        is_active INTEGER DEFAULT 1,
        added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        notes TEXT DEFAULT ''
    );
    """)

    # 3. Fundamentals Snapshot Cache
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fundamentals_cache (
        symbol TEXT PRIMARY KEY,
        market_cap REAL,
        pe_ratio REAL,
        forward_pe REAL,
        peg_ratio REAL,
        fcf_yield REAL,
        operating_margin REAL,
        debt_to_equity REAL,
        roe REAL,
        quality_score REAL,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 4. Earnings Events & History
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS earnings_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        earnings_date TEXT NOT NULL,
        eps_estimated REAL,
        eps_reported REAL,
        surprise_pct REAL,
        post_earnings_reaction_pct REAL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(symbol, earnings_date)
    );
    """)

    # 5. Swing Signals & AI Conviction Logs
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS signals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        setup_name TEXT NOT NULL,
        direction TEXT NOT NULL,
        timeframe TEXT NOT NULL,
        trigger_price REAL NOT NULL,
        suggested_entry REAL NOT NULL,
        suggested_stop_loss REAL NOT NULL,
        suggested_take_profit REAL NOT NULL,
        allocated_capital REAL NOT NULL,
        share_count INTEGER NOT NULL,
        target_profit_usd REAL NOT NULL,
        conviction_score REAL NOT NULL,
        rationale TEXT NOT NULL,
        mtf_alignment TEXT,
        status TEXT DEFAULT 'PENDING',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_signals_sym ON signals (symbol, created_at DESC);")

    # 6. Automated Paper Trading Journal
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS paper_trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        signal_id INTEGER,
        symbol TEXT NOT NULL,
        direction TEXT NOT NULL,
        entry_price REAL NOT NULL,
        entry_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        shares INTEGER NOT NULL,
        allocated_capital REAL NOT NULL,
        stop_loss REAL NOT NULL,
        take_profit REAL NOT NULL,
        status TEXT DEFAULT 'OPEN',
        exit_price REAL,
        exit_time TIMESTAMP,
        realized_pnl REAL DEFAULT 0.0,
        return_pct REAL DEFAULT 0.0,
        notes TEXT,
        FOREIGN KEY(signal_id) REFERENCES signals(id)
    );
    """)

    # 7. Telemetry & Observability
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS telemetry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type TEXT NOT NULL,
        symbol TEXT,
        timeframe TEXT,
        duration_ms INTEGER,
        prompt_tokens INTEGER DEFAULT 0,
        completion_tokens INTEGER DEFAULT 0,
        cost_usd REAL DEFAULT 0.0,
        status TEXT,
        details TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # 8. Saved Deep Dive Evaluations (Persistent Multi-Pillar Analysis)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS deep_dive_evaluations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        setup_name TEXT,
        triggered INTEGER DEFAULT 0,
        score_pct REAL,
        quality_score REAL,
        sector_score REAL,
        ai_conviction_score REAL,
        full_payload TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_eval_sym_created ON deep_dive_evaluations (symbol, created_at DESC);")

    conn.commit()

def init_database(db_path: Optional[str] = None) -> None:
    """Explicitly initializes all database tables, indexes, and initial records."""
    conn = get_db_connection(db_path)
    conn.close()
    logger.info(f"Database initialized successfully at {db_path or 'default'}.")

# ------------------------------------------------------------------------------
# CRUD Helper Functions
# ------------------------------------------------------------------------------

def save_bars(symbol: str, timeframe: str, df: pd.DataFrame, db_path: Optional[str] = None) -> int:
    """Saves or updates multi-timeframe OHLCV bars into database."""
    if df.empty:
        return 0

    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    records = []
    
    for idx, row in df.iterrows():
        ts = str(idx) if not isinstance(row.get('timestamp'), str) else str(row['timestamp'])
        records.append((
            symbol.upper(),
            timeframe.lower(),
            ts,
            float(row['open']),
            float(row['high']),
            float(row['low']),
            float(row['close']),
            float(row.get('volume', 0)),
            float(row.get('turnover', 0))
        ))

    cursor.executemany("""
    INSERT INTO bars (symbol, timeframe, timestamp, open, high, low, close, volume, turnover)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(symbol, timeframe, timestamp) DO UPDATE SET
        open=excluded.open,
        high=excluded.high,
        low=excluded.low,
        close=excluded.close,
        volume=excluded.volume,
        turnover=excluded.turnover;
    """, records)

    count = cursor.rowcount
    conn.commit()
    conn.close()
    return count

def get_bars(symbol: str, timeframe: str, limit: int = 250, db_path: Optional[str] = None) -> pd.DataFrame:
    """Retrieves the latest cached bars for symbol and timeframe as a sorted DataFrame (ascending)."""
    conn = get_db_connection(db_path)
    query = """
    SELECT timestamp, open, high, low, close, volume, turnover
    FROM (
        SELECT timestamp, open, high, low, close, volume, turnover
        FROM bars
        WHERE symbol = ? AND timeframe = ?
        ORDER BY timestamp DESC
        LIMIT ?
    )
    ORDER BY timestamp ASC;
    """
    df = pd.read_sql_query(query, conn, params=(symbol.upper(), timeframe.lower(), limit))
    conn.close()
    return df

def save_signal(signal_data: Dict[str, Any], db_path: Optional[str] = None) -> int:
    """Saves a newly generated swing signal into database."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO signals (
        symbol, setup_name, direction, timeframe, trigger_price,
        suggested_entry, suggested_stop_loss, suggested_take_profit,
        allocated_capital, share_count, target_profit_usd,
        conviction_score, rationale, mtf_alignment, status
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """, (
        signal_data['symbol'].upper(),
        signal_data['setup_name'],
        signal_data.get('direction', 'LONG'),
        signal_data.get('timeframe', '1d'),
        float(signal_data['trigger_price']),
        float(signal_data['suggested_entry']),
        float(signal_data['suggested_stop_loss']),
        float(signal_data['suggested_take_profit']),
        float(signal_data.get('allocated_capital', 100000.0)),
        int(signal_data.get('share_count', 100)),
        float(signal_data.get('target_profit_usd', 5000.0)),
        float(signal_data['conviction_score']),
        signal_data.get('rationale', ''),
        signal_data.get('mtf_alignment', ''),
        signal_data.get('status', 'PENDING')
    ))
    signal_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return signal_id

def record_telemetry_event(
    event_type: str,
    symbol: Optional[str] = None,
    timeframe: Optional[str] = None,
    duration_ms: Optional[int] = None,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    cost_usd: float = 0.0,
    status: Optional[str] = None,
    details: Optional[str] = None,
    db_path: Optional[str] = None
) -> None:
    """Records an observability / telemetry event."""
    try:
        conn = get_db_connection(db_path)
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO telemetry (
            event_type, symbol, timeframe, duration_ms,
            prompt_tokens, completion_tokens, cost_usd, status, details
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            event_type, symbol, timeframe, duration_ms,
            prompt_tokens, completion_tokens, cost_usd, status, details
        ))
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Failed to record telemetry: {str(e)}")

def add_watchlist_ticker(symbol: str, name: str = "Default", sector: str = "Unknown", db_path: Optional[str] = None) -> bool:
    """Adds a ticker to the active monitoring watchlist."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO watchlists (symbol, name, sector, is_active)
    VALUES (?, ?, ?, 1)
    ON CONFLICT(symbol) DO UPDATE SET is_active=1, sector=excluded.sector;
    """, (symbol.upper(), name, sector))
    conn.commit()
    conn.close()
    return True

def get_active_watchlist(db_path: Optional[str] = None) -> List[str]:
    """Returns all actively tracked tickers from watchlists table."""
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT symbol FROM watchlists WHERE is_active = 1 ORDER BY symbol ASC;")
    rows = cursor.fetchall()
    conn.close()
    return [r[0] for r in rows]

def save_deep_dive_evaluation(symbol: str, data: Dict[str, Any], db_path: Optional[str] = None) -> int:
    """Saves a complete 4-pillar deep dive evaluation into the database for instant recall."""
    import json
    conn = get_db_connection(db_path)
    cursor = conn.cursor()

    sym = symbol.upper().strip()
    triggered = 1 if data.get("triggered") else 0
    sig = data.get("signal") or {}
    setup_name = sig.get("setup_name") if triggered else (data.get("setup_name") or "None")

    mtf = data.get("mtf_confluence") or {}
    score_pct = float(mtf.get("score_pct", 0.0) or 0.0)

    fund = data.get("fundamental_eval") or {}
    quality_score = float(fund.get("quality_score", 0.0) or 0.0)

    sector = data.get("sector_trend") or {}
    sector_score = float(sector.get("sector_strength_score", 0.0) or 0.0)

    ai = data.get("ai_result") or {}
    ai_conviction = float(ai.get("confidence_score", 0.0) or 0.0)

    from datetime import datetime, timezone
    if "evaluated_at" not in data or not data["evaluated_at"]:
        data["evaluated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    payload_str = json.dumps(data)

    cursor.execute("""
    INSERT INTO deep_dive_evaluations (
        symbol, setup_name, triggered, score_pct, quality_score,
        sector_score, ai_conviction_score, full_payload
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?);
    """, (
        sym, setup_name, triggered, score_pct, quality_score,
        sector_score, ai_conviction, payload_str
    ))

    eval_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return eval_id

def get_latest_deep_dive_evaluation(symbol: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Retrieves the most recent saved 4-pillar deep dive evaluation for a symbol."""
    import json
    conn = get_db_connection(db_path)
    cursor = conn.cursor()
    cursor.execute("""
    SELECT full_payload, created_at
    FROM deep_dive_evaluations
    WHERE symbol = ?
    ORDER BY created_at DESC
    LIMIT 1;
    """, (symbol.upper().strip(),))
    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    try:
        data = json.loads(row[0])
        eval_at = data.get("evaluated_at")
        if not eval_at or not (eval_at.endswith("Z") or "+" in eval_at):
            raw_dt = str(row[1]).replace(" ", "T")
            if not raw_dt.endswith("Z"):
                raw_dt += "Z"
            data["evaluated_at"] = raw_dt
        return data
    except Exception as e:
        logger.error(f"Error deserializing deep dive evaluation for {symbol}: {str(e)}")
        return None

