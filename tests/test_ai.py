import pytest
import pandas as pd
from src.ai.kronos import KronosPredictorEngine
from src.ai.validator import DeepSeekAIValidator, AIValidationResult

def test_kronos_predictor_statistical_monte_carlo():
    engine = KronosPredictorEngine()
    
    # Synthetic bars
    records = []
    price = 200.0
    for i in range(40):
        price *= 1.002
        records.append({"close": price})
    df = pd.DataFrame(records)

    forecast = engine.forecast_trajectory(df, setup_direction="LONG", forecast_horizon=10, num_simulations=50)
    
    assert "kronos_status" in forecast
    assert forecast["kronos_status"] in ["APPROVED", "REJECTED"]
    assert 0 <= forecast["win_probability_pct"] <= 100
    assert forecast["suggested_var_stop_loss"] > 0
    assert forecast["suggested_target_take_profit"] > 0
    assert "trajectory" in forecast
    assert len(forecast["trajectory"]) == 10
    first_step = forecast["trajectory"][0]
    assert "time" in first_step
    assert "predicted_price" in first_step
    assert "upper_bound" in first_step
    assert "lower_bound" in first_step

def test_ai_validator_deterministic_fallback():
    validator = DeepSeekAIValidator()
    
    res = validator._deterministic_fallback(
        symbol="AAPL",
        setup_name="EMA 200 Swing Bounce",
        direction="LONG",
        trigger_price=225.0,
        timeframe="1d",
        indicators={"atr_14": 4.5},
        mtf_summary="1W: Bullish | 1D: Bouncing on 200 EMA",
        fundamental_summary="Tier: ELITE_BLUE_CHIP (9.0/10)",
        sector_summary="Sector ETF: UPTREND",
        kronos_context={"kronos_status": "APPROVED", "win_probability_pct": 68.0}
    )

    assert isinstance(res, AIValidationResult)
    assert res.status == "APPROVED"
    assert res.confidence_score >= 8.5
    assert res.suggested_entry == 225.0
    assert res.suggested_stop_loss < 225.0
    assert res.suggested_take_profit > 225.0
    assert res.allocated_capital >= 100000.0
    assert res.target_profit_usd >= 5000.0
