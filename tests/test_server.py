import pytest
from fastapi.testclient import TestClient
from src.server import app

@pytest.fixture
def client():
    return TestClient(app)

def test_server_status_endpoint(client):
    res = client.get("/api/status")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ONLINE"
    assert "market_open" in data
    assert "daemon_running" in data

def test_watchlist_endpoints(client):
    # Add a test ticker
    res_add = client.post("/api/watchlist/add", json={"symbol": "TSLA"})
    assert res_add.status_code == 200
    assert "TSLA" in res_add.json()["watchlist"]

    # Get watchlist
    res_get = client.get("/api/watchlist")
    assert res_get.status_code == 200
    assert "TSLA" in res_get.json()["watchlist"]

def test_bars_endpoint(client):
    res = client.get("/api/bars/AAPL?timeframe=1d&count=30")
    assert res.status_code == 200
    data = res.json()
    assert data["symbol"] == "AAPL"
    assert "candlesticks" in data
    assert len(data["candlesticks"]) > 0
    assert "ema_20" in data
    assert "ema_50" in data
    assert "ema_200" in data

def test_paper_portfolio_endpoints(client):
    res = client.get("/api/paper/summary")
    assert res.status_code == 200
    data = res.json()
    assert "open_positions" in data
    assert "total_realized_pnl" in data

    res_trades = client.get("/api/paper/trades")
    assert res_trades.status_code == 200
    assert "trades" in res_trades.json()

def test_serve_index_html(client):
    res = client.get("/")
    assert res.status_code == 200
