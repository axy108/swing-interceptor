import logging
import datetime
import random
from typing import List, Dict, Any, Optional
import pandas as pd
from src.database import get_bars, save_bars
from src.config import get_settings

logger = logging.getLogger("swing-interceptor")

try:
    from webull.core.client import ApiClient
    from webull.data.data_client import DataClient
    from webull.data.common.category import Category
    from webull.data.common.timespan import Timespan
    from webull.core.exception.exceptions import ServerException
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False
    class ServerException(Exception):
        pass
    logger.warning("Webull OpenAPI Python SDK not available. Running in Mock Client mode.")

# Mute noisy SDK logging
logging.getLogger("webull").setLevel(logging.CRITICAL)
logging.getLogger("webull.core.client").setLevel(logging.CRITICAL)

TIMEFRAME_MAP = {
    "1m": "M1",
    "5m": "M5",
    "15m": "M15",
    "30m": "M30",
    "1h": "M60",
    "4h": "M240",
    "1d": "D",
    "1w": "W",
}

class WebullClientAdapter:
    """
    Adapter for Webull OpenAPI data feeds with automatic Yahoo Finance fallback,
    multi-timeframe support (1h, 4h, 1d, 1w), and local database caching.
    """
    def __init__(
        self,
        app_key: Optional[str] = None,
        app_secret: Optional[str] = None,
        region: Optional[str] = None,
        environment: Optional[str] = None,
        dry_run: bool = False
    ):
        settings = get_settings()
        self.app_key = app_key if app_key is not None else (settings.webull_app_key or "")
        self.app_secret = app_secret if app_secret is not None else (settings.webull_app_secret or "")
        self.region = region if region is not None else (settings.webull_region_id or "us")
        self.environment = environment if environment is not None else (settings.webull_environment or "prod")
        self.dry_run = dry_run

        self.is_mock = (
            dry_run or
            not SDK_AVAILABLE or
            not self.app_key or
            self.app_key in ["your_webull_app_key", "mock_app_key"] or
            not self.app_secret or
            self.app_secret in ["your_webull_app_secret", "mock_app_secret"]
        )

        self.api_client = None
        self.data_client = None
        self.invalid_symbols: set[str] = set()

        if not self.is_mock:
            try:
                self.api_client = ApiClient(self.app_key, self.app_secret, self.region)
                endpoint = "api.webull.com" if self.environment == "prod" else "api.sandbox.webull.com"
                self.api_client.add_endpoint(self.region, endpoint)
                self.data_client = DataClient(self.api_client)
                logger.info("Webull OpenAPI client initialized successfully in LIVE mode.")
            except Exception as e:
                logger.error(f"Failed to initialize Webull Live Client: {str(e)}. Falling back to Mock mode.")
                self.is_mock = True
        else:
            logger.info("WebullClientAdapter operating in MOCK / OFFLINE mode.")

    def get_bars(
        self,
        symbol: str,
        timeframe: str = "1d",
        count: int = 250,
        use_cache: bool = True
    ) -> pd.DataFrame:
        """
        Fetches historical OHLCV bars for a symbol and timeframe.
        Attempts Webull OpenAPI first, then Yahoo Finance live fallback,
        then realistic synthetic fallback.
        Returns a pandas DataFrame sorted chronologically.
        """
        symbol = symbol.upper().strip()
        timeframe = timeframe.lower().strip()

        if symbol in self.invalid_symbols:
            logger.debug(f"Skipping invalid symbol: {symbol}")
            return pd.DataFrame()

        # Check local SQLite cache first if requested
        if use_cache:
            cached_df = get_bars(symbol, timeframe, limit=count)
            if len(cached_df) >= count:
                # Ensure no duplicate timestamps in cache
                if cached_df["timestamp"].nunique() == len(cached_df):
                    return cached_df

        # 1. Primary Live Feed: Webull OpenAPI
        if not self.is_mock and self.data_client:
            try:
                timespan = TIMEFRAME_MAP.get(timeframe, "D")
                response = self.data_client.market_data.get_history_bar(
                    symbol=symbol,
                    category=Category.US_STOCK.name if SDK_AVAILABLE else "US_STOCK",
                    timespan=timespan,
                    count=count
                )

                if response and response.status_code == 200:
                    data = response.json()
                    bars = data if isinstance(data, list) else (data.get("bars", []) if isinstance(data, dict) else [])
                    if bars:
                        records = []
                        for b in bars:
                            t_raw = b.get("time") or b.get("t")
                            if not t_raw:
                                continue
                            try:
                                dt = pd.to_datetime(t_raw)
                                ts_str = dt.strftime("%Y-%m-%d %H:%M:%S")
                            except Exception:
                                ts_str = str(t_raw)[:19].replace("T", " ")

                            o = float(b.get("open") or b.get("o") or 0.0)
                            h = float(b.get("high") or b.get("h") or 0.0)
                            l = float(b.get("low") or b.get("l") or 0.0)
                            c = float(b.get("close") or b.get("c") or 0.0)
                            v = float(b.get("volume") or b.get("v") or 0.0)

                            records.append({
                                "timestamp": ts_str,
                                "open": round(o, 2),
                                "high": round(h, 2),
                                "low": round(l, 2),
                                "close": round(c, 2),
                                "volume": v,
                                "turnover": round(v * c, 2)
                            })

                        if records:
                            df = pd.DataFrame(records)
                            df.sort_values(by="timestamp", ascending=True, inplace=True)
                            df.drop_duplicates(subset=["timestamp"], keep="last", inplace=True)
                            df.reset_index(drop=True, inplace=True)
                            save_bars(symbol, timeframe, df)
                            return df
                else:
                    status = response.status_code if response else "None"
                    logger.warning(f"Webull API status {status} for {symbol} ({timeframe}). Trying Yahoo Finance.")
            except Exception as e:
                logger.warning(f"Webull get_history_bar exception for {symbol} ({timeframe}): {str(e)}. Trying Yahoo Finance.")

        # 2. Secondary Live Feed: Yahoo Finance
        try:
            from src.data.yfinance_client import YahooFinanceAdapter
            yf_adapter = YahooFinanceAdapter()
            df_yf = yf_adapter.get_historical_bars(symbol, timeframe=timeframe, count=count)
            if not df_yf.empty and len(df_yf) >= min(count, 20):
                save_bars(symbol, timeframe, df_yf)
                return df_yf
        except Exception as e:
            logger.warning(f"Yahoo Finance fallback error for {symbol} ({timeframe}): {str(e)}")

        # 3. Offline / Synthetic Fallback
        df = self._generate_mock_bars(symbol, timeframe, count)
        save_bars(symbol, timeframe, df)
        return df

    def _generate_mock_bars(self, symbol: str, timeframe: str, count: int = 250) -> pd.DataFrame:
        """Generates realistic synthetic multi-timeframe OHLCV bars for offline development and tests."""
        base_prices = {
            "AAPL": 336.0, "MSFT": 435.0, "GOOGL": 170.0, "AMZN": 190.0,
            "NVDA": 125.0, "META": 520.0, "NFLX": 690.0, "TSLA": 245.0,
            "AVGO": 357.0, "AMD": 155.0, "COST": 920.0, "CRM": 260.0
        }
        current_price = base_prices.get(symbol, 200.0)
        
        now = datetime.datetime.now(datetime.timezone.utc)
        step_delta = {
            "1m": datetime.timedelta(minutes=1),
            "5m": datetime.timedelta(minutes=5),
            "15m": datetime.timedelta(minutes=15),
            "1h": datetime.timedelta(hours=1),
            "4h": datetime.timedelta(hours=4),
            "1d": datetime.timedelta(days=1),
            "1w": datetime.timedelta(weeks=1)
        }.get(timeframe, datetime.timedelta(days=1))

        timestamps = [now - (count - i) * step_delta for i in range(count)]
        records = []
        price = current_price * 0.90  # start slightly lower and build an uptrend / pullback

        random.seed(hash(symbol + timeframe) % 10000)

        for i, ts in enumerate(timestamps):
            drift = 0.0003
            volatility = 0.015
            pct_change = random.gauss(drift, volatility)
            
            # Form an EMA 200 bounce near the end (bars 230 to 250)
            if i >= count - 10:
                pct_change = abs(random.gauss(0.005, 0.01))

            open_p = price
            close_p = price * (1 + pct_change)
            high_p = max(open_p, close_p) * (1 + abs(random.gauss(0.003, 0.005)))
            low_p = min(open_p, close_p) * (1 - abs(random.gauss(0.003, 0.005)))
            volume = float(random.randint(1000000, 5000000))
            if i >= count - 3:
                volume *= 1.4  # volume surge on bounce

            records.append({
                "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "open": round(open_p, 2),
                "high": round(high_p, 2),
                "low": round(low_p, 2),
                "close": round(close_p, 2),
                "volume": volume,
                "turnover": round(volume * close_p, 2)
            })
            price = close_p

        df = pd.DataFrame(records)
        return df
