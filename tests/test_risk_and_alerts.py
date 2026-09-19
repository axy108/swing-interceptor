import os
import tempfile
import pytest
from src.risk.sizing import HighCapitalSizingCalculator, PositionSizingResult
from src.alerts.discord import DiscordAlertDispatcher
from src.execution.paper import PaperTradingJournal
from src.database import init_database

@pytest.fixture
def temp_db():
    temp_dir = tempfile.mkdtemp()
    db_file = os.path.join(temp_dir, "test_paper.db")
    init_database(db_file)
    yield db_file
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except Exception:
            pass

def test_high_capital_position_sizing():
    calc = HighCapitalSizingCalculator()
    res = calc.calculate_sizing(
        symbol="AAPL",
        entry_price=225.0,
        stop_loss=221.0,
        take_profit=236.0,
        conviction_score=9.2,
        dollar_volume_daily=5_000_000_000.0
    )

    assert isinstance(res, PositionSizingResult)
    assert res.allocated_capital >= 100000.0
    assert res.allocated_capital <= 300000.0
    assert res.target_profit_usd >= 5000.0
    assert res.risk_reward_ratio >= 2.5
    assert res.is_liquid is True

def test_discord_dispatcher_skip_on_placeholder():
    dispatcher = DiscordAlertDispatcher(webhook_url="https://discord.com/api/webhooks/...")
    sent = dispatcher.send_swing_alert(
        symbol="MSFT",
        setup_name="EMA 200 Swing Bounce",
        direction="LONG",
        conviction_score=9.0,
        entry_price=430.0,
        stop_loss=422.0,
        take_profit=450.0,
        allocated_capital=200000.0,
        share_count=465,
        target_profit_usd=9300.0,
        max_loss_usd=3720.0,
        rr_ratio=2.5,
        rationale="200 EMA test with hammer reversal.",
        mtf_summary="1W: Bullish | 1D: 200 EMA Test"
    )
    assert sent is False

def test_paper_trading_journal_lifecycle(temp_db):
    journal = PaperTradingJournal(db_path=temp_db)
    
    trade_id = journal.record_entry(
        symbol="NVDA",
        direction="LONG",
        entry_price=115.0,
        shares=1000,
        allocated_capital=115000.0,
        stop_loss=111.0,
        take_profit=123.0,
        notes="High conviction test"
    )
    assert trade_id > 0

    # Test intermediate price update (no exit)
    closed = journal.check_position_exits("NVDA", 118.0)
    assert len(closed) == 0

    # Test take-profit hit
    closed = journal.check_position_exits("NVDA", 123.50)
    assert len(closed) == 1
    assert closed[0]["status"] == "CLOSED_TP"
    assert closed[0]["realized_pnl"] > 8000.0

    summary = journal.get_portfolio_summary()
    assert summary["open_positions"] == 0
    assert summary["closed_trades"] == 1
    assert summary["win_rate_pct"] == 100.0
    assert summary["total_realized_pnl"] > 0
