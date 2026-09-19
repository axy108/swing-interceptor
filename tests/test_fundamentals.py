import pytest
import pandas as pd
from src.analysis.fundamentals import FundamentalQualityEvaluator
from src.analysis.earnings import EarningsOverreactionDetector
from src.analysis.sector import SectorMomentumAnalyzer

def test_fundamental_quality_evaluation():
    profile = {
        "symbol": "AAPL",
        "market_cap": 3_500_000_000_000,
        "pe_ratio": 32.0,
        "operating_margin": 0.31,
        "return_on_equity": 1.45,
        "debt_to_equity": 140.0,
        "free_cash_flow": 100_000_000_000,
        "dollar_volume_est": 10_000_000_000
    }
    eval_res = FundamentalQualityEvaluator.evaluate_quality(profile)
    assert eval_res["symbol"] == "AAPL"
    assert eval_res["quality_score"] >= 8.5
    assert eval_res["tier"] == "ELITE_BLUE_CHIP"

def test_earnings_overreaction_detector():
    # Construct a synthetic DataFrame simulating a post-earnings drop that stabilizes
    records = []
    base_price = 200.0
    for i in range(30):
        # 7 days ago, stock dropped from 220 to 205
        if i >= 20 and i <= 25:
            base_price *= 0.985
        elif i > 25:
            base_price *= 1.005 # bounce
        records.append({
            "timestamp": f"2026-08-{i+1:02d} 09:30:00",
            "open": base_price,
            "high": base_price * 1.01,
            "low": base_price * 0.99,
            "close": base_price * 1.005,
            "volume": 3000000.0,
            "rsi_14": 42.0,
            "atr_14": 4.0,
            "ema_200": 190.0
        })
    df = pd.DataFrame(records)
    
    detector = EarningsOverreactionDetector()
    res = detector.evaluate(df, fundamental_context={"quality_score": 8.8})
    assert res is not None
    assert res["direction"] == "LONG"
    assert "Earnings Overreaction" in res["setup_name"]
    assert res["suggested_stop_loss"] < res["suggested_entry"]
    assert res["suggested_take_profit"] > res["suggested_entry"]

def test_sector_momentum_mapping_and_trend():
    mapping = SectorMomentumAnalyzer.get_sector_mapping("NVDA")
    assert mapping["sector"] == "Technology"
    assert mapping["industry"] == "Semiconductors"
    assert mapping["etf_proxy"] == "SMH"

    # ETF bars in strong uptrend
    etf_records = []
    p = 250.0
    for i in range(30):
        p *= 1.004
        etf_records.append({
            "close": p,
            "ema_20": p * 0.98,
            "ema_50": p * 0.95,
            "rvol": 1.3
        })
    etf_df = pd.DataFrame(etf_records)
    trend = SectorMomentumAnalyzer.evaluate_sector_trend(etf_df)
    assert trend["sector_status"] == "SECTOR_SURGE"
    assert trend["sector_strength_score"] >= 8.0
