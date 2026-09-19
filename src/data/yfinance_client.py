import logging
from typing import Dict, Any, List, Optional
import pandas as pd
import yfinance as yf
from src.config import get_settings

logger = logging.getLogger("swing-interceptor")

class YahooFinanceAdapter:
    """
    Adapter for Yahoo Finance to retrieve deep company fundamentals,
    financial ratios, earnings dates & surprises, and news headlines.
    """
    def __init__(self):
        self.settings = get_settings()

    def get_company_profile(self, symbol: str) -> Dict[str, Any]:
        """Fetches sector, industry, market cap, and core financial metrics."""
        symbol = symbol.upper().strip()
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info or {}

            profile = {
                "symbol": symbol,
                "short_name": info.get("shortName") or info.get("longName") or symbol,
                "sector": info.get("sector") or "Unknown",
                "industry": info.get("industry") or "Unknown",
                "market_cap": info.get("marketCap", 0),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "peg_ratio": info.get("pegRatio"),
                "price_to_book": info.get("priceToBook"),
                "operating_margin": info.get("operatingMargins"),
                "profit_margin": info.get("profitMargins"),
                "return_on_equity": info.get("returnOnEquity"),
                "debt_to_equity": info.get("debtToEquity"),
                "free_cash_flow": info.get("freeCashflow"),
                "fifty_two_week_high": info.get("fiftyTwoWeekHigh"),
                "fifty_two_week_low": info.get("fiftyTwoWeekLow"),
                "average_daily_volume": info.get("averageVolume"),
                "dollar_volume_est": (info.get("averageVolume", 0) or 0) * (info.get("currentPrice", 0) or 0)
            }
            return profile

        except Exception as e:
            logger.warning(f"Could not fetch Yahoo Finance profile for {symbol}: {str(e)}. Using fallback profile.")
            return self._fallback_profile(symbol)

    def get_historical_bars(self, symbol: str, timeframe: str = "1d", count: int = 250) -> pd.DataFrame:
        """
        Fetches historical OHLCV bars using yfinance with support for 1d, 1w, 1h, 4h.
        Returns a DataFrame with columns: ['timestamp', 'open', 'high', 'low', 'close', 'volume', 'turnover'].
        """
        symbol = symbol.upper().strip()
        timeframe = timeframe.lower().strip()
        try:
            ticker = yf.Ticker(symbol)
            if timeframe == "1d":
                df = ticker.history(period="2y", interval="1d")
            elif timeframe == "1w":
                df = ticker.history(period="5y", interval="1wk")
            elif timeframe == "1h":
                df = ticker.history(period="1mo", interval="1h")
            elif timeframe == "4h":
                df_1h = ticker.history(period="3mo", interval="1h")
                if not df_1h.empty:
                    df = df_1h.resample('4h').agg({
                        'Open': 'first',
                        'High': 'max',
                        'Low': 'min',
                        'Close': 'last',
                        'Volume': 'sum'
                    }).dropna()
                else:
                    df = pd.DataFrame()
            else:
                df = ticker.history(period="1y", interval="1d")

            if df is None or df.empty:
                return pd.DataFrame()

            records = []
            for idx, row in df.iterrows():
                ts_str = idx.strftime("%Y-%m-%d %H:%M:%S") if hasattr(idx, 'strftime') else str(idx)
                o = float(row.get("Open", 0.0))
                h = float(row.get("High", 0.0))
                l = float(row.get("Low", 0.0))
                c = float(row.get("Close", 0.0))
                v = float(row.get("Volume", 0.0))
                records.append({
                    "timestamp": ts_str,
                    "open": round(o, 2),
                    "high": round(h, 2),
                    "low": round(l, 2),
                    "close": round(c, 2),
                    "volume": v,
                    "turnover": round(v * c, 2)
                })

            res_df = pd.DataFrame(records)
            res_df.sort_values(by="timestamp", ascending=True, inplace=True)
            res_df.reset_index(drop=True, inplace=True)
            if count and len(res_df) > count:
                res_df = res_df.tail(count).reset_index(drop=True)
            return res_df
        except Exception as e:
            logger.warning(f"Error fetching yfinance bars for {symbol} ({timeframe}): {str(e)}")
            return pd.DataFrame()

    def get_earnings_history(self, symbol: str) -> List[Dict[str, Any]]:
        """Retrieves recent earnings surprises and dates."""
        symbol = symbol.upper().strip()
        try:
            ticker = yf.Ticker(symbol)
            earnings_dates = ticker.get_earnings_dates(limit=6)

            if earnings_dates is None or earnings_dates.empty:
                return []

            results = []
            for date_idx, row in earnings_dates.iterrows():
                results.append({
                    "date": str(date_idx.date()) if hasattr(date_idx, 'date') else str(date_idx),
                    "eps_estimate": row.get("EPS Estimate"),
                    "eps_reported": row.get("Reported EPS"),
                    "surprise_pct": row.get("Surprise(%)")
                })
            return results

        except Exception as e:
            logger.warning(f"Could not fetch earnings history for {symbol}: {str(e)}")
            return []

    def get_recent_news(self, symbol: str, max_items: int = 5) -> List[Dict[str, Any]]:
        """Fetches top recent news articles for ticker sentiment context."""
        symbol = symbol.upper().strip()
        try:
            ticker = yf.Ticker(symbol)
            raw_news = ticker.news or []
            news_items = []
            for item in raw_news[:max_items]:
                # yfinance news schema can vary across versions
                content = item.get("content") or item
                title = content.get("title") if isinstance(content, dict) else item.get("title")
                provider = (content.get("provider", {}) or {}).get("displayName") if isinstance(content, dict) else item.get("publisher")
                link = (content.get("canonicalUrl", {}) or {}).get("url") if isinstance(content, dict) else item.get("link")
                
                if title:
                    news_items.append({
                        "title": title,
                        "publisher": provider or "Financial News",
                        "link": link or ""
                    })
            return news_items
        except Exception as e:
            logger.warning(f"Could not fetch news for {symbol}: {str(e)}")
            return []

    def _fallback_profile(self, symbol: str) -> Dict[str, Any]:
        """Provides realistic default blue-chip metrics for offline and fallback testing."""
        defaults = {
            "AAPL": {"sector": "Technology", "industry": "Consumer Electronics", "pe": 33.5, "roe": 1.45, "debt_eq": 150.0},
            "MSFT": {"sector": "Technology", "industry": "Software - Infrastructure", "pe": 36.2, "roe": 0.38, "debt_eq": 42.0},
            "NVDA": {"sector": "Technology", "industry": "Semiconductors", "pe": 55.0, "roe": 1.15, "debt_eq": 18.0},
            "GOOGL": {"sector": "Communication Services", "industry": "Internet Content & Information", "pe": 24.5, "roe": 0.31, "debt_eq": 10.5},
            "AMZN": {"sector": "Consumer Cyclical", "industry": "Internet Retail", "pe": 42.0, "roe": 0.22, "debt_eq": 58.0},
            "NFLX": {"sector": "Communication Services", "industry": "Entertainment", "pe": 40.5, "roe": 0.35, "debt_eq": 65.0}
        }
        data = defaults.get(symbol, {"sector": "Technology", "industry": "Diversified", "pe": 30.0, "roe": 0.25, "debt_eq": 45.0})
        return {
            "symbol": symbol,
            "short_name": symbol,
            "sector": data["sector"],
            "industry": data["industry"],
            "market_cap": 2_000_000_000_000,
            "pe_ratio": data["pe"],
            "forward_pe": data["pe"] * 0.9,
            "peg_ratio": 1.5,
            "operating_margin": 0.28,
            "profit_margin": 0.24,
            "return_on_equity": data["roe"],
            "debt_to_equity": data["debt_eq"],
            "free_cash_flow": 50_000_000_000,
            "average_daily_volume": 35_000_000,
            "dollar_volume_est": 5_000_000_000
        }
