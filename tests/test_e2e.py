import os
import tempfile
import pytest
from src.database import init_database, get_active_watchlist, add_watchlist_ticker
from src.monitor.daemon import SwingMonitoringDaemon

@pytest.fixture
def temp_db():
    temp_dir = tempfile.mkdtemp()
    db_file = os.path.join(temp_dir, "test_e2e.db")
    init_database(db_file)
    yield db_file
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
        except Exception:
            pass

def test_e2e_ticker_analysis(temp_db):
    daemon = SwingMonitoringDaemon(db_path=temp_db)
    result = daemon.analyze_ticker("AAPL")
    
    assert result is not None
    assert result["symbol"] == "AAPL"
    assert result["current_price"] > 0
    assert "mtf_confluence" in result
    assert "fundamental_eval" in result
    assert "sector_trend" in result

def test_e2e_scan_cycle(temp_db):
    add_watchlist_ticker("AAPL", db_path=temp_db)
    add_watchlist_ticker("MSFT", db_path=temp_db)

    daemon = SwingMonitoringDaemon(db_path=temp_db)
    results = daemon.run_scan_cycle()
    
    assert len(results) >= 2
    for r in results:
        assert r["symbol"] in ["AAPL", "MSFT"]
