import os
import sys
import time
from datetime import datetime, timezone
import asyncio
import logging
from typing import Dict, Any, Optional, List
import pandas as pd
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from src.config import get_settings, is_market_open
from src.database import (
    get_active_watchlist,
    add_watchlist_ticker,
    get_db_connection,
    init_database,
    get_latest_deep_dive_evaluation,
    save_deep_dive_evaluation
)
from src.data.webull_client import WebullClientAdapter
from src.analysis.technical import calculate_technical_indicators
from src.monitor.daemon import SwingMonitoringDaemon
from src.execution.paper import PaperTradingJournal

logger = logging.getLogger("swing-interceptor")

app = FastAPI(title="SwingInterceptor Visual Workstation", version="1.1.0")

# Mount Static Files
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Daemon and Subagent instances
daemon = SwingMonitoringDaemon()
paper_journal = PaperTradingJournal()
webull = WebullClientAdapter()
daemon_task: Optional[asyncio.Task] = None

class AddTickerPayload(BaseModel):
    symbol: str

@app.get("/")
def serve_index():
    """Serves the primary visual dashboard."""
    index_path = os.path.join(static_dir, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "SwingInterceptor API is running. Create static/index.html to view dashboard."}

@app.get("/api/status")
def get_system_status():
    """Returns real-time status of the market, daemon, and watchlists."""
    symbols = get_active_watchlist()
    return {
        "status": "ONLINE",
        "market_open": is_market_open(),
        "daemon_running": daemon.is_running,
        "tracked_symbols_count": len(symbols),
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }

@app.get("/api/dev/live-reload")
async def live_reload_sse():
    """
    Server-Sent Events (SSE) stream for hot reloading the browser UI.
    Watches mtime of files in src/static and sends 'data: reload\n\n' on changes.
    """
    async def event_generator():
        def get_mtimes():
            mtimes = {}
            for root, _, files in os.walk(static_dir):
                for f in files:
                    fp = os.path.join(root, f)
                    try:
                        mtimes[fp] = os.path.getmtime(fp)
                    except OSError:
                        pass
            return mtimes

        last_mtimes = get_mtimes()
        yield "data: connected\n\n"

        while True:
            await asyncio.sleep(0.6)
            current_mtimes = get_mtimes()
            if current_mtimes != last_mtimes:
                last_mtimes = current_mtimes
                yield "data: reload\n\n"
            else:
                yield ": keepalive\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

@app.get("/api/watchlist")
def get_watchlist():
    """Retrieves all active watchlist tickers."""
    return {"watchlist": get_active_watchlist()}

@app.post("/api/watchlist/add")
def add_to_watchlist(payload: AddTickerPayload):
    """Adds a ticker to the active watchlist."""
    sym = payload.symbol.upper().strip()
    if not sym:
        raise HTTPException(status_code=400, detail="Symbol cannot be empty.")
    add_watchlist_ticker(sym)
    return {"status": "SUCCESS", "message": f"Added {sym} to watchlist.", "watchlist": get_active_watchlist()}

@app.delete("/api/watchlist/{symbol}")
def remove_from_watchlist(symbol: str):
    """Deactivates a ticker in the watchlist."""
    sym = symbol.upper().strip()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE watchlists SET is_active = 0 WHERE symbol = ?;", (sym,))
    conn.commit()
    conn.close()
    return {"status": "SUCCESS", "message": f"Removed {sym} from watchlist.", "watchlist": get_active_watchlist()}

@app.get("/api/bars/{symbol}")
def get_chart_bars(symbol: str, timeframe: str = "1d", count: int = 250, refresh: bool = False):
    """
    Fetches multi-timeframe OHLCV bars with computed technical indicators
    formatted specifically for TradingView Lightweight Charts.
    Guarantees strictly ascending, unique timestamps.
    Leverages SQLite local cache by default, with refresh=true for live re-fetch.
    """
    sym = symbol.upper().strip()
    df = webull.get_bars(sym, timeframe=timeframe, count=count, use_cache=not refresh)
    if df.empty:
        raise HTTPException(status_code=404, detail=f"No bar data available for {sym} ({timeframe}).")

    df = calculate_technical_indicators(df, timeframe)

    candlesticks = []
    volume_bars = []
    ema_20_line = []
    ema_50_line = []
    ema_200_line = []

    seen_times = set()

    for _, row in df.iterrows():
        ts_str = str(row['timestamp'])
        try:
            dt = pd.to_datetime(ts_str)
            if timeframe in ['1d', '1w']:
                time_val = dt.strftime('%Y-%m-%d')
            else:
                time_val = int(dt.timestamp())
        except Exception:
            time_val = ts_str[:10] if timeframe in ['1d', '1w'] else ts_str

        # TradingView Lightweight Charts requires strictly unique ascending time entries!
        if time_val in seen_times:
            continue
        seen_times.add(time_val)

        o = float(row['open'])
        h = float(row['high'])
        l = float(row['low'])
        c = float(row['close'])
        v = float(row.get('volume', 0))

        candlesticks.append({"time": time_val, "open": o, "high": h, "low": l, "close": c})
        
        vol_color = "rgba(46, 213, 115, 0.4)" if c >= o else "rgba(255, 71, 87, 0.4)"
        volume_bars.append({"time": time_val, "value": v, "color": vol_color})

        if 'ema_20' in row and not pd.isna(row['ema_20']):
            ema_20_line.append({"time": time_val, "value": round(float(row['ema_20']), 2)})
        if 'ema_50' in row and not pd.isna(row['ema_50']):
            ema_50_line.append({"time": time_val, "value": round(float(row['ema_50']), 2)})
        if 'ema_200' in row and not pd.isna(row['ema_200']) and float(row['ema_200']) > 0:
            ema_200_line.append({"time": time_val, "value": round(float(row['ema_200']), 2)})

    # Attach saved Kronos forecast if available
    saved_eval = get_latest_deep_dive_evaluation(sym)
    kronos_forecast = None
    if saved_eval and isinstance(saved_eval, dict):
        kronos_forecast = saved_eval.get("kronos")

    return {
        "symbol": sym,
        "timeframe": timeframe,
        "current_price": float(df['close'].iloc[-1]),
        "candlesticks": candlesticks,
        "volume": volume_bars,
        "ema_20": ema_20_line,
        "ema_50": ema_50_line,
        "ema_200": ema_200_line,
        "kronos_forecast": kronos_forecast,
        "indicators": {
            "atr_14": round(float(df['atr_14'].iloc[-1]), 2) if 'atr_14' in df else 0,
            "rsi_14": round(float(df['rsi_14'].iloc[-1]), 1) if 'rsi_14' in df else 50,
            "macd_hist": round(float(df['macd_hist'].iloc[-1]), 4) if 'macd_hist' in df else 0,
            "rvol": round(float(df['rvol'].iloc[-1]), 2) if 'rvol' in df else 1.0
        }
    }

@app.get("/api/analyze/{symbol}")
def run_deep_analysis(symbol: str):
    """Executes the full 4-pillar deep dive on demand and persists it."""
    sym = symbol.upper().strip()
    result = daemon.analyze_ticker(sym)
    if not result:
        raise HTTPException(status_code=500, detail=f"Failed to analyze {sym}.")
    # Add evaluated_at timestamp in UTC ISO format
    result["evaluated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Ensure saved in database
    save_deep_dive_evaluation(sym, result)
    return result

@app.get("/api/deepdive/{symbol}")
def get_saved_deep_dive(symbol: str):
    """Retrieves the latest persisted 4-pillar deep dive evaluation from SQLite."""
    sym = symbol.upper().strip()
    evaluation = get_latest_deep_dive_evaluation(sym)
    if not evaluation:
        return {"status": "NOT_FOUND", "symbol": sym, "data": None}
    return {"status": "SUCCESS", "symbol": sym, "data": evaluation}

@app.get("/api/signals")
def get_recent_signals(limit: int = 25):
    """Retrieves recent swing signals from SQLite."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, symbol, setup_name, direction, timeframe, trigger_price,
           suggested_entry, suggested_stop_loss, suggested_take_profit,
           allocated_capital, share_count, target_profit_usd,
           conviction_score, rationale, mtf_alignment, status, created_at
    FROM signals
    ORDER BY created_at DESC
    LIMIT ?;
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    
    signals = []
    for r in rows:
        signals.append({
            "id": r[0], "symbol": r[1], "setup_name": r[2], "direction": r[3],
            "timeframe": r[4], "trigger_price": r[5], "suggested_entry": r[6],
            "suggested_stop_loss": r[7], "suggested_take_profit": r[8],
            "allocated_capital": r[9], "share_count": r[10], "target_profit_usd": r[11],
            "conviction_score": r[12], "rationale": r[13], "mtf_alignment": r[14],
            "status": r[15], "created_at": r[16]
        })
    return {"signals": signals}

@app.get("/api/paper/summary")
def get_paper_summary():
    """Retrieves paper portfolio statistics."""
    return paper_journal.get_portfolio_summary()

@app.get("/api/paper/trades")
def get_paper_trades(limit: int = 50):
    """Retrieves paper trades list."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
    SELECT id, symbol, direction, entry_price, entry_time, shares,
           allocated_capital, stop_loss, take_profit, status,
           exit_price, exit_time, realized_pnl, return_pct, notes
    FROM paper_trades
    ORDER BY entry_time DESC
    LIMIT ?;
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()

    trades = []
    for r in rows:
        trades.append({
            "id": r[0], "symbol": r[1], "direction": r[2], "entry_price": r[3],
            "entry_time": r[4], "shares": r[5], "allocated_capital": r[6],
            "stop_loss": r[7], "take_profit": r[8], "status": r[9],
            "exit_price": r[10], "exit_time": r[11], "realized_pnl": r[12],
            "return_pct": r[13], "notes": r[14]
        })
    return {"trades": trades}

@app.post("/api/paper/close/{trade_id}")
def close_paper_trade(trade_id: int):
    """Manually closes an open paper trade at current market price."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT symbol, direction, entry_price, shares, allocated_capital FROM paper_trades WHERE id = ? AND status = 'OPEN';", (trade_id,))
    trade = cursor.fetchone()
    if not trade:
        conn.close()
        raise HTTPException(status_code=404, detail="Open trade not found.")

    sym, direction, entry_p, shares, cap = trade
    bars_df = webull.get_bars(sym, timeframe="1d", count=5)
    curr_p = float(bars_df['close'].iloc[-1]) if not bars_df.empty else entry_p

    realized_pnl = round(shares * (curr_p - entry_p) if direction == "LONG" else shares * (entry_p - curr_p), 2)
    return_pct = round((realized_pnl / max(1.0, cap)) * 100.0, 2)
    now_str = time.strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute("""
    UPDATE paper_trades
    SET status = 'CLOSED_MANUAL', exit_price = ?, exit_time = ?, realized_pnl = ?, return_pct = ?
    WHERE id = ?;
    """, (curr_p, now_str, realized_pnl, return_pct, trade_id))
    conn.commit()
    conn.close()

    return {"status": "SUCCESS", "message": f"Closed trade #{trade_id} at ${curr_p:.2f} (PnL: ${realized_pnl:,.2f})"}

@app.post("/api/daemon/start")
async def start_daemon_endpoint(background_tasks: BackgroundTasks):
    """Starts the background monitoring loop."""
    if daemon.is_running:
        return {"status": "ALREADY_RUNNING", "message": "Daemon is already running."}
    
    background_tasks.add_task(daemon.start_monitoring, interval_seconds=3600)
    return {"status": "SUCCESS", "message": "Swing monitoring daemon started."}

@app.post("/api/daemon/stop")
def stop_daemon_endpoint():
    """Stops the background monitoring loop."""
    daemon.stop()
    return {"status": "SUCCESS", "message": "Swing monitoring daemon stopping."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.server:app", host="127.0.0.1", port=8000, reload=True)
