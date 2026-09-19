# 🎯 SwingInterceptor

> **High-Conviction Algorithmic Swing Trading & Market Interceptor**  
> *Engineered for $100K–$300K positions on US Blue Chips seeking $5K–$10K profit targets (~2.0%–5.0% return) via 200 EMA bounces, earnings overreaction dips, sector tides, and DeepSeek AI conviction validation.*

---

## 🌟 Executive Overview & Trading Edge

`SwingInterceptor` is a dedicated, production-ready swing trading platform with an interactive visual dashboard:

1. **Target Equities:** S&P 100 / Nasdaq 100 Blue Chips (`AAPL`, `MSFT`, `GOOGL`, `AMZN`, `NVDA`, `NFLX`, `META`, etc.) with daily dollar-volume exceeding $100M+ to ensure zero slippage on large market orders.
2. **Capital Allocation:** $100,000 to $300,000 per trade.
3. **Target Profit:** $5,000 to $10,000 per swing trade (~2.0% to 5.0% gain on invested capital), typically held for 2 to 10 trading days.
4. **Primary Quantitative Setups:**
   - **200 EMA Swing Bounce (Daily / Weekly):** Accumulation tests within 1.2x ATR of the 200 Exponential Moving Average, confirmed by reversal candlesticks (Hammer / Bullish Engulfing), volume surges (RVOL $\ge 1.15\times$), and turning MACD momentum.
   - **Earnings Overreaction Mean-Reversion:** Dip-buying strong balance sheet leaders (Quality Score $\ge 6.5/10$, Free Cash Flow positive) that drop $>3.5\%$ post-earnings due to emotional noise, when daily price action shows seller exhaustion.
   - **Industry & Sector Momentum Tides:** Sector ETF momentum tracking (`SMH`, `XLK`, `XLC`, `XLY`) to capture industry surges that lift constituent equities.
   - **Multi-Timeframe Confluence Hierarchy:** Cascading validation: Weekly Trend $\rightarrow$ Daily 200 EMA & Structure $\rightarrow$ 4-Hour Momentum Turning $\rightarrow$ 1-Hour Entry Timing.

---

## 🎨 Visual Workstation Dashboard (v1.1)

Launch the visual dashboard in your browser:
```bash
python -m src.cli serve --port 8000
```
Open **`http://localhost:8000`** to access:
- **Interactive Candlestick Chart (TradingView Lightweight Charts):**
  - Multi-timeframe switching (`1H`, `4H`, `1D`, `1W`).
  - Dynamic Overlays: **EMA 200** (gold bounce level), **EMA 50**, **EMA 20**, and **Volume / RVOL**.
  - Execution Price Lines: **Suggested Entry** (Cyan), **Stop Loss** (Red dashed), **Profit Target** (Emerald dashed).
- **4-Pillar Scorecard Grid:**
  - Multi-Timeframe Confluence %
  - Fundamental Quality Score & Tier (`ELITE_BLUE_CHIP`, margins, ROE, FCF)
  - Sector ETF Momentum & Industry Tide Lift
  - AI Conviction Rating & Kronos 100-Path Monte Carlo Forecast
- **Execution Plan Banner:** Displays exact capital allocation ($100k–$300k), target profit in USD ($5k–$10k), and DeepSeek AI narrative reasoning.
- **Watchlist Manager & On-Demand Ticker Deep-Dive:** Instant search bar and one-click ticker analysis.
- **Paper Trading Portfolio & Alert Feed:** Track open positions, view win rate, realized P&L, and execute manual exits.

---

## 🚀 CLI Commands

#### Start Visual Workstation Web App
```bash
python -m src.cli serve --port 8000
```

#### Analyze Any Ticker On-Demand (CLI 4-Pillar Deep-Dive)
```bash
python -m src.cli analyze AAPL
python -m src.cli analyze NVDA
```

#### Run a Single Scan Cycle Across Watchlist
```bash
python -m src.cli scan
```

#### Manage Watchlist
```bash
python -m src.cli watchlist
python -m src.cli watchlist --add MSFT
```

#### Start Continuous Background Monitoring Daemon
```bash
# Monitor every 1 hour (default)
python -m src.cli monitor --interval-hours 1

# Monitor every 4 hours
python -m src.cli monitor --interval-hours 4
```

#### View Paper Trading Portfolio Performance
```bash
python -m src.cli paper
```

---

## 🧪 Comprehensive Verification Suite

Run all automated unit, integration, and server tests:
```bash
python -m pytest tests/ -v
```
Current Test Suite: **27/27 Passing (100%)** across:
- `test_config.py`: Pydantic settings & US market hour schedules.
- `test_database.py`: SQLite WAL mode, schema auto-initialization, bar caching, and signal persistence.
- `test_data_adapters.py`: Webull OpenAPI adapter & Yahoo Finance profile engine.
- `test_technical.py`: EMA 9/20/50/200, ATR-14, RSI-14, MACD, RVOL, and MTF confluence.
- `test_fundamentals.py`: Quality scoring, earnings overreaction dips, and sector tides.
- `test_ai.py`: Kronos Monte Carlo trajectory predictor & DeepSeek AI conviction gate.
- `test_risk_and_alerts.py`: $100k–$300k sizing calculator, Discord embed generation, and paper journal lifecycle.
- `test_server.py`: FastAPI endpoints for bars, watchlist, paper trades, and static index.html.
- `test_e2e.py`: Full end-to-end scanner pipeline integration.
