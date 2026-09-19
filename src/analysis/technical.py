import logging
from typing import Dict, Any, Optional, Tuple
import numpy as np
import pandas as pd

logger = logging.getLogger("swing-interceptor")

def calculate_technical_indicators(df: pd.DataFrame, timeframe_label: str = "") -> pd.DataFrame:
    """
    Computes complete quantitative technical indicators for swing trading:
    - EMA 9, 20, 50, 200
    - ATR 14 (Average True Range)
    - RSI 14 (Relative Strength Index)
    - MACD (12, 26, 9) line, signal, histogram
    - RVOL (Relative Volume vs. 20-period SMA)
    - Fractal Support & Resistance levels
    """
    if df.empty or len(df) < 5:
        return df

    df = df.copy()
    if 'timestamp' in df.columns:
        df.sort_values(by='timestamp', ascending=True, inplace=True)
    df.reset_index(drop=True, inplace=True)

    # Ensure numeric columns
    for col in ['open', 'high', 'low', 'close', 'volume']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    close = df['close']
    high = df['high']
    low = df['low']
    volume = df['volume']

    # 1. Exponential Moving Averages (EMA 9, 20, 50, 200)
    df['ema_9'] = close.ewm(span=9, adjust=False).mean()
    df['ema_20'] = close.ewm(span=20, adjust=False).mean()
    df['ema_50'] = close.ewm(span=50, adjust=False).mean()
    df['ema_200'] = close.ewm(span=200, adjust=False).mean()

    # 2. Average True Range (ATR 14)
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df['atr_14'] = tr.rolling(window=14, min_periods=1).mean()

    # 3. Relative Strength Index (RSI 14)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df['rsi_14'] = 100 - (100 / (1 + rs))
    df['rsi_14'] = df['rsi_14'].fillna(50.0)

    # 4. MACD (12, 26, 9)
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    df['macd_line'] = ema_12 - ema_26
    df['macd_signal'] = df['macd_line'].ewm(span=9, adjust=False).mean()
    df['macd_hist'] = df['macd_line'] - df['macd_signal']

    # 5. Relative Volume (RVOL vs. 20-period SMA)
    vol_sma_20 = volume.rolling(window=20, min_periods=1).mean()
    df['rvol'] = volume / vol_sma_20.replace(0, np.nan)
    df['rvol'] = df['rvol'].fillna(1.0)

    # 6. Dynamic Support & Resistance levels (Rolling 20-bar min/max)
    df['support_level'] = low.rolling(window=20, min_periods=5).min()
    df['resistance_level'] = high.rolling(window=20, min_periods=5).max()

    # Timeframe annotation
    df['timeframe_label'] = timeframe_label
    df.attrs['timeframe_label'] = timeframe_label

    return df

class MultiTimeframeAnalyzer:
    """
    Evaluates multi-timeframe confluence across 1W, 1D, 4H, and 1H data.
    """
    @staticmethod
    def evaluate_confluence(
        bars_1w: Optional[pd.DataFrame] = None,
        bars_1d: Optional[pd.DataFrame] = None,
        bars_4h: Optional[pd.DataFrame] = None,
        bars_1h: Optional[pd.DataFrame] = None
    ) -> Dict[str, Any]:
        """
        Synthesizes technical conditions across timeframes and assigns an alignment score (0-100%).
        """
        alignment = {
            "score_pct": 50,
            "weekly_trend": "NEUTRAL",
            "daily_context": "NEUTRAL",
            "four_hour_momentum": "NEUTRAL",
            "hourly_trigger": "NEUTRAL",
            "at_200_ema_daily": False,
            "at_200_ema_weekly": False,
            "summary_text": ""
        }
        score = 0
        checks = 0

        # 1. Weekly Chart (Macro Trend)
        if bars_1w is not None and len(bars_1w) >= 20:
            checks += 2
            curr_w = bars_1w.iloc[-1]
            close_w = float(curr_w['close'])
            ema_50_w = float(curr_w.get('ema_50', 0))
            ema_200_w = float(curr_w.get('ema_200', 0))

            if ema_200_w > 0:
                diff_200w = close_w - ema_200_w
                pct_200w = (abs(diff_200w) / ema_200_w) * 100
                rel_200w = f"{pct_200w:.1f}% {'ABOVE' if diff_200w >= 0 else 'BELOW'} 200W-EMA (${ema_200_w:.2f})"
            else:
                rel_200w = ""

            if ema_200_w > 0 and abs(close_w - ema_200_w) / ema_200_w <= 0.03:
                alignment["at_200_ema_weekly"] = True
                score += 2
                alignment["weekly_trend"] = f"TESTING_200_WEMA (${ema_200_w:.2f})"
            elif ema_50_w > 0 and close_w >= ema_50_w:
                score += 2
                if rel_200w:
                    alignment["weekly_trend"] = f"BULLISH_UPTREND ({rel_200w}, Above 50W-EMA ${ema_50_w:.2f})"
                else:
                    alignment["weekly_trend"] = f"BULLISH_UPTREND (Above 50W-EMA ${ema_50_w:.2f})"
            elif ema_200_w > 0 and close_w >= ema_200_w:
                alignment["weekly_trend"] = f"PULLBACK ({rel_200w}, Below 50W-EMA ${ema_50_w:.2f})"
                score += 1
            else:
                alignment["weekly_trend"] = f"PULLBACK / CONSOLIDATION ({rel_200w})" if rel_200w else "PULLBACK / CONSOLIDATION"
                score += 1

        # 2. Daily Chart (Primary Swing Structure & 200 EMA Test)
        if bars_1d is not None and len(bars_1d) >= 50:
            checks += 3
            curr_d = bars_1d.iloc[-1]
            close_d = float(curr_d['close'])
            ema_200_d = float(curr_d.get('ema_200', 0))
            atr_d = float(curr_d.get('atr_14', close_d * 0.02))
            rsi_d = float(curr_d.get('rsi_14', 50))

            if ema_200_d > 0:
                diff_d = close_d - ema_200_d
                pct_dist = (abs(diff_d) / ema_200_d) * 100
                position_str = f"{pct_dist:.1f}% {'ABOVE' if diff_d >= 0 else 'BELOW'} 200 EMA (Price: ${close_d:.2f} vs EMA200: ${ema_200_d:.2f})"

                if curr_d['low'] <= ema_200_d + 1.2 * atr_d and close_d >= ema_200_d * 0.99:
                    alignment["at_200_ema_daily"] = True
                    alignment["daily_context"] = f"200_EMA_BOUNCE_ZONE ({position_str})"
                    score += 3
                elif close_d > ema_200_d and 40 <= rsi_d <= 58:
                    alignment["daily_context"] = f"HEALTHY_HTF_PULLBACK ({position_str})"
                    score += 2
                else:
                    alignment["daily_context"] = position_str
                    score += 1

        # 3. 4-Hour Chart (Structural Turning Point)
        if bars_4h is not None and len(bars_4h) >= 20:
            checks += 2
            curr_4h = bars_4h.iloc[-1]
            prev_4h = bars_4h.iloc[-2]
            macd_hist_4h = float(curr_4h.get('macd_hist', 0))
            prev_macd_4h = float(prev_4h.get('macd_hist', 0))
            rsi_4h = float(curr_4h.get('rsi_14', 50))

            if macd_hist_4h >= prev_macd_4h and rsi_4h >= 40:
                alignment["four_hour_momentum"] = "TURNING_BULLISH"
                score += 2
            else:
                alignment["four_hour_momentum"] = "CONSOLIDATING"
                score += 1

        # 4. 1-Hour Chart (Precision Entry Timing)
        if bars_1h is not None and len(bars_1h) >= 10:
            checks += 2
            curr_1h = bars_1h.iloc[-1]
            rvol_1h = float(curr_1h.get('rvol', 1.0))
            is_green = curr_1h['close'] >= curr_1h['open']

            if is_green and rvol_1h >= 1.15:
                alignment["hourly_trigger"] = f"SURGE_TRIGGER (RVOL: {rvol_1h:.2f}x)"
                score += 2
            elif is_green:
                alignment["hourly_trigger"] = "MILD_GREEN"
                score += 1
            else:
                alignment["hourly_trigger"] = "WAITING_FOR_TRIGGER"

        final_pct = int(round((score / max(1, checks)) * 100)) if checks > 0 else 50
        alignment["score_pct"] = final_pct
        alignment["summary_text"] = (
            f"1W: {alignment['weekly_trend']} | 1D: {alignment['daily_context']} | "
            f"4H: {alignment['four_hour_momentum']} | 1H: {alignment['hourly_trigger']} (Confluence: {final_pct}%)"
        )
        return alignment
