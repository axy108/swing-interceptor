from typing import Dict, Any, Optional
import pandas as pd
from .base import BaseSwingSetup

class EMA200SwingBounceSetup(BaseSwingSetup):
    """
    High-Conviction EMA 200 Swing Bounce:
    Detects higher timeframe (Daily, Weekly, or 4H) accumulation tests and bounces off the 200 EMA.
    Core institutional edge for blue chips in multi-year macro trends.
    """
    @property
    def name(self) -> str:
        return "EMA 200 Swing Bounce"

    def evaluate(
        self,
        df: pd.DataFrame,
        mtf_context: Optional[Dict[str, Any]] = None,
        fundamental_context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        if df is None or len(df) < 30:
            return None

        curr = df.iloc[-1]
        prev = df.iloc[-2]

        close = float(curr['close'])
        open_p = float(curr['open'])
        high_p = float(curr['high'])
        low_p = float(curr['low'])
        ema_200 = float(curr.get('ema_200', 0))

        if ema_200 <= 0:
            return None

        atr = float(curr.get('atr_14', close * 0.02))
        distance_pct = abs(close - ema_200) / ema_200
        tf_label = curr.get('timeframe_label') or df.attrs.get('timeframe_label', '1d')

        bar_range = max(0.01, high_p - low_p)
        lower_wick = min(open_p, close) - low_p
        upper_wick = high_p - max(open_p, close)

        # Candlestick Reversal Signals
        is_hammer = (lower_wick / bar_range) >= 0.30 and close >= open_p
        is_bullish_engulfing = close > float(prev['high']) and close > open_p
        is_strong_green = close > open_p and (close - low_p) / bar_range >= 0.55
        candlestick_bullish = is_hammer or is_bullish_engulfing or is_strong_green

        # 200 EMA Test Zone (tested within 1.2x ATR)
        low_near_ema = (low_p <= ema_200 + 1.2 * atr) or (float(prev['low']) <= float(prev['ema_200']) + 1.2 * atr)
        held_above_ema = close >= ema_200 * 0.992  # within 0.8% or above

        # Momentum & Volume Criteria
        rsi = float(curr.get('rsi_14', 50))
        rsi_healthy = 32 <= rsi <= 68
        macd_hist = float(curr.get('macd_hist', 0))
        prev_macd_hist = float(prev.get('macd_hist', 0))
        macd_improving = macd_hist >= prev_macd_hist
        rvol = float(curr.get('rvol', 1.0))
        volume_confirmed = rvol >= 1.10

        if low_near_ema and held_above_ema and candlestick_bullish and rsi_healthy and macd_improving and volume_confirmed:
            candle_type = "Hammer" if is_hammer else ("Engulfing" if is_bullish_engulfing else "Green Bounce")
            setup_display = f"{self.name} ({tf_label.upper()} - {candle_type})"
            
            # Dynamic stop loss: below recent low or 200 EMA - 1.0x ATR
            stop_loss = round(min(low_p, ema_200) - 0.5 * atr, 2)
            # Dynamic target profit: targeting 2.5:1 to 3:1 R:R or 2.5% to 5.0% swing gain
            risk = max(close - stop_loss, close * 0.015)
            take_profit = round(close + max(2.5 * risk, close * 0.035), 2)

            return {
                "setup_name": setup_display,
                "direction": "LONG",
                "timeframe": tf_label,
                "trigger_price": round(close, 2),
                "suggested_entry": round(close, 2),
                "suggested_stop_loss": stop_loss,
                "suggested_take_profit": take_profit,
                "indicators_summary": (
                    f"Price: ${close:.2f}, EMA 200: ${ema_200:.2f} (Dist: {distance_pct*100:.2f}%), "
                    f"RVOL: {rvol:.2f}x, RSI: {rsi:.1f}, Pattern: {candle_type}"
                ),
                "details": {
                    "price": close,
                    "ema_200": ema_200,
                    "atr_14": atr,
                    "rsi_14": rsi,
                    "rvol": rvol,
                    "pattern": candle_type,
                    "distance_pct": distance_pct
                }
            }

        return None
