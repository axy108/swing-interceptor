import logging
import datetime
from typing import Dict, Any, List, Optional
import pandas as pd
from .setups.base import BaseSwingSetup

logger = logging.getLogger("swing-interceptor")

class EarningsOverreactionDetector(BaseSwingSetup):
    """
    Detects post-earnings overreaction sell-offs in high-quality blue-chip stocks.
    When strong balance sheet leaders gap down or sell off on earnings noise,
    institutional dip-buying creates high-probability mean-reversion swing opportunities.
    """
    @property
    def name(self) -> str:
        return "Earnings Overreaction Rebound"

    def evaluate(
        self,
        df: pd.DataFrame,
        mtf_context: Optional[Dict[str, Any]] = None,
        fundamental_context: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        if df is None or len(df) < 25:
            return None

        # 1. Fundamental Quality Filter (Must be quality blue chip)
        quality_score = 7.0
        if fundamental_context and "quality_score" in fundamental_context:
            quality_score = float(fundamental_context["quality_score"])

        if quality_score < 6.5:
            # Skip lower-quality speculative stocks on earnings drops
            return None

        curr = df.iloc[-1]
        prev = df.iloc[-2]
        close = float(curr['close'])
        open_p = float(curr['open'])
        high_p = float(curr['high'])
        low_p = float(curr['low'])
        atr = float(curr.get('atr_14', close * 0.025))

        # Look back 3 to 10 bars for a sharp drop (>3.5% from 5-day peak)
        rolling_max_10 = float(df['high'].iloc[-10:].max())
        drop_from_peak_pct = (rolling_max_10 - low_p) / rolling_max_10

        # Check if drop exceeds threshold
        if drop_from_peak_pct < 0.035:
            return None

        # 2. Seller Exhaustion / Stabilization Confirmation
        # Current bar must show buying interest (green candle or long lower wick)
        bar_range = max(0.01, high_p - low_p)
        lower_wick = min(open_p, close) - low_p
        is_hammer = (lower_wick / bar_range) >= 0.30
        is_green = close >= open_p
        stabilizing = is_hammer or is_green or (close > float(prev['close']))

        if not stabilizing:
            return None

        # 3. RSI in rebound territory (oversold to early recovery: 28 to 55)
        rsi = float(curr.get('rsi_14', 45))
        if not (28 <= rsi <= 55):
            return None

        # 4. Moving Average / Support Anchor
        ema_200 = float(curr.get('ema_200', 0))
        support = float(curr.get('support_level', close * 0.97))
        near_200_ema = ema_200 > 0 and (low_p <= ema_200 + 1.5 * atr and close >= ema_200 * 0.985)

        # Risk & Target Calculations
        post_earnings_low = float(df['low'].iloc[-10:].min())
        stop_loss = round(min(post_earnings_low, low_p) - 0.4 * atr, 2)
        risk = max(close - stop_loss, close * 0.015)
        
        # Target: 50% retracement of the drop or at least 2.5x risk
        expected_rebound_target = round(close + (rolling_max_10 - close) * 0.60, 2)
        take_profit = max(expected_rebound_target, round(close + 2.5 * risk, 2))

        return {
            "setup_name": self.name,
            "direction": "LONG",
            "timeframe": curr.get('timeframe_label') or "1d",
            "trigger_price": round(close, 2),
            "suggested_entry": round(close, 2),
            "suggested_stop_loss": stop_loss,
            "suggested_take_profit": take_profit,
            "indicators_summary": (
                f"Peak Drop: -{drop_from_peak_pct*100:.1f}%, RSI: {rsi:.1f}, "
                f"Quality Score: {quality_score}/10, Low Tested: ${post_earnings_low:.2f}"
                + (", Near 200 EMA" if near_200_ema else "")
            ),
            "details": {
                "drop_from_peak_pct": drop_from_peak_pct,
                "post_earnings_low": post_earnings_low,
                "quality_score": quality_score,
                "rsi": rsi,
                "near_200_ema": near_200_ema,
                "atr_14": atr
            }
        }
