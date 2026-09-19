# 🗺️ SwingInterceptor — Master Project Roadmap

## Vision
An autonomous swing-trading platform tailored for $100K–$300K positions in US blue chips, seeking $5K–$10K profit per trade across multi-day horizons via 200 EMA bounces, earnings overreaction dips, sector tides, and AI-validated conviction.

---

## Phases & Milestones

### 🏗️ Phase 1: Foundations & Architecture (Current)
- [x] Create project repository, `.gitignore`, and virtual environment configuration
- [x] Multi-session Markdown architecture (`ROADMAP.md`, `STATE.md`, `TASKS.md`, `DECISIONS.md`)
- [ ] Pydantic v2 application configuration (`src/config.py`) & `.env.example`
- [ ] SQLite database layer with WAL mode & schemas (`src/database.py`)
- [ ] Comprehensive unit tests for config & database models

### 📈 Phase 2: Market Data & Multi-Timeframe Technical Engine
- [ ] Webull OpenAPI client adapter for 1h, 4h, 1d, 1w OHLCV bars
- [ ] Yahoo Finance (`yfinance`) integration for company profiles, financials, and news
- [ ] Multi-timeframe Technical Analysis Engine (`src/analysis/technical.py`)
- [ ] Technical Setup: 200 EMA Swing Bounce (Daily/Weekly) with ATR tolerance
- [ ] Technical Setup: HTF Trend Pullback & S/R Breakout
- [ ] Unit & integration tests for technical indicators & setups

### 🏢 Phase 3: Fundamentals, Earnings & Sector Analysis
- [ ] Fundamental Quality Evaluator (`src/analysis/fundamentals.py`)
- [ ] Earnings Overreaction Dip Detector (`src/analysis/earnings.py`)
- [ ] Sector & Industry Momentum Analyzer (`src/analysis/sector.py`)
- [ ] Macro market alignment check (SPY/QQQ support confluence)
- [ ] Unit tests for fundamental & earnings analyzers

### 🧠 Phase 4: Local Neural Forecaster & AI Conviction Gate
- [ ] Kronos Neural & Monte Carlo time-series risk predictor (`src/ai/kronos.py`)
- [ ] DeepSeek API multi-timeframe reasoning validator (`src/ai/validator.py`)
- [ ] High-Conviction Gate filtering (>= 8.5/10 rating & R:R >= 2.5:1)
- [ ] Unit tests with mocked LLM and Kronos predictions

### 💰 Phase 5: High-Capital Position Sizing & Discord Alerting
- [ ] Risk & Sizing Calculator for $100k–$300k allocations targeting $5k–$10k gains (`src/risk/sizing.py`)
- [ ] Dollar liquidity gate (ensuring min $100M daily dollar-volume to prevent slippage)
- [ ] Discord Webhook rich embed dispatcher (`src/alerts/discord.py`)
- [ ] Automated Paper Trading Journal (`src/execution/paper.py`)

### ⚡ Phase 6: Continuous Monitoring Scheduler & CLI
- [ ] Async background monitoring daemon with 1h, 4h, 1d scheduling intervals (`src/monitor/daemon.py`)
- [ ] Interactive CLI (`python -m src.cli analyze AAPL`, `python -m src.cli monitor`)
- [ ] End-to-end integration tests & operational documentation (`README.md`)
