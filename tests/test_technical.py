import pytest
import pandas as pd
import numpy as np
from src.analysis.technical import calculate_technical_indicators, MultiTimeframeAnalyzer
from src.analysis.setups.ema200_bounce import EMA200SwingBounceSetup
from src.analysis.setups.pullback import HTFTrendPullbackSetup

def create_synthetic_bars(count=60, base_price=200.0, trend="bullish"):
    records = []
    price = base_price
    for i in range(count):
        if trend == "bullish":
            price *= 1.002
        elif trend == "pullback":
            price *= 0.998 if i > count - 15 else 1.002
        
        open_p = price
        close_p = price * 1.001
        high_p = close_p * 1.005
        low_p = open_p * 0.995
        vol = 2000000.0
        records.append({
            "timestamp": f"2026-08-{i+1:02d} 09:30:00",
            "open": open_p,
            "high": high_p,
            "low": low_p,
            "close": close_p,
            "volume": vol
        })
    df = pd.DataFrame(records)
    return df

def test_calculate_technical_indicators():
    df = create_synthetic_bars(count=60, base_price=200.0)
    result = calculate_technical_indicators(df, timeframe_label="1d")
    
    assert "ema_9" in result.columns
    assert "ema_20" in result.columns
    assert "ema_50" in result.columns
    assert "ema_200" in result.columns
    assert "atr_14" in result.columns
    assert "rsi_14" in result.columns
    assert "macd_hist" in result.columns
    assert "rvol" in result.columns
    assert len(result) == 60
    assert result['atr_14'].iloc[-1] > 0
    assert 0 <= result['rsi_14'].iloc[-1] <= 100

def test_multi_timeframe_confluence():
    df_1w = calculate_technical_indicators(create_synthetic_bars(count=60, base_price=180.0), "1w")
    df_1d = calculate_technical_indicators(create_synthetic_bars(count=60, base_price=200.0), "1d")
    df_4h = calculate_technical_indicators(create_synthetic_bars(count=40, base_price=200.0), "4h")
    df_1h = calculate_technical_indicators(create_synthetic_bars(count=20, base_price=200.0), "1h")

    confluence = MultiTimeframeAnalyzer.evaluate_confluence(df_1w, df_1d, df_4h, df_1h)
    assert "score_pct" in confluence
    assert "summary_text" in confluence
    assert 0 <= confluence["score_pct"] <= 100

def test_ema200_bounce_setup_trigger():
    # Construct a synthetic DataFrame specifically testing EMA 200 bounce
    df = create_synthetic_bars(count=220, base_price=200.0)
    df = calculate_technical_indicators(df, "1d")
    
    # Force the last bar to test the 200 EMA with a hammer
    ema_200 = df['ema_200'].iloc[-1]
    df.loc[df.index[-1], 'low'] = ema_200 - 0.5
    df.loc[df.index[-1], 'open'] = ema_200 + 1.0
    df.loc[df.index[-1], 'close'] = ema_200 + 2.0
    df.loc[df.index[-1], 'high'] = ema_200 + 2.2
    df.loc[df.index[-1], 'rvol'] = 1.45
    df.loc[df.index[-1], 'rsi_14'] = 45.0
    df.loc[df.index[-1], 'macd_hist'] = 0.1
    df.loc[df.index[-2], 'macd_hist'] = -0.1

    setup = EMA200SwingBounceSetup()
    result = setup.evaluate(df)

    assert result is not None
    assert result["direction"] == "LONG"
    assert result["suggested_entry"] > 0
    assert result["suggested_stop_loss"] < result["suggested_entry"]
    assert result["suggested_take_profit"] > result["suggested_entry"]
