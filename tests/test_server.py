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

def test_deepdive_endpoint(client):
    # Test un-evaluated symbol
    res_none = client.get("/api/deepdive/NONEXISTENT")
    assert res_none.status_code == 200
    assert res_none.json()["status"] == "NOT_FOUND"

    # Seed an evaluation
    from src.database import save_deep_dive_evaluation
    eval_payload = {
        "symbol": "MSFT",
        "current_price": 493.78,
        "triggered": False,
        "mtf_confluence": {"score_pct": 75.0, "daily_context": "ABOVE_EMA200"},
        "fundamental_eval": {"quality_score": 9.2},
        "sector_trend": {"sector_strength_score": 8.5},
        "ai_result": {"confidence_score": 8.5, "status": "WATCHLIST"}
    }
    save_deep_dive_evaluation("MSFT", eval_payload)

    # Query via endpoint
    res_found = client.get("/api/deepdive/MSFT")
    assert res_found.status_code == 200
    data = res_found.json()
    assert data["status"] == "SUCCESS"
    assert data["symbol"] == "MSFT"
    assert data["data"]["fundamental_eval"]["quality_score"] == 9.2

def test_bars_endpoint_with_kronos_forecast(client):
    from src.database import save_deep_dive_evaluation
    eval_payload = {
        "symbol": "AAPL",
        "current_price": 230.0,
        "triggered": False,
        "kronos": {
            "win_probability_pct": 72.0,
            "expected_return_pct": 5.4,
            "trajectory": [
                {"step": 0, "time": "2026-09-18", "predicted_price": 230.0}
            ]
        }
    }
    save_deep_dive_evaluation("AAPL", eval_payload)

    res = client.get("/api/bars/AAPL?timeframe=1d")
    assert res.status_code == 200
    data = res.json()
    assert "kronos_forecast" in data
    assert data["kronos_forecast"] is not None
    assert data["kronos_forecast"]["win_probability_pct"] == 72.0

@pytest.mark.asyncio
async def test_live_reload_endpoint():
    from src.server import live_reload_sse
    resp = await live_reload_sse()
    assert resp.media_type == "text/event-stream"
    gen = resp.body_iterator
    first_event = await anext(gen)
    assert "data: connected" in first_event


