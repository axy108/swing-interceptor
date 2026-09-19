import os
import tempfile
import pytest
import pandas as pd
from src.database import (
    init_database,
    save_bars,
    get_bars,
    save_signal,
    add_watchlist_ticker,
    get_active_watchlist,
    record_telemetry_event,
    save_deep_dive_evaluation,
    get_latest_deep_dive_evaluation
)

@pytest.fixture
def temp_db():
    temp_dir = tempfile.mkdtemp()
    db_file = os.path.join(temp_dir, "test_scanner.db")
    init_database(db_file)
    yield db_file
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except Exception:
            pass

def test_database_initialization(temp_db):
    assert os.path.exists(temp_db)

def test_watchlist_operations(temp_db):
    add_watchlist_ticker("AAPL", name="Tech Giants", sector="Technology", db_path=temp_db)
    add_watchlist_ticker("MSFT", name="Tech Giants", sector="Technology", db_path=temp_db)
    
    symbols = get_active_watchlist(db_path=temp_db)
    assert "AAPL" in symbols
    assert "MSFT" in symbols

def test_bars_caching(temp_db):
    df = pd.DataFrame([
        {"timestamp": "2026-09-18 09:30:00", "open": 220.0, "high": 225.0, "low": 219.0, "close": 224.0, "volume": 1500000},
        {"timestamp": "2026-09-18 10:30:00", "open": 224.0, "high": 226.0, "low": 223.5, "close": 225.5, "volume": 1200000},
    ])
    
    saved = save_bars("AAPL", "1h", df, db_path=temp_db)
    assert saved >= 2
    
    retrieved = get_bars("AAPL", "1h", limit=10, db_path=temp_db)
    assert len(retrieved) == 2
    assert float(retrieved.iloc[0]["close"]) == 224.0

def test_signals_saving(temp_db):
    signal_data = {
        "symbol": "NVDA",
        "setup_name": "EMA 200 Swing Bounce",
        "direction": "LONG",
        "timeframe": "1d",
        "trigger_price": 115.50,
        "suggested_entry": 115.25,
        "suggested_stop_loss": 111.00,
        "suggested_take_profit": 122.50,
        "allocated_capital": 200000.0,
        "share_count": 1735,
        "target_profit_usd": 7373.75,
        "conviction_score": 9.2,
        "rationale": "High-volume hammer bounce on 200 EMA with RSI divergence.",
        "mtf_alignment": "1W: Bullish, 1D: Bouncing, 4H: Turning Bullish",
        "status": "APPROVED"
    }
    
    sig_id = save_signal(signal_data, db_path=temp_db)
    assert sig_id > 0

def test_telemetry_recording(temp_db):
    record_telemetry_event(
        event_type="test_scan",
        symbol="GOOGL",
        timeframe="4h",
        duration_ms=45,
        prompt_tokens=150,
        completion_tokens=50,
        cost_usd=0.0001,
        status="SUCCESS",
        details="Unit test telemetry event",
        db_path=temp_db
    )

def test_deep_dive_evaluation_persistence(temp_db):
    eval_data = {
        "symbol": "AAPL",
        "current_price": 336.13,
        "triggered": True,
        "signal": {
            "setup_name": "EMA 200 Swing Bounce",
            "direction": "LONG",
            "suggested_entry": 335.50
        },
        "mtf_confluence": {
            "score_pct": 85.0,
            "weekly_trend": "BULLISH"
        },
        "fundamental_eval": {
            "quality_score": 9.5,
            "tier": "TIER_1_BLUE_CHIP"
        },
        "sector_trend": {
            "sector_strength_score": 8.0,
            "sector_status": "BULLISH_EXPANSION"
        },
        "ai_result": {
            "confidence_score": 9.0,
            "status": "APPROVED",
            "rationale": "Strong EMA 200 bounce"
        }
    }

    eval_id = save_deep_dive_evaluation("AAPL", eval_data, db_path=temp_db)
    assert eval_id > 0

    retrieved = get_latest_deep_dive_evaluation("AAPL", db_path=temp_db)
    assert retrieved is not None
    assert retrieved["symbol"] == "AAPL"
    assert retrieved["triggered"] is True
    assert retrieved["fundamental_eval"]["quality_score"] == 9.5
    assert retrieved["ai_result"]["confidence_score"] == 9.0
    assert "evaluated_at" in retrieved

