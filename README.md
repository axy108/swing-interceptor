# 🎯 SwingInterceptor

> **High-Conviction Algorithmic Swing Trading & Market Interceptor**  
> *Engineered for $100K–$300K positions on US Blue Chips seeking $5K–$10K profit targets (~2.0%–5.0% return) via 200 EMA bounces, earnings overreaction dips, sector tides, and DeepSeek AI conviction validation.*

---

## 🌟 Executive Overview & Trading Edge

`SwingInterceptor` is a dedicated, production-ready swing trading platform spun off from `trader-interceptor`. While traditional trading systems focus on frantic intraday scalping, `SwingInterceptor` codifies an asymmetric, multi-day manual swing trading methodology:

1. **Target Equities:** S&P 100 / Nasdaq 100 Blue Chips (`AAPL`, `MSFT`, `GOOGL`, `AMZN`, `NVDA`, `NFLX`, `META`, etc.) with daily dollar-volume exceeding $100M+ to ensure zero slippage on large market orders.
2. **Capital Allocation:** $100,000 to $300,000 per trade.
3. **Target Profit:** $5,000 to $10,000 per swing trade (~2.0% to 5.0% gain on invested capital), typically held for 2 to 10 trading days.
4. **Primary Quantitative Setups:**
   - **200 EMA Swing Bounce (Daily / Weekly):** Accumulation tests within 1.2x ATR of the 200 Exponential Moving Average, confirmed by reversal candlesticks (Hammer / Bullish Engulfing), volume surges (RVOL $\ge 1.15\times$), and turning MACD momentum.
   - **Earnings Overreaction Mean-Reversion:** Dip-buying strong balance sheet leaders (Quality Score $\ge 6.5/10$, Free Cash Flow positive) that drop $>3.5\%$ post-earnings due to emotional noise, when daily price action shows seller exhaustion.
   - **Industry & Sector Momentum Tides:** Sector ETF momentum tracking (`SMH`, `XLK`, `XLC`, `XLY`) to capture industry surges that lift constituent equities.
   - **Multi-Timeframe Confluence Hierarchy:** Cascading validation: Weekly Trend $\rightarrow$ Daily 200 EMA & Structure $\rightarrow$ 4-Hour Momentum Turning $\rightarrow$ 1-Hour Entry Timing.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Data Layer
        WB[Webull OpenAPI SDK] -->|1h, 4h, 1d, 1w OHLCV Bars| CACHE[(SQLite WAL Cache)]
        YF[Yahoo Finance Engine] -->|Balance Sheet, P/E, FCF, Margins, News| FUND[Fundamental Analyzer]
    end

    subgraph Quantitative Strategy Core
        CACHE --> MTF[Multi-Timeframe Technical Engine]
        MTF & FUND --> EMA200[200 EMA Bounce Detector]
        MTF & FUND --> EARN[Earnings Overreaction Detector]
        MTF & FUND --> SECT[Sector Surge Lift Detector]
        MTF & FUND --> PULL[HTF Trend Pullback Detector]
    end

    subgraph Dual-Stage Risk & Conviction Gate
        EMA200 & EARN & SECT & PULL --> KRONOS[Kronos Monte Carlo Neural Risk Forecaster]
        KRONOS -->|Win Prob >= 55%| DEEPSEEK[DeepSeek AI Quant Validator]
        DEEPSEEK -->|Conviction Score >= 8.5/10| SIZING[High-Capital Sizing Engine: $100k-$300k]
    end

    subgraph Execution & Telemetry
        SIZING --> DISCORD[Discord Webhook Rich Embeds]
        SIZING --> PAPER[Automated Paper Trading Journal]
        SIZING --> TELEM[SQLite Audit Logs & Telemetry]
    end
```

---

## 🚀 Quick Start & CLI Usage

### 1. Requirements & Installation
- Python 3.11+ (verified with Python 3.13)
- Install dependencies:
  ```bash
  pip install -r requirements.txt
  ```

### 2. Environment Configuration
Copy the configuration template:
```bash
cp .env.example .env
```
Fill in your credentials:
- `WEBULL_APP_KEY` & `WEBULL_APP_SECRET`: Webull OpenAPI credentials (runs in mock mode if unconfigured).
- `DEEPSEEK_API_KEY`: DeepSeek API key for AI conviction validation.
- `DISCORD_WEBHOOK_URL_SWING`: Discord webhook for instant mobile alerts.

### 3. CLI Commands

#### Analyze Any Ticker On-Demand (4-Pillar Deep-Dive)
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

Run all automated unit and integration tests:
```bash
python -m pytest tests/ -v
```
Current Test Suite: **22/22 Passing (100%)** across:
- `test_config.py`: Pydantic settings & US market hour schedules.
- `test_database.py`: SQLite WAL mode, schema auto-initialization, bar caching, and signal persistence.
- `test_data_adapters.py`: Webull OpenAPI adapter & Yahoo Finance profile engine.
- `test_technical.py`: EMA 9/20/50/200, ATR-14, RSI-14, MACD, RVOL, and MTF confluence.
- `test_fundamentals.py`: Quality scoring, earnings overreaction dips, and sector tides.
- `test_ai.py`: Kronos Monte Carlo trajectory predictor & DeepSeek AI conviction gate.
- `test_risk_and_alerts.py`: $100k–$300k sizing calculator, Discord embed generation, and paper journal lifecycle.
- `test_e2e.py`: Full end-to-end scanner pipeline integration.

---

## 📂 Multi-Session Continuity Architecture

This project maintains state across development sessions using dedicated Markdown tracking:
- [`ROADMAP.md`](./ROADMAP.md): Master architectural milestones.
- [`STATE.md`](./STATE.md): Live active state, current focus, and system status.
- [`TASKS.md`](./TASKS.md): Granular task tracker with verification logs.
- [`DECISIONS.md`](./DECISIONS.md): Architecture Decision Records (ADRs).
