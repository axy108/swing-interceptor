import pytest
import datetime
from zoneinfo import ZoneInfo
from src.config import Settings, get_settings, is_market_open

def test_settings_initialization():
    settings = get_settings()
    assert settings.deepseek_model is not None
    assert settings.capital_per_trade_min >= 100000.0
    assert settings.target_profit_min >= 5000.0
    assert len(settings.default_tickers_list) > 0
    assert "AAPL" in settings.default_tickers_list

def test_is_market_open():
    tz_ny = ZoneInfo("America/New_York")
    
    # Test a Wednesday at 11:00 AM EST (should be open)
    wed_open = datetime.datetime(2026, 9, 23, 11, 0, 0, tzinfo=tz_ny)
    assert is_market_open(wed_open) is True

    # Test a Saturday at 11:00 AM EST (should be closed)
    sat = datetime.datetime(2026, 9, 26, 11, 0, 0, tzinfo=tz_ny)
    assert is_market_open(sat) is False

    # Test a Wednesday at 8:00 AM EST (pre-market, regular market closed)
    wed_early = datetime.datetime(2026, 9, 23, 8, 0, 0, tzinfo=tz_ny)
    assert is_market_open(wed_early) is False
