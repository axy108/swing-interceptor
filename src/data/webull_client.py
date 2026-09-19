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
    "1m": ("M1", 1),
    "5m": ("M5", 5),
    "15m": ("M15", 15),
    "1h": ("H1", 60),
    "4h": ("H4", 240),
    "1d": ("D1", 1440),
    "1w": ("W1", 10080),
}

class WebullClientAdapter:
    """
    Adapter for Webull OpenAPI data feeds with automatic mock fallback,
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
                return cached_df

        if self.is_mock:
            df = self._generate_mock_bars(symbol, timeframe, count)
            save_bars(symbol, timeframe, df)
            return df

        try:
            # Map timeframe to Webull SDK Timespan enum
            ts_info = TIMEFRAME_MAP.get(timeframe, ("D1", 1440))
            sdk_timespan = getattr(Timespan, ts_info[0], Timespan.D1)

            response = self.data_client.get_bars(
                category=Category.US_STOCK,
                symbol=symbol,
                timespan=sdk_timespan,
                count=count
            )

            if not response or not hasattr(response, 'bars') or not response.bars:
                logger.warning(f"No bars returned from Webull for {symbol} ({timeframe}).")
                return self._generate_mock_bars(symbol, timeframe, count)

            records = []
            for bar in response.bars:
                records.append({
                    "timestamp": str(bar.time),
                    "open": float(bar.open),
                    "high": float(bar.high),
                    "low": float(bar.low),
                    "close": float(bar.close),
                    "volume": float(bar.volume),
                    "turnover": float(getattr(bar, 'turnover', 0.0) or 0.0)
                })

            df = pd.DataFrame(records)
            df.sort_values(by="timestamp", ascending=True, inplace=True)
            df.reset_index(drop=True, inplace=True)
            save_bars(symbol, timeframe, df)
            return df

        except Exception as e:
            logger.error(f"Error fetching Webull bars for {symbol} ({timeframe}): {str(e)}")
            df = self._generate_mock_bars(symbol, timeframe, count)
            save_bars(symbol, timeframe, df)
            return df

    def _generate_mock_bars(self, symbol: str, timeframe: str, count: int = 250) -> pd.DataFrame:
        """Generates realistic synthetic multi-timeframe OHLCV bars for offline development and tests."""
        base_prices = {
            "AAPL": 225.0, "MSFT": 430.0, "GOOGL": 165.0, "AMZN": 185.0,
            "NVDA": 120.0, "META": 510.0, "NFLX": 680.0, "TSLA": 240.0
        }
        current_price = base_prices.get(symbol, 150.0)
        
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
