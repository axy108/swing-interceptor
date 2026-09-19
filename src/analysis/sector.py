import logging
from typing import Dict, Any, Optional
import pandas as pd

logger = logging.getLogger("swing-interceptor")

TICKER_SECTOR_MAP = {
    # Semiconductors
    "NVDA": ("Technology", "Semiconductors", "SMH"),
    "AMD": ("Technology", "Semiconductors", "SMH"),
    "AVGO": ("Technology", "Semiconductors", "SMH"),
    "QCOM": ("Technology", "Semiconductors", "SMH"),
    "TXN": ("Technology", "Semiconductors", "SMH"),
    "MU": ("Technology", "Semiconductors", "SMH"),
    "AMAT": ("Technology", "Semiconductor Equipment", "SMH"),
    
    # Software & Tech Giants
    "AAPL": ("Technology", "Consumer Electronics", "XLK"),
    "MSFT": ("Technology", "Infrastructure Software", "XLK"),
    "CRM": ("Technology", "Application Software", "XLK"),
    "ADBE": ("Technology", "Application Software", "XLK"),
    "NOW": ("Technology", "Application Software", "XLK"),
    "INTU": ("Technology", "Application Software", "XLK"),
    "PANW": ("Technology", "Cybersecurity", "XLK"),
    "PLTR": ("Technology", "Enterprise AI & Analytics", "XLK"),

    # Communication & Media
    "GOOGL": ("Communication Services", "Internet Content", "XLC"),
    "META": ("Communication Services", "Social Media / AI", "XLC"),
    "NFLX": ("Communication Services", "Entertainment Streaming", "XLC"),

    # Consumer Cyclical / Retail
    "AMZN": ("Consumer Cyclical", "E-Commerce & Cloud", "XLY"),
    "TSLA": ("Consumer Cyclical", "EVs & Clean Energy", "XLY"),
    "BKNG": ("Consumer Cyclical", "Travel Services", "XLY"),

    # Healthcare / Biotech
    "LLY": ("Healthcare", "Pharmaceuticals", "XLV"),
    "ISRG": ("Healthcare", "Medical Devices", "XLV"),

    # Financials
    "JPM": ("Financial Services", "Diversified Banking", "XLF"),
    "V": ("Financial Services", "Payment Processing", "XLF"),
    "MA": ("Financial Services", "Payment Processing", "XLF")
}

class SectorMomentumAnalyzer:
    """
    Analyzes sector and industry ETF momentum to capture broad institutional
    inflows that lift constituent equities ('rising tide lifts all boats').
    """
    @staticmethod
    def get_sector_mapping(symbol: str) -> Dict[str, str]:
        symbol = symbol.upper().strip()
        data = TICKER_SECTOR_MAP.get(symbol, ("Technology", "General Tech", "XLK"))
        return {
            "symbol": symbol,
            "sector": data[0],
            "industry": data[1],
            "etf_proxy": data[2]
        }

    @staticmethod
    def evaluate_sector_trend(etf_df: Optional[pd.DataFrame]) -> Dict[str, Any]:
        """
        Evaluates the health and momentum of the sector ETF.
        """
        if etf_df is None or len(etf_df) < 20:
            return {
                "sector_status": "NEUTRAL",
                "sector_strength_score": 5.0,
                "is_sector_surging": False,
                "summary": "Sector ETF data insufficient."
            }

        curr = etf_df.iloc[-1]
        close = float(curr['close'])
        ema_20 = float(curr.get('ema_20', close))
        ema_50 = float(curr.get('ema_50', close))
        rvol = float(curr.get('rvol', 1.0))
        
        # 5-bar return
        close_5_ago = float(etf_df['close'].iloc[-5]) if len(etf_df) >= 5 else close
        ret_5d = (close - close_5_ago) / close_5_ago

        is_uptrend = (close > ema_20) and (ema_20 >= ema_50)
        is_surging = is_uptrend and (ret_5d >= 0.025 or rvol >= 1.25)

        strength_score = 5.0
        if is_uptrend:
            strength_score += 2.5
        if is_surging:
            strength_score += 2.0
        if ret_5d < -0.02:
            strength_score -= 2.0

        strength_score = round(max(1.0, min(10.0, strength_score)), 1)
        status = "SECTOR_SURGE" if is_surging else ("UPTREND" if is_uptrend else "LAGGING")

        return {
            "sector_status": status,
            "sector_strength_score": strength_score,
            "is_sector_surging": is_surging,
            "return_5d_pct": ret_5d,
            "summary": f"Sector ETF: {status} (Strength: {strength_score}/10, 5D: {ret_5d*100:+.1f}%)"
        }
