import os
import datetime
from zoneinfo import ZoneInfo
from functools import lru_cache
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

load_dotenv()

DEFAULT_BLUE_CHIP_UNIVERSE: List[str] = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "NFLX",
    "AVGO", "AMD", "QCOM", "COST", "CRM", "ADBE", "LIN", "TXN",
    "INTU", "AMAT", "BKNG", "ISRG", "NOW", "PANW", "PLTR", "MU"
]

class Settings(BaseSettings):
    # Webull OpenAPI
    webull_app_key: Optional[str] = Field("mock_app_key", alias="WEBULL_APP_KEY")
    webull_app_secret: Optional[str] = Field("mock_app_secret", alias="WEBULL_APP_SECRET")
    webull_region_id: str = Field("us", alias="WEBULL_REGION_ID")
    webull_environment: str = Field("prod", alias="WEBULL_ENVIRONMENT")

    # DeepSeek AI API
    deepseek_api_key: Optional[str] = Field(None, alias="DEEPSEEK_API_KEY")
    deepseek_model: str = Field("deepseek-chat", alias="DEEPSEEK_MODEL")

    # Discord Webhook Alerts
    discord_webhook_url: Optional[str] = Field(None, alias="DISCORD_WEBHOOK_URL")
    discord_webhook_url_swing: Optional[str] = Field(None, alias="DISCORD_WEBHOOK_URL_SWING")

    # Telegram (Optional)
    telegram_bot_token: Optional[str] = Field(None, alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: Optional[str] = Field(None, alias="TELEGRAM_CHAT_ID")
    telegram_chat_id_swing: Optional[str] = Field(None, alias="TELEGRAM_CHAT_ID_SWING")

    # Scanner & Watchlists
    scanner_watchlist_names: Optional[str] = Field("Tracking,Portafolio", alias="SCANNER_WATCHLIST_NAMES")
    default_watchlist_tickers: Optional[str] = Field(
        ",".join(DEFAULT_BLUE_CHIP_UNIVERSE),
        alias="DEFAULT_WATCHLIST_TICKERS"
    )
    monitor_interval_hours: int = Field(1, alias="MONITOR_INTERVAL_HOURS")
    min_conviction_score: float = Field(8.5, alias="MIN_CONVICTION_SCORE")

    # High-Capital Risk Management ($100K - $300K, target $5K - $10K)
    capital_per_trade_min: float = Field(100000.0, alias="CAPITAL_PER_TRADE_MIN")
    capital_per_trade_max: float = Field(300000.0, alias="CAPITAL_PER_TRADE_MAX")
    target_profit_min: float = Field(5000.0, alias="TARGET_PROFIT_MIN")
    target_profit_max: float = Field(10000.0, alias="TARGET_PROFIT_MAX")
    max_risk_per_trade_pct: float = Field(0.02, alias="MAX_RISK_PER_TRADE_PCT")  # 2% max portfolio risk
    min_dollar_volume_daily: float = Field(100000000.0, alias="MIN_DOLLAR_VOLUME_DAILY")  # $100M daily volume

    # System & Database
    dev_mode: bool = Field(False, alias="DEV_MODE")
    database_path: str = Field("data/swing_interceptor.db", alias="DATABASE_PATH")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True
    )

    @property
    def watchlists_list(self) -> List[str]:
        if not self.scanner_watchlist_names:
            return []
        return [w.strip() for w in self.scanner_watchlist_names.split(",") if w.strip()]

    @property
    def default_tickers_list(self) -> List[str]:
        if not self.default_watchlist_tickers:
            return DEFAULT_BLUE_CHIP_UNIVERSE
        return [t.strip().upper() for t in self.default_watchlist_tickers.split(",") if t.strip()]

    @property
    def active_discord_webhook(self) -> Optional[str]:
        return self.discord_webhook_url_swing or self.discord_webhook_url

@lru_cache()
def get_settings() -> Settings:
    return Settings()

def is_market_open(dt: Optional[datetime.datetime] = None) -> bool:
    """
    Checks if regular US stock market hours are open (Mon-Fri 9:30 AM - 4:00 PM EST).
    """
    tz_ny = ZoneInfo("America/New_York")
    if dt is None:
        dt = datetime.datetime.now(tz_ny)
    elif dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc).astimezone(tz_ny)
    else:
        dt = dt.astimezone(tz_ny)

    # Weekends (5=Saturday, 6=Sunday)
    if dt.weekday() >= 5:
        return False

    open_time = dt.replace(hour=9, minute=30, second=0, microsecond=0)
    close_time = dt.replace(hour=16, minute=0, second=0, microsecond=0)

    return open_time <= dt <= close_time
