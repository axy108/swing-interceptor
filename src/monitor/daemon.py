import time
import asyncio
import logging
import signal
from typing import List, Dict, Any, Optional
import pandas as pd

from src.config import get_settings, is_market_open
from src.database import (
    get_active_watchlist,
    add_watchlist_ticker,
    save_signal,
    record_telemetry_event,
    save_deep_dive_evaluation
)
from src.data.webull_client import WebullClientAdapter
from src.data.yfinance_client import YahooFinanceAdapter
from src.analysis.technical import calculate_technical_indicators, MultiTimeframeAnalyzer
from src.analysis.fundamentals import FundamentalQualityEvaluator
from src.analysis.sector import SectorMomentumAnalyzer
from src.analysis.setups.ema200_bounce import EMA200SwingBounceSetup
from src.analysis.setups.pullback import HTFTrendPullbackSetup
from src.analysis.earnings import EarningsOverreactionDetector
from src.ai.kronos import KronosPredictorEngine
from src.ai.validator import DeepSeekAIValidator
from src.risk.sizing import HighCapitalSizingCalculator
from src.alerts.discord import DiscordAlertDispatcher
from src.execution.paper import PaperTradingJournal

logger = logging.getLogger("swing-interceptor")

class SwingMonitoringDaemon:
    """
    Continuous multi-timeframe monitoring daemon for swing trading blue chips.
    Orchestrates the complete pipeline:
    Data Ingestion -> MTF Technicals -> Fundamentals -> Setups -> Kronos -> DeepSeek AI -> Sizing -> Discord -> Paper Journal.
    """
    def __init__(self, db_path: Optional[str] = None):
        self.settings = get_settings()
        self.db_path = db_path
        self.is_running = False

        # Initialize Subagents and Adapters
        self.webull = WebullClientAdapter()
        self.yfinance = YahooFinanceAdapter()
        self.kronos = KronosPredictorEngine()
        self.ai_validator = DeepSeekAIValidator()
        self.sizer = HighCapitalSizingCalculator()
        self.discord = DiscordAlertDispatcher()
        self.paper = PaperTradingJournal(db_path=self.db_path)

        # Setup Detectors
        self.setups = [
            EMA200SwingBounceSetup(),
            EarningsOverreactionDetector(),
            HTFTrendPullbackSetup()
        ]

    def analyze_ticker(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Executes an exhaustive 4-Pillar Deep-Dive Analysis on a single ticker.
        """
        symbol = symbol.upper().strip()
        start_t = time.time()
        logger.info(f"Initiating full deep-dive analysis for {symbol}...")

        # 1. Fetch Multi-Timeframe Bars (1W, 1D, 4H, 1H)
        bars_1w = self.webull.get_bars(symbol, "1w", count=250)
        bars_1d = self.webull.get_bars(symbol, "1d", count=300)
        bars_4h = self.webull.get_bars(symbol, "4h", count=100)
        bars_1h = self.webull.get_bars(symbol, "1h", count=60)

        if bars_1d.empty:
            logger.warning(f"No daily bar data available for {symbol}.")
            return None

        # 2. Compute Technical Indicators
        bars_1w = calculate_technical_indicators(bars_1w, "1w")
        bars_1d = calculate_technical_indicators(bars_1d, "1d")
        bars_4h = calculate_technical_indicators(bars_4h, "4h")
        bars_1h = calculate_technical_indicators(bars_1h, "1h")

        curr_price = float(bars_1d['close'].iloc[-1])

        # 3. Multi-Timeframe Confluence Evaluation
        mtf_confluence = MultiTimeframeAnalyzer.evaluate_confluence(bars_1w, bars_1d, bars_4h, bars_1h)

        # 4. Fundamental Quality Evaluation
        profile = self.yfinance.get_company_profile(symbol)
        fund_eval = FundamentalQualityEvaluator.evaluate_quality(profile)

        # 5. Sector Momentum Evaluation
        sector_mapping = SectorMomentumAnalyzer.get_sector_mapping(symbol)
        sector_etf_bars = self.webull.get_bars(sector_mapping["etf_proxy"], "1d", count=60)
        sector_etf_bars = calculate_technical_indicators(sector_etf_bars, "1d")
        sector_trend = SectorMomentumAnalyzer.evaluate_sector_trend(sector_etf_bars)

        # 6. Update open paper positions for this symbol
        self.paper.check_position_exits(symbol, curr_price)

        # 7. Evaluate Quantitative Setups
        triggered_setup = None
        for detector in self.setups:
            res = detector.evaluate(
                bars_1d,
                mtf_context=mtf_confluence,
                fundamental_context=fund_eval
            )
            if res:
                triggered_setup = res
                break

        if not triggered_setup:
            logger.debug(f"{symbol}: No quantitative setup triggered at current price (${curr_price:.2f}).")
            kronos_forecast = self.kronos.forecast_trajectory(
                bars_1d,
                setup_direction="LONG",
                forecast_horizon=10,
                num_simulations=100
            )
            eval_score = round(min(10.0, (fund_eval["quality_score"] * 0.4 + (mtf_confluence["score_pct"] / 10.0) * 0.3 + sector_trend["sector_strength_score"] * 0.3)), 1)
            result = {
                "symbol": symbol,
                "current_price": curr_price,
                "triggered": False,
                "mtf_confluence": mtf_confluence,
                "fundamental_eval": fund_eval,
                "sector_trend": sector_trend,
                "kronos": kronos_forecast,
                "ai_result": {
                    "confidence_score": eval_score,
                    "status": "WATCHLIST",
                    "rationale": f"Monitoring {symbol}. Multi-timeframe context: {mtf_confluence['daily_context']}. Awaiting optimal swing setup trigger."
                }
            }
            save_deep_dive_evaluation(symbol, result, db_path=self.db_path)
            return result

        logger.info(f"? Setup TRIGGERED for {symbol}: {triggered_setup['setup_name']}!")

        # 8. Dual-Stage Risk Gate: Kronos Monte Carlo Neural Forecast
        kronos_forecast = self.kronos.forecast_trajectory(
            bars_1d,
            setup_direction=triggered_setup["direction"],
            forecast_horizon=10,
            num_simulations=100
        )

        # 9. AI Conviction Gate: DeepSeek API Validation
        recent_bars_list = bars_1d.tail(5).to_dict(orient="records")
        ai_result = self.ai_validator.validate_setup(
            symbol=symbol,
            setup_name=triggered_setup["setup_name"],
            direction=triggered_setup["direction"],
            trigger_price=triggered_setup["trigger_price"],
            timeframe=triggered_setup.get("timeframe", "1d"),
            indicators=triggered_setup.get("details", {}),
            recent_bars=recent_bars_list,
            mtf_summary=mtf_confluence["summary_text"],
            fundamental_summary=fund_eval["summary"],
            sector_summary=sector_trend["summary"],
            kronos_context=kronos_forecast
        )

        # 10. Position Sizing ($100k - $300k, $5k - $10k target profit)
        entry_p = ai_result.suggested_entry if ai_result.suggested_entry > 0 else triggered_setup["trigger_price"]
        sl_p = ai_result.suggested_stop_loss if ai_result.suggested_stop_loss > 0 else triggered_setup["suggested_stop_loss"]
        tp_p = ai_result.suggested_take_profit if ai_result.suggested_take_profit > 0 else triggered_setup["suggested_take_profit"]

        sizing = self.sizer.calculate_sizing(
            symbol=symbol,
            entry_price=entry_p,
            stop_loss=sl_p,
            take_profit=tp_p,
            conviction_score=ai_result.confidence_score,
            dollar_volume_daily=profile.get("dollar_volume_est", 500_000_000.0)
        )

        # Check Conviction Threshold for Alerting (default >= 8.5)
        is_approved = (ai_result.status == "APPROVED") and (ai_result.confidence_score >= self.settings.min_conviction_score)

        signal_data = {
            "symbol": symbol,
            "setup_name": triggered_setup["setup_name"],
            "direction": triggered_setup["direction"],
            "timeframe": triggered_setup.get("timeframe", "1d"),
            "trigger_price": triggered_setup["trigger_price"],
            "suggested_entry": sizing.entry_price,
            "suggested_stop_loss": sizing.stop_loss,
            "suggested_take_profit": sizing.take_profit,
            "allocated_capital": sizing.allocated_capital,
            "share_count": sizing.share_count,
            "target_profit_usd": sizing.target_profit_usd,
            "conviction_score": ai_result.confidence_score,
            "rationale": ai_result.rationale,
            "mtf_alignment": mtf_confluence["summary_text"],
            "status": "APPROVED" if is_approved else "REJECTED"
        }

        signal_id = save_signal(signal_data, db_path=self.db_path)

        # 11. Dispatch Discord Rich Alert & Enter Paper Trade if Approved
        if is_approved:
            self.discord.send_swing_alert(
                symbol=symbol,
                setup_name=triggered_setup["setup_name"],
                direction=triggered_setup["direction"],
                conviction_score=ai_result.confidence_score,
                entry_price=sizing.entry_price,
                stop_loss=sizing.stop_loss,
                take_profit=sizing.take_profit,
                allocated_capital=sizing.allocated_capital,
                share_count=sizing.share_count,
                target_profit_usd=sizing.target_profit_usd,
                max_loss_usd=sizing.max_loss_usd,
                rr_ratio=sizing.risk_reward_ratio,
                rationale=ai_result.rationale,
                mtf_summary=mtf_confluence["summary_text"],
                quality_summary=fund_eval["summary"],
                sector_summary=sector_trend["summary"]
            )

            self.paper.record_entry(
                symbol=symbol,
                direction=triggered_setup["direction"],
                entry_price=sizing.entry_price,
                shares=sizing.share_count,
                allocated_capital=sizing.allocated_capital,
                stop_loss=sizing.stop_loss,
                take_profit=sizing.take_profit,
                signal_id=signal_id,
                notes=f"Auto-executed from {triggered_setup['setup_name']} (Score: {ai_result.confidence_score}/10)"
            )

        duration_ms = int((time.time() - start_t) * 1000)
        record_telemetry_event(
            event_type="ticker_analysis_cycle",
            symbol=symbol,
            timeframe="1d",
            duration_ms=duration_ms,
            status="APPROVED" if is_approved else "EVALUATED",
            details=f"Conviction: {ai_result.confidence_score}/10 | Setup: {triggered_setup['setup_name']}",
            db_path=self.db_path
        )

        result = {
            "symbol": symbol,
            "current_price": curr_price,
            "triggered": True,
            "signal": signal_data,
            "sizing": sizing.model_dump(),
            "ai_result": ai_result.model_dump(),
            "kronos": kronos_forecast,
            "mtf_confluence": mtf_confluence,
            "fundamental_eval": fund_eval,
            "sector_trend": sector_trend
        }
        save_deep_dive_evaluation(symbol, result, db_path=self.db_path)
        return result

    def run_scan_cycle(self) -> List[Dict[str, Any]]:
        """Executes a complete scan cycle across all actively tracked watchlist symbols."""
        watchlist = get_active_watchlist(db_path=self.db_path)
        if not watchlist:
            # Seed with default blue chips
            for sym in self.settings.default_tickers_list:
                add_watchlist_ticker(sym, db_path=self.db_path)
            watchlist = get_active_watchlist(db_path=self.db_path)

        logger.info(f"Starting swing scan cycle across {len(watchlist)} symbols: {', '.join(watchlist[:8])}...")
        results = []
        for symbol in watchlist:
            try:
                res = self.analyze_ticker(symbol)
                if res:
                    results.append(res)
            except Exception as e:
                logger.error(f"Error analyzing {symbol} during scan cycle: {str(e)}")

        return results

    async def start_monitoring(self, interval_seconds: int = 3600):
        """Asynchronous background monitoring daemon loop."""
        self.is_running = True
        logger.info(f"Swing Monitoring Daemon started (Scan Interval: {interval_seconds}s).")

        while self.is_running:
            try:
                self.run_scan_cycle()
            except Exception as e:
                logger.error(f"Error in monitoring loop: {str(e)}")

            # Sleep in small increments for responsive shutdown
            for _ in range(max(1, interval_seconds // 2)):
                if not self.is_running:
                    break
                await asyncio.sleep(2)

        logger.info("Swing Monitoring Daemon stopped.")

    def stop(self):
        self.is_running = False
