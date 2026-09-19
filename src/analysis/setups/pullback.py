from typing import Dict, Any, Optional
import pandas as pd
from .base import BaseSwingSetup

class HTFTrendPullbackSetup(BaseSwingSetup):
    """
    High-Conviction HTF Trend Pullback:
    Detects healthy pullbacks to key moving averages (EMA 20 or EMA 50)
    in an established higher-timeframe trend where Price > EMA 200.
    """
    @property
    def name(self) -> str:
        return "HTF Trend Pullback"

    def evaluate(
        self,
        df: pd.DataFrame,
        mtf_context: Optional[Dict[str, Any]] = None,
        fundamental_context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        if df is None or len(df) < 50:
            return None

        curr = df.iloc[-1]
        prev = df.iloc[-2]

        close = float(curr['close'])
        ema_20 = float(curr.get('ema_20', 0))
        ema_50 = float(curr.get('ema_50', 0))
        ema_200 = float(curr.get('ema_200', 0))
        atr = float(curr.get('atr_14', close * 0.02))
        tf_label = curr.get('timeframe_label') or df.attrs.get('timeframe_label', '1d')

        # Trend alignment: Above 200 EMA and EMA 20 > EMA 50
        in_uptrend = (close > ema_200) and (ema_20 > ema_50)

        # Pullback test: Low touched near EMA 20 or EMA 50 (within 0.8x ATR)
        touched_ma = (curr['low'] <= ema_20 + 0.8 * atr) or (curr['low'] <= ema_50 + 0.8 * atr)
        recovered = curr['close'] > min(ema_20, ema_50)

        # Pullback oscillator
        rsi = float(curr.get('rsi_14', 50))
        rsi_pullback = 38 <= rsi <= 58
        rvol = float(curr.get('rvol', 1.0))
        volume_ok = rvol >= 1.05

        macd_hist = float(curr.get('macd_hist', 0))
        prev_macd_hist = float(prev.get('macd_hist', 0))
        macd_turning = macd_hist >= prev_macd_hist

        if in_uptrend and touched_ma and recovered and rsi_pullback and volume_ok and macd_turning:
            stop_loss = round(min(float(curr['low']), ema_50) - 0.5 * atr, 2)
            risk = max(close - stop_loss, close * 0.015)
            take_profit = round(close + max(2.5 * risk, close * 0.035), 2)

            return {
                "setup_name": f"{self.name} ({tf_label.upper()})",
                "direction": "LONG",
                "timeframe": tf_label,
                "trigger_price": round(close, 2),
                "suggested_entry": round(close, 2),
                "suggested_stop_loss": stop_loss,
                "suggested_take_profit": take_profit,
                "indicators_summary": (
                    f"Price: ${close:.2f}, EMA 20: ${ema_20:.2f}, EMA 50: ${ema_50:.2f}, "
                    f"RVOL: {rvol:.2f}x, RSI: {rsi:.1f}"
                ),
                "details": {
                    "price": close,
                    "ema_20": ema_20,
                    "ema_50": ema_50,
                    "ema_200": ema_200,
                    "atr_14": atr,
                    "rsi_14": rsi,
                    "rvol": rvol
                }
            }

        return None
