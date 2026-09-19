import logging
import requests
from typing import Dict, Any, Optional
from src.config import get_settings

logger = logging.getLogger("swing-interceptor")

class DiscordAlertDispatcher:
    """
    Dispatches institutional-grade, color-coded rich embeds to Discord
    featuring exact $100k-$300k capital allocation, $5k-$10k profit targets,
    multi-timeframe alignment, and DeepSeek AI reasoning.
    """
    def __init__(self, webhook_url: Optional[str] = None):
        self.settings = get_settings()
        self.webhook_url = webhook_url or self.settings.active_discord_webhook

    def send_swing_alert(
        self,
        symbol: str,
        setup_name: str,
        direction: str,
        conviction_score: float,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        allocated_capital: float,
        share_count: int,
        target_profit_usd: float,
        max_loss_usd: float,
        rr_ratio: float,
        rationale: str,
        mtf_summary: str = "",
        quality_summary: str = "",
        sector_summary: str = ""
    ) -> bool:
        if not self.webhook_url or self.webhook_url.startswith("https://discord.com/api/webhooks/..."):
            logger.warning(f"DISCORD_WEBHOOK_URL not configured. Alert for {symbol} skipped.")
            return False

        badge = "⭐ HIGH CONVICTION SWING" if conviction_score >= 8.5 else "⚡ SWING SIGNAL"
        color = 3069299 if direction == "LONG" else 15158332  # Emerald Green vs Red

        embed = {
            "title": f"🚨 {badge}: {symbol} ({direction})",
            "description": f"**Setup:** {setup_name}\n**Conviction Rating:** `{conviction_score:.1f}/10`",
            "color": color,
            "fields": [
                {
                    "name": "💰 Capital Allocation & Dollar Targets",
                    "value": (
                        f"• **Allocated Capital:** `${allocated_capital:,.2f}`\n"
                        f"• **Position Size:** `{share_count:,} shares`\n"
                        f"• **Target Profit:** `+${target_profit_usd:,.2f}` (`+{(target_profit_usd/allocated_capital)*100:.1f}%`)\n"
                        f"• **Max Defined Risk:** `-${max_loss_usd:,.2f}` (R:R `{rr_ratio}:1`)"
                    ),
                    "inline": False
                },
                {
                    "name": "🎯 Execution Price Brackets",
                    "value": (
                        f"• **Suggested Entry:** `${entry_price:.2f}`\n"
                        f"• **Stop Loss:** `${stop_loss:.2f}`\n"
                        f"• **Take Profit Target:** `${take_profit:.2f}`"
                    ),
                    "inline": False
                }
            ],
            "footer": {
                "text": "SwingInterceptor • High-Conviction Blue-Chip Scanner"
            }
        }

        if mtf_summary:
            embed["fields"].append({
                "name": "📊 Multi-Timeframe Alignment",
                "value": mtf_summary[:1024],
                "inline": False
            })

        if quality_summary or sector_summary:
            embed["fields"].append({
                "name": "🏢 Quality & Sector Context",
                "value": f"• **Fundamentals:** {quality_summary}\n• **Sector:** {sector_summary}"[:1024],
                "inline": False
            })

        if rationale:
            embed["fields"].append({
                "name": "🧠 DeepSeek AI Rationale",
                "value": rationale[:1024],
                "inline": False
            })

        payload = {"embeds": [embed]}

        try:
            response = requests.post(self.webhook_url, json=payload, timeout=10)
            if response.status_code in [200, 204]:
                logger.info(f"Discord swing alert dispatched successfully for {symbol}.")
                return True
            else:
                logger.error(f"Failed to dispatch Discord alert: {response.status_code} - {response.text}")
                return False
        except Exception as e:
            logger.error(f"Error sending Discord alert: {str(e)}")
            return False
