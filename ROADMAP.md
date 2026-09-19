# 🗺️ SwingInterceptor — Master Project Roadmap

## Vision
An autonomous swing-trading platform tailored for $100K–$300K positions in US blue chips, seeking $5K–$10K profit per trade across multi-day horizons via 200 EMA bounces, earnings overreaction dips, sector tides, and AI-validated conviction.

---

## Phases & Milestones

### 🏗️ Phase 1: Foundations & Architecture (Completed ✅)
- [x] Create project repository, `.gitignore`, and virtual environment configuration
- [x] Multi-session Markdown architecture (`ROADMAP.md`, `STATE.md`, `TASKS.md`, `DECISIONS.md`)
- [x] Pydantic v2 application configuration (`src/config.py`) & `.env.example`
- [x] SQLite database layer with WAL mode & schemas (`src/database.py`)
- [x] Comprehensive unit tests for config & database models

### 📈 Phase 2: Market Data & Multi-Timeframe Technical Engine (Completed ✅)
- [x] Webull OpenAPI client adapter for 1h, 4h, 1d, 1w OHLCV bars (`src/data/webull_client.py`)
- [x] Yahoo Finance (`yfinance`) integration for company profiles, financials, and news (`src/data/yfinance_client.py`)
- [x] Multi-timeframe Technical Analysis Engine (`src/analysis/technical.py`)
- [x] Technical Setup: 200 EMA Swing Bounce (Daily/Weekly) with ATR tolerance (`src/analysis/setups/ema200_bounce.py`)
- [x] Technical Setup: HTF Trend Pullback & S/R Breakout (`src/analysis/setups/pullback.py`)
- [x] Unit & integration tests for technical indicators & setups

### 🏢 Phase 3: Fundamentals, Earnings & Sector Analysis (Completed ✅)
- [x] Fundamental Quality Evaluator (`src/analysis/fundamentals.py`)
- [x] Earnings Overreaction Dip Detector (`src/analysis/earnings.py`)
- [x] Sector & Industry Momentum Analyzer (`src/analysis/sector.py`)
- [x] Macro market alignment check (SPY/QQQ support confluence)
- [x] Unit tests for fundamental & earnings analyzers

### 🧠 Phase 4: Local Neural Forecaster & AI Conviction Gate (Completed ✅)
- [x] Kronos Neural & Monte Carlo time-series risk predictor (`src/ai/kronos.py`)
- [x] DeepSeek API multi-timeframe reasoning validator (`src/ai/validator.py`)
- [x] High-Conviction Gate filtering (>= 8.5/10 rating & R:R >= 2.5:1)
- [x] Unit tests with mocked LLM and Kronos predictions

### 💰 Phase 5: High-Capital Position Sizing & Discord Alerting (Completed ✅)
- [x] Risk & Sizing Calculator for $100k–$300k allocations targeting $5k–$10k gains (`src/risk/sizing.py`)
- [x] Dollar liquidity gate (ensuring min $100M daily dollar-volume to prevent slippage)
- [x] Discord Webhook rich embed dispatcher (`src/alerts/discord.py`)
- [x] Automated Paper Trading Journal (`src/execution/paper.py`)
- [x] Unit tests for risk sizing, Discord embeds, and paper trading

### ⚡ Phase 6: Continuous Monitoring Scheduler & CLI (Completed ✅)
- [x] Async background monitoring daemon with 1h, 4h, 1d scheduling intervals (`src/monitor/daemon.py`)
- [x] Interactive CLI (`python -m src.cli analyze AAPL`, `python -m src.cli monitor`) with Windows UTF-8 support
- [x] End-to-end integration tests (`tests/test_e2e.py`) & operational documentation (`README.md`)

### 🎨 Phase 7: v1.1 Visual Workstation & Architecture Diagrams (Completed ✅)
- [x] FastAPI server (`src/server.py`) serving static files and REST API endpoints
- [x] TradingView Lightweight Charts integration (`src/static/app.js`) rendering candlesticks, EMA 20/50/200, volume, and Entry/SL/TP brackets
- [x] Dark glassmorphism workstation UI (`src/static/style.css`, `src/static/index.html`) with 4-pillar scorecard grid
- [x] Interactive Watchlist manager & on-demand ticker deep-dive trigger
- [x] Live intercepted signals feed & paper trading portfolio visualizer with manual close action
- [x] CLI `serve` command (`python -m src.cli serve --port 8000`)
- [x] API test suite in `tests/test_server.py` (27/27 total passing tests)
- [x] Comprehensive System Architecture Specification & Diagrams (`docs/ARCHITECTURE.md`)

### 📡 Phase 8: Live Market Data Integrity & Lightweight Charts Hardening (Completed ✅)
- [x] Fix Webull OpenAPI client adapter methods (`market_data.get_history_bar`) and map SDK timespans (`D`, `W`, `M60`, `M240`)
- [x] Add high-reliability `yfinance` historical bar fallback for multi-timeframe feeds
- [x] Fix chronological ascending order and deduplication in SQLite bar retrieval and server chart endpoints
- [x] Ensure 100% compliant unique timestamps for TradingView Lightweight Charts (ISO strings for Daily/Weekly, integer UNIX epoch for Intraday)
- [x] Purge obsolete synthetic mock cache from database and verify live market prices (AVGO at ~$357+, AAPL at ~$336+)
- [x] Add auto-reset of deep-dive evaluation banner and 4-pillar scorecards when switching tickers

### 💾 Phase 9: Deep Dive Persistence, 4-Pillar Ticker Sync & Deep Linking (Completed ✅)
- [x] Create persistent `deep_dive_evaluations` SQLite table storing complete multi-pillar evaluation payloads
- [x] Implement `save_deep_dive_evaluation` and `get_latest_deep_dive_evaluation` in database layer
- [x] Expose `GET /api/deepdive/{symbol}` REST endpoint to consult past evaluations on demand
- [x] Automatically sync 4-pillar scorecards with the active ticker selected on the left
- [x] Implement URL deep linking (`?symbol=SYM` and `#SYM`) with browser history navigation while keeping signals and paper portfolio independent
- [x] Add visual evaluation timestamp indicator and relative time tracking ("Deep Dive: 5m ago") to inform user when to refresh data

### 🔥 Phase 10: Hot Reloading, Chart Indicator Toggles & Kronos AI Forecast Visualization (Completed ✅)
- [x] Implement live browser hot reloading via SSE (`/api/dev/live-reload`) and CLI `--reload` flag (`src/server.py`, `src/cli.py`)
- [x] Add interactive chart legend toggles to show/hide indicators (EMA 20, EMA 50, EMA 200, Volume, Targets & Stops, Kronos AI)
- [x] Extend Kronos predictor engine to generate forward multi-bar price path trajectories (mean forecast, 80th/20th percentile confidence envelopes)
- [x] Render Kronos neural/MC predictions directly on TradingView Lightweight Charts with forward time projections and target markers
- [x] Add on-chart Kronos AI forecast summary badge with win probability and expected return
- [x] Unit & integration tests for Kronos trajectory generation, live reload SSE endpoint, and bars endpoint forecast attachment (33/33 tests passing)

---

## 🚀 Future Roadmap & Enhancements (v1.2+)
- [ ] Automated Trailing Stop Loss order execution via broker API
- [ ] Telegram Bot interactive buttons for one-click mobile trade approval
- [ ] Push notifications to mobile via Pushover / WebPush
