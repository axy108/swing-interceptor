# 🏛️ SwingInterceptor — Architecture Decision Records (ADR)

## ADR-001: Separation from Trader Interceptor into Dedicated Swing Platform
- **Date**: 2026-09-19
- **Status**: Approved
- **Context**: `trader-interceptor` mixed 5-minute intraday scalping with 4-hour swing setups, creating configuration bloat and conflicting risk metrics. The trader operates a distinct $100K–$300K swing strategy on blue chips targeting $5K–$10K gains across multi-day horizons.
- **Decision**: Spin off a dedicated project (`SwingInterceptor`) focused 100% on swing setups, multi-timeframe analysis (1h, 4h, 1d, 1w), fundamentals, and post-earnings overreaction dips.
- **Consequences**: Cleaner domain boundaries, dedicated risk formulas, specialized AI prompts, and laser-focused alerting.

## ADR-002: Dual Data Feed (Webull OpenAPI + Yahoo Finance)
- **Date**: 2026-09-19
- **Status**: Approved
- **Context**: Webull OpenAPI delivers fast, authenticated live market bars, but lacks deep fundamental balance sheet metrics, news sentiment, and historical earnings surprise tracking.
- **Decision**: Use Webull OpenAPI for primary multi-timeframe price bars (`1h`, `4h`, `1d`, `1w`), and Yahoo Finance (`yfinance`) for company fundamentals (P/E, FCF, Margins, Debt) and earnings event analysis.
- **Consequences**: Provides best-of-both-worlds market telemetry without requiring costly institutional fundamental API subscriptions.

## ADR-003: DeepSeek AI + Kronos Neural / Statistical Predictor
- **Date**: 2026-09-19
- **Status**: Approved
- **Context**: The system requires quantitative risk modeling (Monte Carlo path simulation) and high-level reasoning to evaluate complex multi-timeframe setups.
- **Decision**: Maintain the Kronos predictor (dual-mode: PyTorch foundation model or numpy statistical Monte Carlo) to generate 95% VaR stops, and DeepSeek API (`deepseek-chat`) as the AI Conviction Gate evaluating qualitative and quantitative confluence.
- **Consequences**: Institutional-grade risk modeling with ultra-low token cost and rapid inference.

## ADR-004: Discord Webhook as Primary Notification Channel
- **Date**: 2026-09-19
- **Status**: Approved
- **Context**: The trader needs immediate, rich mobile alerts with trade parameters, chart summaries, and AI reasoning. Discord Webhooks provide zero-setup rich embeds without bot hosting overhead.
- **Decision**: Implement Discord as the primary alerting channel with rich color-coded embeds for LONG setups, targets, and risk brackets. Keep Telegram adapter interface pluggable for future expansion.
- **Consequences**: Immediate deployment without bot token creation or polling infrastructure.
