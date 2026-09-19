import logging
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from src.config import get_settings

logger = logging.getLogger("swing-interceptor")

class PositionSizingResult(BaseModel):
    symbol: str
    entry_price: float
    stop_loss: float
    take_profit: float
    allocated_capital: float
    share_count: int
    target_profit_usd: float
    max_loss_usd: float
    risk_reward_ratio: float
    expected_return_pct: float
    is_liquid: bool
    sizing_rationale: str

class HighCapitalSizingCalculator:
    """
    Precision risk and position sizing engine calibrated for substantial capital allocations
    ($100,000 to $300,000 per trade) seeking targeted dollar profits ($5,000 to $10,000)
    with strict capital preservation guardrails.
    """
    def __init__(self):
        self.settings = get_settings()

    def calculate_sizing(
        self,
        symbol: str,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        conviction_score: float = 8.5,
        dollar_volume_daily: float = 500_000_000.0
    ) -> PositionSizingResult:
        settings = self.settings

        # 1. Base capital allocation scaled by conviction score (8.5 -> $150k, 9.5 -> $250k, 10.0 -> $300k)
        conviction_norm = max(0.0, min(1.0, (conviction_score - 8.0) / 2.0))
        target_capital = settings.capital_per_trade_min + conviction_norm * (settings.capital_per_trade_max - settings.capital_per_trade_min)
        
        # Round capital to nearest $5,000
        target_capital = round(target_capital / 5000.0) * 5000.0
        target_capital = max(settings.capital_per_trade_min, min(settings.capital_per_trade_max, target_capital))

        # Guard against zero/negative prices from rejected LLM outputs
        safe_entry = max(0.01, float(entry_price))
        safe_tp = max(safe_entry + 0.01, float(take_profit))
        safe_sl = max(0.01, min(safe_entry - 0.01, float(stop_loss)))

        # 2. Compute shares
        shares = int(target_capital // safe_entry)
        actual_capital = round(shares * safe_entry, 2)

        # 3. Price deltas
        gain_per_share = max(0.01, safe_tp - safe_entry)
        risk_per_share = max(0.01, safe_entry - safe_sl)

        # 4. Projected Dollar Returns & Losses
        projected_profit_usd = round(shares * gain_per_share, 2)
        projected_loss_usd = round(shares * risk_per_share, 2)
        
        # If projected profit is below minimum target ($5,000), adjust shares if within risk bounds
        if projected_profit_usd < settings.target_profit_min and actual_capital * 1.25 <= settings.capital_per_trade_max:
            needed_shares = int(settings.target_profit_min // max(0.01, gain_per_share)) + 1
            new_capital = needed_shares * safe_entry
            if new_capital <= settings.capital_per_trade_max:
                shares = needed_shares
                actual_capital = round(shares * safe_entry, 2)
                projected_profit_usd = round(shares * gain_per_share, 2)
                projected_loss_usd = round(shares * risk_per_share, 2)

        rr_ratio = round(projected_profit_usd / max(1.0, projected_loss_usd), 2)
        return_pct = round((gain_per_share / safe_entry) * 100.0, 2)

        # 5. Liquidity verification (Position must be < 0.5% of daily dollar volume to avoid slippage)
        is_liquid = dollar_volume_daily >= settings.min_dollar_volume_daily and (actual_capital / max(1.0, dollar_volume_daily)) <= 0.005

        rationale = (
            f"Allocated ${actual_capital:,.2f} ({shares} shares) targeting ${projected_profit_usd:,.2f} profit "
            f"(+{return_pct:.2f}%) with ${projected_loss_usd:,.2f} max risk (R:R {rr_ratio}:1)."
        )

        return PositionSizingResult(
            symbol=symbol.upper(),
            entry_price=round(entry_price, 2),
            stop_loss=round(stop_loss, 2),
            take_profit=round(take_profit, 2),
            allocated_capital=actual_capital,
            share_count=shares,
            target_profit_usd=projected_profit_usd,
            max_loss_usd=projected_loss_usd,
            risk_reward_ratio=rr_ratio,
            expected_return_pct=return_pct,
            is_liquid=is_liquid,
            sizing_rationale=rationale
        )
