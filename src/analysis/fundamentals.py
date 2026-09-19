import logging
from typing import Dict, Any, Optional

logger = logging.getLogger("swing-interceptor")

class FundamentalQualityEvaluator:
    """
    Evaluates institutional blue-chip quality based on balance sheet strength,
    profitability margins, free cash flow generation, and valuation multiples.
    """
    @staticmethod
    def evaluate_quality(profile: Dict[str, Any]) -> Dict[str, Any]:
        """
        Computes a 1.0 - 10.0 Quality Score and classifies the equity.
        """
        if not profile:
            return {
                "quality_score": 6.0,
                "tier": "MODERATE",
                "summary": "No fundamental profile data available."
            }

        score = 5.0
        reasons = []

        # 1. Free Cash Flow (FCF) - Lifeblood of Blue Chips
        fcf = profile.get("free_cash_flow")
        if fcf is not None:
            if fcf > 5_000_000_000:  # > $5B FCF
                score += 1.5
                reasons.append("Massive Free Cash Flow (>$5B)")
            elif fcf > 0:
                score += 0.8
                reasons.append("Positive Free Cash Flow")
            else:
                score -= 1.5
                reasons.append("Negative Free Cash Flow")

        # 2. Operating Margin
        op_margin = profile.get("operating_margin")
        if op_margin is not None:
            if op_margin >= 0.25:  # 25%+ operating margin
                score += 1.2
                reasons.append(f"Exceptional Operating Margin ({op_margin*100:.1f}%)")
            elif op_margin >= 0.15:
                score += 0.6
                reasons.append(f"Healthy Operating Margin ({op_margin*100:.1f}%)")
            elif op_margin < 0.05:
                score -= 1.0
                reasons.append(f"Thin Operating Margin ({op_margin*100:.1f}%)")

        # 3. Return on Equity (ROE)
        roe = profile.get("return_on_equity")
        if roe is not None:
            if roe >= 0.25:
                score += 1.0
                reasons.append(f"High ROE ({roe*100:.1f}%)")
            elif roe >= 0.12:
                score += 0.5
                reasons.append(f"Solid ROE ({roe*100:.1f}%)")

        # 4. Debt-to-Equity Ratio
        debt_eq = profile.get("debt_to_equity")
        if debt_eq is not None:
            if debt_eq < 50.0:
                score += 0.8
                reasons.append(f"Prudent Debt-to-Equity ({debt_eq:.1f}%)")
            elif debt_eq > 200.0:
                score -= 0.8
                reasons.append(f"High Leverage ({debt_eq:.1f}%)")

        # 5. Daily Dollar Volume Liquidity
        dollar_vol = profile.get("dollar_volume_est", 0) or 0
        if dollar_vol >= 200_000_000:  # > $200M daily volume
            score += 0.5
            reasons.append("Tier-1 Mega Liquidity")
        elif dollar_vol < 50_000_000 and dollar_vol > 0:
            score -= 1.0
            reasons.append("Sub-optimal Liquidity for $300k Sizing")

        final_score = round(max(1.0, min(10.0, score)), 1)
        
        tier = "ELITE_BLUE_CHIP" if final_score >= 8.5 else (
            "STRONG_QUALITY" if final_score >= 7.0 else (
                "MODERATE" if final_score >= 5.0 else "SPECULATIVE"
            )
        )

        return {
            "symbol": profile.get("symbol", "UNKNOWN"),
            "quality_score": final_score,
            "tier": tier,
            "pe_ratio": profile.get("pe_ratio"),
            "operating_margin": op_margin,
            "return_on_equity": roe,
            "reasons": reasons,
            "summary": f"Tier: {tier} ({final_score}/10) | " + "; ".join(reasons[:3])
        }
