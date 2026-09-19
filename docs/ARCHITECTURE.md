# 🏛️ SwingInterceptor — Complete System Architecture & Technical Stack

**Version:** 1.1.0  
**Target Equities:** High-Liquidity US Blue Chips (`AAPL`, `MSFT`, `NVDA`, `GOOGL`, `AMZN`, `META`, `NFLX`, etc.)  
**Capital Profile:** $100,000 – $300,000 Allocation | $5,000 – $10,000 Profit Target | Multi-Day Swing Horizon  

---

## 1. High-Level End-to-End System Architecture

```mermaid
flowchart TD
    subgraph UI_Layer["🖥️ Presentation & Workstation Layer"]
        CLI["CLI Tool (src/cli.py)<br/>• analyze, scan, monitor<br/>• watchlist, paper, serve"]
        WEB["Visual Dashboard (src/static/)<br/>• TradingView Lightweight Charts 4.1.1<br/>• 4-Pillar Scorecard Grid<br/>• Live Alerts & Paper Portfolio"]
    end

    subgraph API_Layer["⚡ Orchestration & API Layer (FastAPI / Uvicorn)"]
        SERVER["FastAPI Application (src/server.py)<br/>• REST Endpoints: /api/bars, /api/analyze<br/>• Static File Hosting: /static<br/>• BackgroundTasks Daemon Runner"]
        DAEMON["Monitoring Daemon (src/monitor/daemon.py)<br/>• Async Loop (1H / 4H / 1D)<br/>• Watchlist Scanner & Evaluator"]
    end

    subgraph Data_Layer["📥 Market Data Ingestion & Enrichment Layer"]
        WEBULL["Webull OpenAPI SDK (src/data/webull_client.py)<br/>• Live K-Lines: 1h, 4h, 1d, 1w<br/>• Local Bar Caching & Mock Fallback"]
        YFINANCE["Yahoo Finance Engine (src/data/yfinance_client.py)<br/>• Balance Sheets, P/E, Margins, FCF, ROE<br/>• Earnings History & Surprises<br/>• News Sentiment Headlines"]
        SECTOR_MAP["Sector & Industry Engine (src/analysis/sector.py)<br/>• Maps Tickers to Sector ETFs (SMH, XLK, XLC, XLY)<br/>• 5D / 20D Relative Strength & Tide Lift"]
    end

    subgraph Feature_Layer["📐 Quantitative Indicators & Setup Core"]
        TECH_ENG["MTF Technical Engine (src/analysis/technical.py)<br/>• EMA 9/20/50/200, ATR-14, RSI-14, MACD, RVOL<br/>• MTF Confluence Hierarchy (1W ➔ 1D ➔ 4H ➔ 1H)"]
        FUND_ENG["Fundamental Quality Evaluator (src/analysis/fundamentals.py)<br/>• Tiering: ELITE_BLUE_CHIP, STRONG, SPECULATIVE<br/>• Free Cash Flow, Margins, Leverage Checks"]
        
        SETUPS{"Quantitative Setup Detectors (src/analysis/setups/)"}
        EMA_BOUNCE["EMA 200 Swing Bounce<br/>(Daily / Weekly ATR Zone + Hammer / Engulfing)"]
        EARN_DIP["Earnings Overreaction Dip<br/>(Post-earnings selloff >3.5% + Seller exhaustion)"]
        PULLBACK["HTF Trend Pullback<br/>(Macro uptrend + EMA 20/50 pullback)"]
    end

    subgraph AI_Risk_Layer["🧠 Dual-Stage Risk & AI Conviction Gate"]
        KRONOS["Stage 1: Kronos Neural / Monte Carlo Forecaster (src/ai/kronos.py)<br/>• 100 Forward Price Path Simulations<br/>• Win-Probability % & Expected Return %<br/>• Statistical 95% VaR Stop Loss & 80th Pct Target"]
        GATE1{"Gate 1: Kronos Approval<br/>Win Prob >= 55% & Exp Return > 0"}
        
        DEEPSEEK["Stage 2: DeepSeek AI Quant Validator (src/ai/validator.py)<br/>• Model: deepseek-chat / deepseek-reasoner<br/>• Synthesizes Technicals + Fundamentals + Sector + Kronos<br/>• Strict Pydantic JSON Schema Validation<br/>• Telemetry & Token Cost Tracking"]
        GATE2{"Gate 2: High Conviction<br/>Score >= 8.5/10 & R:R >= 2.5:1"}
    end

    subgraph Sizing_Execution["💰 Capital Sizing & Execution Layer"]
        SIZING["High-Capital Sizing Engine (src/risk/sizing.py)<br/>• $100k-$300k Capital Sizing<br/>• Targets $5k-$10k Profit (~2%-5% Gain)<br/>• Liquidity Check: Position < 0.5% Daily Dollar Volume"]
        DISCORD["Discord Alert Dispatcher (src/alerts/discord.py)<br/>• Instant Color-Coded Rich Embeds<br/>• Entry, Stop Loss, Target Profit, R:R Brackets"]
        PAPER["Automated Paper Journal (src/execution/paper.py)<br/>• Forward Testing Portfolio<br/>• Trailing TP/SL Automatic Exits<br/>• Win Rate % & Realized P&L Analytics"]
    end

    subgraph Storage_Layer["💾 Persistence & State Layer (SQLite WAL)"]
        SQLITE[("SQLite Database (data/swing_interceptor.db)<br/>• PRAGMA journal_mode=WAL<br/>• tables: bars, watchlists, fundamentals_cache,<br/>  earnings_events, signals, paper_trades, telemetry")]
    end

    %% Connections
    CLI --> SERVER
    CLI --> DAEMON
    WEB <-->|REST & Polling| SERVER
    SERVER <--> DAEMON

    DAEMON --> WEBULL & YFINANCE & SECTOR_MAP
    WEBULL & YFINANCE & SECTOR_MAP --> TECH_ENG & FUND_ENG
    TECH_ENG & FUND_ENG --> SETUPS

    SETUPS --> EMA_BOUNCE & EARN_DIP & PULLBACK
    EMA_BOUNCE & EARN_DIP & PULLBACK --> KRONOS
    KRONOS --> GATE1
    GATE1 -- YES --> DEEPSEEK
    GATE1 -- NO --> SQLITE
    DEEPSEEK --> GATE2
    GATE2 -- YES --> SIZING
    GATE2 -- NO --> SQLITE

    SIZING --> DISCORD & PAPER
    PAPER & SIZING & TECH_ENG & WEBULL --> SQLITE
```

---

## 2. Detailed Technical Stack Matrix

| Layer | Component | Technology / Library | Version | Technical Purpose & Implementation Details |
| :--- | :--- | :--- | :--- | :--- |
| **Frontend UI** | **Charting Engine** | TradingView Lightweight Charts | `4.1.1` | Renders interactive HTML5 Canvas candlesticks across 1H, 4H, 1D, 1W. Overlays EMA 20/50/200, volume histogram, and dynamic execution price lines (Entry, Stop, Target). |
| | **Styling & Fonts** | Dark Glassmorphism CSS3 | Native | Backdrop filters (`blur(12px)`), responsive CSS Grid, Google Fonts (`Outfit`, `Space Grotesk`, `JetBrains Mono`), FontAwesome 6 icons. |
| | **Client Logic** | Vanilla Modern JavaScript (ES6+) | Native | High-speed, zero-dependency async client polling `/api/bars`, `/api/analyze`, `/api/status`, and managing chart state. |
| **API & Backend** | **Web Framework** | FastAPI | `0.128.0` | Asynchronous ASGI REST API providing OpenAPI schema generation, input validation, and background tasks. |
| | **ASGI Server** | Uvicorn | `0.40.0` | High-concurrency asynchronous HTTP server. |
| | **Configuration** | Pydantic Settings v2 | `2.10.1` | Environment variable parsing from `.env`, strict type validation, and US market schedule verification. |
| | **CLI Interface** | Rich + Argparse | `14.3.2` | Colorized terminal dashboards, formatted tables, and Windows UTF-8 encoded console output. |
| **Data Ingestion** | **Primary Market Data** | Webull OpenAPI Python SDK | `2.0.15` | Authenticated live US stock OHLCV bars (`Timespan.H1`, `H4`, `D1`, `W1`) with incremental SQLite bar caching. |
| | **Fundamentals & News** | Yahoo Finance (`yfinance`) | `1.2.0` | Financial statements (P/E, forward P/E, PEG, debt-to-equity, free cash flow, operating margin, ROE), earnings surprises, news. |
| | **HTTP Client** | Requests & HTTPX | `2.32.3` / `0.27.0` | Resilient network requests with connection pooling and timeouts. |
| **Quant Engine** | **Array Math** | NumPy & Pandas | `2.2.2` / `3.0.1` | High-performance vectorized calculation of Exponential Moving Averages, ATR-14, RSI-14, MACD, and RVOL. |
| | **Time-Series Forecaster** | Kronos Foundation / Monte Carlo | Custom / PyTorch | 100-path Geometric Brownian Motion Monte Carlo simulation generating 95% statistical VaR stop loss and 80th percentile targets. |
| | **AI Conviction Gate** | DeepSeek API via OpenAI SDK | `1.83.0` | LLM reasoning engine (`deepseek-chat`) synthesizing quantitative indicators into strict JSON validation results with telemetry. |
| **Risk & Execution**| **Position Sizing** | HighCapitalSizingCalculator | Custom | Parameterized for $100k-$300k capital allocation, $5k-$10k profit target, minimum 2.5:1 R:R, and daily volume liquidity filtering. |
| | **Alert Dispatcher** | Discord Webhooks | Native REST | Rich embedded alert cards with color-coded trade badges, risk brackets, dollar profit projections, and AI rationale. |
| | **Paper Trading** | SQLite Forward Tester | Custom | Automated virtual trade execution with real-time tracking against daily/hourly price updates and automatic TP/SL exits. |
| **Storage & State** | **Relational Database** | SQLite 3 | WAL Mode | Zero-config, thread-safe embedded database with Write-Ahead Logging (`PRAGMA journal_mode=WAL;`) for high concurrency. |
| **Testing & CI** | **Test Framework** | Pytest & Pytest-Asyncio | `9.0.2` / `1.3.0` | 28 automated tests covering 100% of indicators, setups, sizing, AI fallbacks, server endpoints, and docs synchronization. |

---

## 3. Data Flow & Signal Pipeline Execution

```mermaid
sequenceDiagram
    autonumber
    actor Trader as User / Scheduler
    participant Server as FastAPI / Daemon
    participant Market as Webull & yfinance
    participant Quant as Technical & Fundamental Engine
    participant Kronos as Kronos Monte Carlo (100 Paths)
    participant DeepSeek as DeepSeek AI Conviction Gate
    participant Sizing as High-Capital Sizer ($100k-$300k)
    participant Alert as Discord Webhook
    participant DB as SQLite Database (scanner.db)

    Trader->>Server: Trigger Ticker Analysis (e.g., AAPL)
    Server->>Market: Ingest Multi-Timeframe Bars (1W, 1D, 4H, 1H) & Fundamentals
    Market-->>Server: OHLCV Bars + Financial Ratios (FCF, Margins, P/E)
    Server->>Quant: Compute EMA 9/20/50/200, ATR-14, RSI, MACD, RVOL
    Quant->>Quant: Evaluate 4-Pillar Confluence (Weekly ➔ Daily 200 EMA ➔ 4H/1H)
    
    alt Setup Detected (e.g., 200 EMA Bounce or Earnings Dip)
        Quant->>Kronos: Simulate 100 Forward Paths (Horizon = 10 Bars)
        Kronos-->>Quant: Win Probability %, VaR 95% Stop, 80th Pct Target
        
        alt Kronos Win Probability >= 55%
            Quant->>DeepSeek: Send Comprehensive Multi-Timeframe Prompt
            DeepSeek-->>Quant: Return JSON: Confidence Score (1-10) + Rationale
            
            alt Conviction Score >= 8.5/10 (Approved)
                Quant->>Sizing: Calculate Sizing ($100k-$300k, $5k-$10k Profit)
                Sizing-->>Quant: Position Size (Shares), Allocated $, Profit Target $
                Quant->>Alert: Dispatch Rich Discord Embed
                Quant->>DB: Record Signal, Paper Trade, & Telemetry
            else Score < 8.5/10 (Rejected)
                Quant->>DB: Log Rejection in Telemetry Audit
            end
        else Kronos Win Prob < 55%
            Quant->>DB: Drop Trade (Bypass LLM Call)
        end
    else No Setup Detected
        Server->>Trader: Return Neutral Confluence Status
    end
    Server-->>Trader: Render Interactive Chart, Scorecard & Execution Plan
```

---

## 4. Multi-Timeframe Confluence Hierarchy

```
Weekly Chart (1W) ──────────► Macro Trend & 50/200 WEMA Institutional Anchor
       │
       ▼
 Daily Chart (1D) ──────────► Primary Swing Structure: 200 EMA Accumulation Zone / 
       │                      Post-Earnings Overreaction Dips / S&R Fractals
       ▼
 4-Hour Chart (4H) ─────────► Structural Turning Point: MACD Inflection & RSI Recovery
       │
       ▼
 1-Hour Chart (1H) ─────────► Precision Execution Timing: Volume Surge (RVOL >= 1.15x) & 
                              Bullish Candlestick Trigger
```

---

## 5. Security & Operational Guardrails

- **Zero-Secret Footprint**: All sensitive API keys (`WEBULL_APP_KEY`, `DEEPSEEK_API_KEY`, `DISCORD_WEBHOOK_URL`) are isolated in `.env` and excluded via `.gitignore`.
- **Concurrency & Concurrency Isolation**: SQLite runs in Write-Ahead Logging (`WAL`) mode with `NORMAL` synchronous commits, preventing write-lock contention between the background daemon and web dashboard.
- **Liquidity Enforcement**: Position sizing automatically checks daily dollar volume ($\ge \$100\text{M}$) and restricts position size to $< 0.5\%$ of daily volume to ensure zero market slippage.
- **Dual-Stage Risk Gate**: Trades with low statistical probability ($< 55\%$) are dropped by the Kronos Monte Carlo engine before calling the DeepSeek API, saving LLM tokens and reducing unnecessary alerting noise.
- **Automated Docs Synchronization**: `tests/test_docs_sync.py` runs during test automation to guarantee that `ROADMAP.md` and `TASKS.md` remain permanently in sync.
