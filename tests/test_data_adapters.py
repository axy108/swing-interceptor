import pytest
import pandas as pd
from src.data.webull_client import WebullClientAdapter
from src.data.yfinance_client import YahooFinanceAdapter

def test_webull_client_mock_mode():
    client = WebullClientAdapter(dry_run=True)
    assert client.is_mock is True

    df = client.get_bars("AAPL", timeframe="1d", count=50, use_cache=False)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 50
    assert "open" in df.columns
    assert "high" in df.columns
    assert "low" in df.columns
    assert "close" in df.columns
    assert "volume" in df.columns

def test_yfinance_profile_retrieval():
    adapter = YahooFinanceAdapter()
    profile = adapter.get_company_profile("AAPL")
    
    assert profile["symbol"] == "AAPL"
    assert "sector" in profile
    assert profile["sector"] in ["Technology", "Unknown"]
    assert profile["pe_ratio"] is not None
    assert profile["dollar_volume_est"] > 0

def test_yfinance_historical_bars():
    adapter = YahooFinanceAdapter()
    df = adapter.get_historical_bars("AAPL", timeframe="1d", count=10)
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert "timestamp" in df.columns
    assert "close" in df.columns
    # Verify timestamps are unique and ascending
    assert df["timestamp"].is_monotonic_increasing
    assert df["timestamp"].nunique() == len(df)

