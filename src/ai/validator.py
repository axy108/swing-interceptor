import json
import time
import logging
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
from openai import OpenAI
from src.config import get_settings
from src.database import record_telemetry_event

logger = logging.getLogger("swing-interceptor")

class AIValidationResult(BaseModel):
    status: str = Field(..., description="'APPROVED' or 'REJECTED'")
    confidence_score: float = Field(..., description="Rating from 1.0 to 10.0")
    rationale: str = Field(..., description="Synthesis of technicals, fundamentals, sector, and risk")
    suggested_entry: float = Field(..., description="Optimal entry price")
    suggested_stop_loss: float = Field(..., description="Protective stop loss")
    suggested_take_profit: float = Field(..., description="Target profit price")
    allocated_capital: float = Field(100000.0, description="Capital allocation between $100k and $300k")
    share_count: int = Field(100, description="Number of shares to purchase")
    target_profit_usd: float = Field(5000.0, description="Expected profit in dollars ($5k-$10k target)")

class DeepSeekAIValidator:
    """
    Calls DeepSeek API (or OpenAI-compatible endpoint) to rigorously validate
    swing setups against technical, fundamental, sector, and Monte Carlo criteria.
    """
    def __init__(self):
        self.settings = get_settings()

    def validate_setup(
        self,
        symbol: str,
        setup_name: str,
        direction: str,
        trigger_price: float,
        timeframe: str,
        indicators: Dict[str, Any],
        recent_bars: list[Dict[str, Any]],
        mtf_summary: str,
        fundamental_summary: str,
        sector_summary: str,
        kronos_context: Optional[Dict[str, Any]] = None
    ) -> AIValidationResult:
        """
        Synthesizes all quantitative and qualitative signals into an authoritative decision.
        """
        settings = self.settings

        # Fallback if API key is missing or placeholder
        if not settings.deepseek_api_key or settings.deepseek_api_key.startswith("sk-deepseek..."):
            logger.warning(f"DEEPSEEK_API_KEY not configured. Running rule-based deterministic conviction for {symbol}.")
            return self._deterministic_fallback(
                symbol, setup_name, direction, trigger_price, timeframe,
                indicators, mtf_summary, fundamental_summary, sector_summary, kronos_context
            )

        kronos_text = "Kronos Forecast: Not Available"
        if kronos_context:
            kronos_text = (
                f"- Kronos Status: {kronos_context.get('kronos_status')}\n"
                f"- Win Probability (% paths profitable): {kronos_context.get('win_probability_pct')}%\n"
                f"- Expected Return: {kronos_context.get('expected_return_pct')}%\n"
                f"- Projected Max Drawdown: {kronos_context.get('expected_max_drawdown_pct')}%\n"
                f"- Statistical 95% VaR Stop Loss: ${kronos_context.get('suggested_var_stop_loss')}\n"
                f"- Statistical 80th Pct Target: ${kronos_context.get('suggested_target_take_profit')}"
            )

        recent_bars_str = ""
        for b in recent_bars[-5:]:
            t_str = str(b.get("timestamp", ""))
            ema200_val = f" | EMA200: {b.get('ema_200'):.2f}" if b.get('ema_200') else ""
            recent_bars_str += (
                f"Time: {t_str} | O: {b.get('open'):.2f} | H: {b.get('high'):.2f} | "
                f"L: {b.get('low'):.2f} | C: {b.get('close'):.2f}{ema200_val} | V: {b.get('volume')}\n"
            )

        prompt = f"""
You are an expert quantitative swing trading risk manager executing $100K to $300K positions in US blue chips.
Your objective is to capture $5,000 to $10,000 profit (~2.0% to 5.0% gain) over a 2 to 10 day holding period.

**TRADE DETAILS:**
- Symbol: {symbol}
- Proposed Setup: {setup_name}
- Direction: {direction}
- Timeframe: {timeframe}
- Current Trigger Price: ${trigger_price:.2f}

**MULTI-TIMEFRAME ALIGNMENT (Weekly / Daily / 4H / 1H):**
{mtf_summary}

**FUNDAMENTAL QUALITY & PROFILE:**
{fundamental_summary}

**SECTOR & INDUSTRY CONTEXT:**
{sector_summary}

**KRONOS STATISTICAL / NEURAL RISK FORECAST (100 Monte Carlo Paths):**
{kronos_text}

**RECENT PRICE ACTION (Last 5 Bars):**
{recent_bars_str}

**YOUR TASK:**
1. Evaluate whether this trade represents an asymmetric, high-probability swing trade (e.g. 200 EMA bounce, post-earnings dip rebound, or sector tide).
2. Assign a Confidence Score from 1.0 to 10.0 (Score >= 8.5 required for approval).
3. Specify suggested_entry, suggested_stop_loss (strict preservation of capital), and suggested_take_profit.
4. Calculate allocated_capital ($100,000 to $300,000), share_count, and target_profit_usd ($5,000 to $10,000).
5. Provide a crisp technical and risk rationale.
6. TECHNICAL INTEGRITY: You MUST describe technical moving averages factually based on the multi-timeframe indicators provided above. If the 1D chart indicates price is BELOW the 200 EMA, you must state that it is below (do NOT hallucinate that it is above). If the 1W chart shows price is way above the 200W-EMA, distinguish the long-term weekly secular uptrend from short-term daily pullback conditions.

Respond strictly in valid JSON format:
{{
  "status": "APPROVED" | "REJECTED",
  "confidence_score": 8.8,
  "rationale": "Clear explanation of technical confluence, moving average relations, and risk-reward...",
  "suggested_entry": 0.00,
  "suggested_stop_loss": 0.00,
  "suggested_take_profit": 0.00,
  "allocated_capital": 150000.0,
  "share_count": 650,
  "target_profit_usd": 6800.0
}}
"""
        start_t = time.time()
        try:
            client = OpenAI(
                api_key=settings.deepseek_api_key,
                base_url="https://api.deepseek.com"
            )

            response = client.chat.completions.create(
                model=settings.deepseek_model,
                messages=[
                    {"role": "system", "content": "You are a professional quant swing trader that outputs strict JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.15
            )

            duration_ms = int((time.time() - start_t) * 1000)
            content = response.choices[0].message.content
            parsed = json.loads(content)

            result = AIValidationResult(**parsed)

            # Record telemetry
            prompt_tokens = getattr(response.usage, 'prompt_tokens', 0) if response.usage else 0
            completion_tokens = getattr(response.usage, 'completion_tokens', 0) if response.usage else 0
            cost_usd = (prompt_tokens * 0.00000014) + (completion_tokens * 0.00000028)

            record_telemetry_event(
                event_type="deepseek_ai_validation",
                symbol=symbol,
                timeframe=timeframe,
                duration_ms=duration_ms,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost_usd,
                status=result.status,
                details=f"Score: {result.confidence_score}/10 | Target: ${result.target_profit_usd:.2f} | Setup: {setup_name}"
            )

            return result

        except Exception as e:
            logger.error(f"Error calling DeepSeek API for {symbol}: {str(e)}. Falling back to deterministic model.")
            return self._deterministic_fallback(
                symbol, setup_name, direction, trigger_price, timeframe,
                indicators, mtf_summary, fundamental_summary, sector_summary, kronos_context
            )

    def _deterministic_fallback(
        self,
        symbol: str,
        setup_name: str,
        direction: str,
        trigger_price: float,
        timeframe: str,
        indicators: Dict[str, Any],
        mtf_summary: str,
        fundamental_summary: str,
        sector_summary: str,
        kronos_context: Optional[Dict[str, Any]]
    ) -> AIValidationResult:
        """Deterministic mathematical rule-based fallback when LLM API is unavailable."""
        atr = float(indicators.get("atr_14", trigger_price * 0.02))
        stop_loss = round(trigger_price - 1.5 * atr, 2) if direction == "LONG" else round(trigger_price + 1.5 * atr, 2)
        take_profit = round(trigger_price + 3.0 * atr, 2) if direction == "LONG" else round(trigger_price - 3.0 * atr, 2)

        capital = 150000.0
        shares = int(capital // trigger_price)
        profit_target_usd = round(shares * abs(take_profit - trigger_price), 2)

        score = 8.5 if (kronos_context and kronos_context.get("kronos_status") == "APPROVED") else 7.5

        return AIValidationResult(
            status="APPROVED" if score >= 8.5 else "REJECTED",
            confidence_score=score,
            rationale=(
                f"Deterministic quantitative evaluation for {symbol} ({setup_name}). "
                f"MTF: {mtf_summary}. Fundamentals: {fundamental_summary}. "
                f"Allocating ${capital:,.2f} for ${profit_target_usd:,.2f} target profit."
            ),
            suggested_entry=trigger_price,
            suggested_stop_loss=stop_loss,
            suggested_take_profit=take_profit,
            allocated_capital=capital,
            share_count=shares,
            target_profit_usd=profit_target_usd
        )
