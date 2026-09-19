// ==============================================================================
// SwingInterceptor Dashboard Application
// ==============================================================================

let currentSymbol = "AAPL";
let currentTimeframe = "1d";
let chart = null;
let candleSeries = null;
let volumeSeries = null;
let ema20Series = null;
let ema50Series = null;
let ema200Series = null;
let kronosSeries = null;
let kronosUpperSeries = null;
let kronosLowerSeries = null;
let activePriceLines = [];
let currentExecutionPlan = null;
let currentKronosData = null;

let indicatorVisibility = {
    ema200: true,
    ema50: true,
    ema20: true,
    kronos: true,
    levels: true,
    volume: true,
};

document.addEventListener("DOMContentLoaded", () => {
    // Detect deep link ticker from URL (e.g. ?symbol=NVDA or #NVDA)
    const initialSym = getInitialSymbolFromUrl();
    if (initialSym) {
        currentSymbol = initialSym;
    }

    initChart();
    setupEventListeners();
    setupIndicatorToggles();
    initHotReload();
    refreshAll();
    
    // Support browser Back/Forward navigation with deep links
    window.addEventListener("popstate", () => {
        const sym = getInitialSymbolFromUrl() || "AAPL";
        if (sym !== currentSymbol) {
            selectTicker(sym);
        }
    });

    // Auto-refresh status & tables every 6 seconds
    setInterval(pollSystemStatus, 6000);
});

function getInitialSymbolFromUrl() {
    try {
        const urlParams = new URLSearchParams(window.location.search);
        const paramSymbol = urlParams.get("symbol") || urlParams.get("ticker");
        if (paramSymbol) return paramSymbol.trim().toUpperCase();

        const hash = window.location.hash.replace("#", "").trim().toUpperCase();
        if (hash && hash.length <= 6 && !hash.includes("/")) {
            return hash;
        }
    } catch (e) {
        console.warn("Could not parse deep link URL:", e);
    }
    return null;
}

function updateUrlDeepLink(symbol) {
    try {
        const url = new URL(window.location);
        url.searchParams.set("symbol", symbol);
        window.history.replaceState({ symbol }, "", url.toString());
    } catch (e) {
        // Fallback for non-standard environments
        window.location.hash = symbol;
    }
}

function initChart() {
    const container = document.getElementById("chart-container");
    if (!container) return;

    chart = LightweightCharts.createChart(container, {
        layout: {
            background: { color: "#11141d" },
            textColor: "#9aa5b8",
            fontFamily: "'Space Grotesk', monospace",
        },
        grid: {
            vertLines: { color: "rgba(255, 255, 255, 0.04)" },
            horzLines: { color: "rgba(255, 255, 255, 0.04)" },
        },
        crosshair: {
            mode: LightweightCharts.CrosshairMode.Normal,
        },
        rightPriceScale: {
            borderColor: "rgba(255, 255, 255, 0.08)",
        },
        timeScale: {
            borderColor: "rgba(255, 255, 255, 0.08)",
            timeVisible: true,
            secondsVisible: false,
        },
    });

    // 1. Candlestick Series
    candleSeries = chart.addCandlestickSeries({
        upColor: "#2ed573",
        downColor: "#ff4757",
        borderVisible: false,
        wickUpColor: "#2ed573",
        wickDownColor: "#ff4757",
    });

    // 2. Volume Series (sub-panel scale)
    volumeSeries = chart.addHistogramSeries({
        priceFormat: { type: "volume" },
        priceScaleId: "",
    });
    volumeSeries.priceScale().applyOptions({
        scaleMargins: {
            top: 0.8,
            bottom: 0,
        },
    });

    // 3. Technical Indicator Overlays
    ema20Series = chart.addLineSeries({
        color: "#00d2ff",
        lineWidth: 2,
        title: "EMA 20",
    });

    ema50Series = chart.addLineSeries({
        color: "#1e90ff",
        lineWidth: 2,
        title: "EMA 50",
    });

    // EMA 200 - Core Institutional Swing Bounce Indicator
    ema200Series = chart.addLineSeries({
        color: "#ffbd2e",
        lineWidth: 3,
        title: "EMA 200",
    });

    // 4. Kronos Neural & Monte Carlo Forecast Series
    kronosUpperSeries = chart.addLineSeries({
        color: "rgba(255, 118, 172, 0.45)",
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dotted,
        title: "Kronos 80% Bound",
        priceLineVisible: false,
        lastValueVisible: false,
    });

    kronosLowerSeries = chart.addLineSeries({
        color: "rgba(255, 118, 172, 0.45)",
        lineWidth: 1,
        lineStyle: LightweightCharts.LineStyle.Dotted,
        title: "Kronos 20% Bound",
        priceLineVisible: false,
        lastValueVisible: false,
    });

    kronosSeries = chart.addLineSeries({
        color: "#ff76ac",
        lineWidth: 2,
        lineStyle: LightweightCharts.LineStyle.Dashed,
        title: "Kronos Forecast",
        priceLineVisible: false,
        lastValueVisible: true,
    });

    // Responsive resize handler
    window.addEventListener("resize", () => {
        if (chart && container) {
            chart.applyOptions({
                width: container.clientWidth,
                height: container.clientHeight,
            });
        }
    });
}

function setupEventListeners() {
    // Timeframe selector
    document.querySelectorAll(".tf-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".tf-btn").forEach((b) => b.classList.remove("active"));
            btn.classList.add("active");
            currentTimeframe = btn.getAttribute("data-tf");
            loadChartData(currentSymbol, currentTimeframe);
        });
    });

    // Deep Dive button
    const btnAnalyze = document.getElementById("btn-deep-dive");
    if (btnAnalyze) {
        btnAnalyze.addEventListener("click", () => runDeepDive(currentSymbol));
    }

    // Add Watchlist Symbol
    const inputAdd = document.getElementById("input-add-symbol");
    if (inputAdd) {
        inputAdd.addEventListener("keypress", (e) => {
            if (e.key === "Enter") {
                const sym = inputAdd.value.trim().toUpperCase();
                if (sym) {
                    addSymbolToWatchlist(sym);
                    inputAdd.value = "";
                }
            }
        });
    }

    // Daemon toggle button
    const btnDaemon = document.getElementById("btn-toggle-daemon");
    if (btnDaemon) {
        btnDaemon.addEventListener("click", toggleDaemon);
    }

    // Tab switcher
    document.querySelectorAll(".tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach((c) => (c.style.display = "none"));
            btn.classList.add("active");
            const targetId = btn.getAttribute("data-tab");
            const target = document.getElementById(targetId);
            if (target) target.style.display = "block";
        });
    });
}

async function refreshAll() {
    await pollSystemStatus();
    await loadWatchlist();
    await selectTicker(currentSymbol);
    await loadSignals();
    await loadPaperTrades();
}

async function loadChartData(symbol, timeframe) {
    try {
        const res = await fetch(`/api/bars/${encodeURIComponent(symbol)}?timeframe=${encodeURIComponent(timeframe)}&count=250`);
        if (!res.ok) throw new Error("Failed to fetch bars");
        const data = await res.json();

        document.getElementById("active-symbol").innerText = data.symbol;
        document.getElementById("active-price").innerText = `$${data.current_price.toFixed(2)}`;

        // Clear existing price lines
        activePriceLines.forEach((line) => candleSeries.removePriceLine(line));
        activePriceLines = [];

        // Set series data cleanly
        candleSeries.setData(data.candlesticks || []);
        volumeSeries.setData(data.volume || []);
        ema20Series.setData(data.ema_20 || []);
        ema50Series.setData(data.ema_50 || []);
        ema200Series.setData(data.ema_200 || []);

        // Render Kronos forecast if present in bars data or saved state
        if (data.kronos_forecast) {
            currentKronosData = data.kronos_forecast;
            renderKronosTrajectory(data.kronos_forecast, timeframe);
        } else if (currentKronosData) {
            renderKronosTrajectory(currentKronosData, timeframe);
        }

        // Apply active execution plan price lines
        if (currentExecutionPlan) {
            redrawPriceLines(currentExecutionPlan);
        }

        // Apply active indicator visibility settings
        applyAllIndicatorVisibility();

        chart.timeScale().fitContent();
    } catch (e) {
        console.error("Error loading chart bars for " + symbol + ":", e);
    }
}

async function runDeepDive(symbol) {
    const btn = document.getElementById("btn-deep-dive");
    btn.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Analyzing...`;
    btn.disabled = true;

    try {
        const res = await fetch(`/api/analyze/${encodeURIComponent(symbol)}`);
        if (!res.ok) throw new Error("Deep dive analysis failed");
        const data = await res.json();

        updateScorecards(data);
        updateExecutionPlan(data);
        const evalTime = data.evaluated_at || new Date().toISOString();
        updateDeepDiveIndicator(evalTime);
        if (data.kronos) {
            currentKronosData = data.kronos;
            renderKronosTrajectory(data.kronos, currentTimeframe);
        }
        await loadSignals();
        await loadPaperTrades();
    } catch (e) {
        console.error("Error executing deep dive:", e);
        alert(`Analysis failed for ${symbol}: ${e.message}`);
    } finally {
        btn.innerHTML = `<i class="fa-solid fa-bolt"></i> 4-Pillar Deep Dive`;
        btn.disabled = false;
    }
}

function updateScorecards(data) {
    // 1. Multi-Timeframe Pillar
    const mtf = data.mtf_confluence || {};
    document.getElementById("mtf-score").innerText = `${mtf.score_pct || 0}%`;
    document.getElementById("mtf-weekly").innerText = mtf.weekly_trend || "--";
    document.getElementById("mtf-daily").innerText = mtf.daily_context || "--";
    document.getElementById("mtf-4h").innerText = mtf.four_hour_momentum || "--";
    document.getElementById("mtf-1h").innerText = mtf.hourly_trigger || "--";

    // 2. Fundamental Quality Pillar
    const fund = data.fundamental_eval || {};
    document.getElementById("fund-score").innerText = `${fund.quality_score || 0}/10`;
    document.getElementById("fund-tier").innerText = fund.tier || "--";
    document.getElementById("fund-pe").innerText = fund.pe_ratio ? fund.pe_ratio.toFixed(1) : "--";
    document.getElementById("fund-margin").innerText = fund.operating_margin ? `${(fund.operating_margin * 100).toFixed(1)}%` : "--";
    document.getElementById("fund-roe").innerText = fund.return_on_equity ? `${(fund.return_on_equity * 100).toFixed(1)}%` : "--";

    // 3. Sector Momentum Pillar
    const sector = data.sector_trend || {};
    document.getElementById("sector-score").innerText = `${sector.sector_strength_score || 0}/10`;
    document.getElementById("sector-etf").innerText = (data.sector_mapping && data.sector_mapping.etf_proxy) || "XLK/SMH";
    document.getElementById("sector-5d").innerText = sector.return_5d_pct ? `${(sector.return_5d_pct * 100).toFixed(1)}%` : "--";
    document.getElementById("sector-status").innerText = sector.sector_status || "--";
    document.getElementById("sector-lift").innerText = sector.is_sector_surging ? "YES (Surging)" : "Normal";

    // 4. AI & Kronos Pillar
    const kronos = data.kronos || {};
    const ai = data.ai_result || {};
    document.getElementById("ai-conviction-score").innerText = `${ai.confidence_score || 0}/10`;
    document.getElementById("kronos-win-prob").innerText = `${kronos.win_probability_pct || 0}%`;
    document.getElementById("kronos-exp-ret").innerText = `${kronos.expected_return_pct ? kronos.expected_return_pct.toFixed(2) : 0}%`;
    document.getElementById("kronos-var-stop").innerText = `$${kronos.suggested_var_stop_loss || 0}`;
    document.getElementById("ai-decision").innerText = ai.status || "EVALUATED";
}

function redrawPriceLines(data) {
    if (!candleSeries) return;
    activePriceLines.forEach((l) => candleSeries.removePriceLine(l));
    activePriceLines = [];

    if (indicatorVisibility.levels === false) {
        return; // Suppress drawing when levels indicator is toggled off
    }

    const sig = (data && data.signal) || {};
    if (sig.suggested_entry) {
        const entryLine = candleSeries.createPriceLine({
            price: sig.suggested_entry,
            color: "#00d2ff",
            lineWidth: 2,
            lineStyle: LightweightCharts.LineStyle.Solid,
            title: "ENTRY",
        });
        activePriceLines.push(entryLine);
    }

    if (sig.suggested_stop_loss) {
        const stopLine = candleSeries.createPriceLine({
            price: sig.suggested_stop_loss,
            color: "#ff4757",
            lineWidth: 2,
            lineStyle: LightweightCharts.LineStyle.Dashed,
            title: "STOP",
        });
        activePriceLines.push(stopLine);
    }

    if (sig.suggested_take_profit) {
        const tpLine = candleSeries.createPriceLine({
            price: sig.suggested_take_profit,
            color: "#2ed573",
            lineWidth: 2,
            lineStyle: LightweightCharts.LineStyle.Dashed,
            title: "TARGET",
        });
        activePriceLines.push(tpLine);
    }
}

function updateExecutionPlan(data) {
    currentExecutionPlan = data;
    const banner = document.getElementById("plan-banner");
    const badge = document.getElementById("setup-badge");

    if (!data || !data.triggered) {
        if (banner) banner.style.display = "none";
        if (badge) badge.style.display = "none";
        redrawPriceLines(null);
        return;
    }

    const sig = data.signal || {};
    const sizing = data.sizing || {};
    const ai = data.ai_result || {};

    if (banner) banner.style.display = "flex";
    if (badge) {
        badge.style.display = "inline-block";
        badge.innerText = sig.setup_name;
    }

    document.getElementById("plan-setup-name").innerText = sig.setup_name;
    document.getElementById("plan-conviction").innerText = `⭐ ${ai.confidence_score}/10 (${ai.status})`;
    document.getElementById("plan-rationale").innerText = ai.rationale || "";
    document.getElementById("plan-capital").innerText = `$${(sizing.allocated_capital || 100000).toLocaleString("en-US", { minimumFractionDigits: 2 })}`;
    document.getElementById("plan-profit").innerText = `+$${(sizing.target_profit_usd || 5000).toLocaleString("en-US", { minimumFractionDigits: 2 })}`;
    document.getElementById("plan-rr").innerText = `${sizing.risk_reward_ratio || 2.5}:1`;

    redrawPriceLines(data);
}

function parseIsoDate(isoString) {
    if (!isoString) return null;
    let s = String(isoString).trim();
    if (!s.includes("T")) s = s.replace(" ", "T");
    if (!s.endsWith("Z") && !s.includes("+") && !s.includes("-", 10)) s += "Z";
    const d = new Date(s);
    return isNaN(d.getTime()) ? null : d;
}

function formatRelativeTime(isoString) {
    if (!isoString) return "Not evaluated yet";
    try {
        const evalDate = parseIsoDate(isoString);
        if (!evalDate) return String(isoString).slice(0, 16);

        const now = new Date();
        // Prevent negative diff from subtle clock skew
        const diffSecs = Math.max(0, Math.floor((now.getTime() - evalDate.getTime()) / 1000));

        // Format to user's local 24h clock time (e.g. "14:56")
        const localTimeStr = evalDate.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false });

        if (diffSecs < 60) {
            return `Just now (${localTimeStr})`;
        } else if (diffSecs < 3600) {
            const mins = Math.floor(diffSecs / 60);
            return `${mins}m ago (${localTimeStr})`;
        } else if (diffSecs < 86400) {
            const hours = Math.floor(diffSecs / 3600);
            return `${hours}h ago (${localTimeStr})`;
        } else {
            const days = Math.floor(diffSecs / 86400);
            const dateStr = evalDate.toLocaleDateString([], { month: "short", day: "numeric" });
            return `${days}d ago (${dateStr} ${localTimeStr})`;
        }
    } catch (e) {
        return String(isoString).slice(0, 16);
    }
}

function updateDeepDiveIndicator(evaluatedAt) {
    const pill = document.getElementById("deep-dive-indicator");
    const timeText = document.getElementById("deep-dive-time-text");
    const scorecardTime = document.getElementById("eval-time-string");

    if (!evaluatedAt) {
        if (pill) {
            pill.classList.remove("fresh");
            pill.classList.add("pending");
        }
        if (timeText) timeText.innerText = "Deep Dive: Pending";
        if (scorecardTime) scorecardTime.innerText = "Not evaluated yet";
        return;
    }

    const evalDate = parseIsoDate(evaluatedAt);
    const relTime = formatRelativeTime(evaluatedAt);
    if (timeText) timeText.innerText = `Deep Dive: ${relTime}`;
    if (scorecardTime) {
        const fullLocal = evalDate
            ? `${evalDate.toLocaleDateString()} ${evalDate.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false })}`
            : evaluatedAt;
        scorecardTime.innerText = `${fullLocal} (${relTime})`;
    }

    if (pill) {
        pill.classList.remove("pending");
        pill.classList.add("fresh");
    }
}

function resetEvaluation() {
    currentExecutionPlan = null;
    currentKronosData = null;
    renderKronosTrajectory(null);
    updateDeepDiveIndicator(null);

    // Hide execution plan banner and setup badge
    const banner = document.getElementById("plan-banner");
    if (banner) banner.style.display = "none";

    const badge = document.getElementById("setup-badge");
    if (badge) {
        badge.style.display = "none";
        badge.innerText = "";
    }

    // Clear active chart price lines
    if (candleSeries) {
        activePriceLines.forEach((line) => candleSeries.removePriceLine(line));
    }
    activePriceLines = [];

    // Reset 4-Pillar Scorecards back to placeholder state
    const mtfScore = document.getElementById("mtf-score");
    if (mtfScore) mtfScore.innerText = "--%";
    const mtfWeekly = document.getElementById("mtf-weekly");
    if (mtfWeekly) mtfWeekly.innerText = "--";
    const mtfDaily = document.getElementById("mtf-daily");
    if (mtfDaily) mtfDaily.innerText = "--";
    const mtf4h = document.getElementById("mtf-4h");
    if (mtf4h) mtf4h.innerText = "--";
    const mtf1h = document.getElementById("mtf-1h");
    if (mtf1h) mtf1h.innerText = "--";

    const fundScore = document.getElementById("fund-score");
    if (fundScore) fundScore.innerText = "--/10";
    const fundTier = document.getElementById("fund-tier");
    if (fundTier) fundTier.innerText = "--";
    const fundPe = document.getElementById("fund-pe");
    if (fundPe) fundPe.innerText = "--";
    const fundMargin = document.getElementById("fund-margin");
    if (fundMargin) fundMargin.innerText = "--";
    const fundRoe = document.getElementById("fund-roe");
    if (fundRoe) fundRoe.innerText = "--";

    const sectorScore = document.getElementById("sector-score");
    if (sectorScore) sectorScore.innerText = "--/10";
    const sectorEtf = document.getElementById("sector-etf");
    if (sectorEtf) sectorEtf.innerText = "--";
    const sector5d = document.getElementById("sector-5d");
    if (sector5d) sector5d.innerText = "--";
    const sectorStatus = document.getElementById("sector-status");
    if (sectorStatus) sectorStatus.innerText = "--";
    const sectorLift = document.getElementById("sector-lift");
    if (sectorLift) sectorLift.innerText = "--";

    const aiScore = document.getElementById("ai-conviction-score");
    if (aiScore) aiScore.innerText = "--/10";
    const kronosWin = document.getElementById("kronos-win-prob");
    if (kronosWin) kronosWin.innerText = "--%";
    const kronosExp = document.getElementById("kronos-exp-ret");
    if (kronosExp) kronosExp.innerText = "--%";
    const kronosVar = document.getElementById("kronos-var-stop");
    if (kronosVar) kronosVar.innerText = "--";
    const aiDecision = document.getElementById("ai-decision");
    if (aiDecision) aiDecision.innerText = "--";
}

async function selectTicker(symbol) {
    const sym = symbol.trim().toUpperCase();
    currentSymbol = sym;

    // 1. Update active highlight in watchlist
    document.querySelectorAll(".watchlist-item").forEach((el) => {
        const symEl = el.querySelector(".item-symbol");
        if (symEl && symEl.innerText.trim().toUpperCase() === sym) {
            el.classList.add("active");
        } else {
            el.classList.remove("active");
        }
    });

    // 2. Update URL deep link for direct access & sharing
    updateUrlDeepLink(sym);

    // 3. Load chart data
    await loadChartData(currentSymbol, currentTimeframe);

    // 4. Fetch and sync 4-Pillar evaluation from database
    await loadSavedEvaluation(sym);
}

async function loadSavedEvaluation(symbol) {
    try {
        const res = await fetch(`/api/deepdive/${encodeURIComponent(symbol)}`);
        if (!res.ok) {
            resetEvaluation();
            return;
        }
        const data = await res.json();
        if (data.status === "SUCCESS" && data.data) {
            updateScorecards(data.data);
            updateExecutionPlan(data.data);
            updateDeepDiveIndicator(data.data.evaluated_at || data.data.created_at);
            if (data.data.kronos) {
                currentKronosData = data.data.kronos;
                renderKronosTrajectory(data.data.kronos, currentTimeframe);
            }
        } else {
            resetEvaluation();
        }
    } catch (e) {
        console.warn("Could not load saved deep dive for " + symbol + ":", e);
        resetEvaluation();
    }
}

async function loadWatchlist() {
    try {
        const res = await fetch("/api/watchlist");
        const data = await res.json();
        const list = data.watchlist || [];

        document.getElementById("watchlist-count").innerText = list.length;
        const container = document.getElementById("watchlist-container");
        container.innerHTML = "";

        list.forEach((sym) => {
            const item = document.createElement("div");
            item.className = `watchlist-item ${sym === currentSymbol ? "active" : ""}`;
            item.innerHTML = `
                <span class="item-symbol">${sym}</span>
                <span class="item-tag"><i class="fa-solid fa-chart-line"></i></span>
            `;
            item.addEventListener("click", () => {
                selectTicker(sym);
            });
            container.appendChild(item);
        });
    } catch (e) {
        console.error("Error loading watchlist:", e);
    }
}

async function addSymbolToWatchlist(symbol) {
    try {
        const res = await fetch("/api/watchlist/add", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ symbol }),
        });
        if (res.ok) {
            await loadWatchlist();
            selectTicker(symbol);
        }
    } catch (e) {
        console.error("Error adding symbol:", e);
    }
}

async function loadSignals() {
    try {
        const res = await fetch("/api/signals?limit=15");
        const data = await res.json();
        const tbody = document.getElementById("signals-tbody");
        tbody.innerHTML = "";

        if (!data.signals || !data.signals.length) {
            tbody.innerHTML = `<tr><td colspan="10" style="text-align: center; color: var(--text-muted);">No signals recorded yet.</td></tr>`;
            return;
        }

        data.signals.forEach((s) => {
            const row = document.createElement("tr");
            const statusColor = s.status === "APPROVED" ? "#2ed573" : "#ffbd2e";
            row.innerHTML = `
                <td>${s.created_at.slice(5, 16)}</td>
                <td><strong style="color: var(--color-cyan); cursor: pointer;" onclick="switchTicker('${s.symbol}')">${s.symbol}</strong></td>
                <td>${s.setup_name}</td>
                <td><span style="color: var(--color-gold); font-weight: 700;">${s.conviction_score.toFixed(1)}/10</span></td>
                <td>$${s.suggested_entry.toFixed(2)}</td>
                <td>$${s.suggested_stop_loss.toFixed(2)}</td>
                <td>$${s.suggested_take_profit.toFixed(2)}</td>
                <td>$${(s.allocated_capital || 0).toLocaleString()}</td>
                <td style="color: #2ed573; font-weight: 700;">+$${(s.target_profit_usd || 0).toLocaleString()}</td>
                <td><span style="color: ${statusColor}; font-weight: 600;">${s.status}</span></td>
            `;
            tbody.appendChild(row);
        });
    } catch (e) {
        console.error("Error loading signals:", e);
    }
}

async function loadPaperTrades() {
    try {
        const [resTrades, resSummary] = await Promise.all([
            fetch("/api/paper/trades"),
            fetch("/api/paper/summary"),
        ]);
        const tradesData = await resTrades.json();
        const summaryData = await resSummary.json();

        // Update PnL Chip in Tab Header
        const pnl = summaryData.total_realized_pnl || 0;
        const pnlChip = document.getElementById("paper-pnl-chip");
        pnlChip.innerText = `${pnl >= 0 ? "+" : ""}$${pnl.toLocaleString("en-US", { minimumFractionDigits: 2 })}`;
        pnlChip.style.color = pnl >= 0 ? "var(--color-green)" : "var(--color-red)";

        const tbody = document.getElementById("paper-tbody");
        tbody.innerHTML = "";

        if (!tradesData.trades || !tradesData.trades.length) {
            tbody.innerHTML = `<tr><td colspan="10" style="text-align: center; color: var(--text-muted);">No paper trades recorded.</td></tr>`;
            return;
        }

        tradesData.trades.forEach((t) => {
            const row = document.createElement("tr");
            const isOpen = t.status === "OPEN";
            const actionBtn = isOpen
                ? `<button class="btn btn-secondary" style="padding: 2px 8px; font-size: 11px;" onclick="closeTrade(${t.id})">Close</button>`
                : `<span style="color: var(--text-muted);">Closed</span>`;

            row.innerHTML = `
                <td>${t.entry_time.slice(5, 16)}</td>
                <td><strong style="color: var(--color-cyan); cursor: pointer;" onclick="switchTicker('${t.symbol}')">${t.symbol}</strong></td>
                <td>${t.shares}</td>
                <td>$${t.entry_price.toFixed(2)}</td>
                <td>$${t.stop_loss.toFixed(2)}</td>
                <td>$${t.take_profit.toFixed(2)}</td>
                <td><span style="color: ${isOpen ? "var(--color-cyan)" : "var(--text-muted)"}; font-weight: 600;">${t.status}</span></td>
                <td style="color: ${t.realized_pnl >= 0 ? "var(--color-green)" : "var(--color-red)"}; font-weight: 700;">$${t.realized_pnl.toFixed(2)}</td>
                <td style="color: ${t.return_pct >= 0 ? "var(--color-green)" : "var(--color-red)"};">${t.return_pct.toFixed(2)}%</td>
                <td>${actionBtn}</td>
            `;
            tbody.appendChild(row);
        });
    } catch (e) {
        console.error("Error loading paper trades:", e);
    }
}

async function closeTrade(tradeId) {
    if (!confirm(`Are you sure you want to close trade #${tradeId} at market price?`)) return;
    try {
        const res = await fetch(`/api/paper/close/${tradeId}`, { method: "POST" });
        if (res.ok) {
            await loadPaperTrades();
        }
    } catch (e) {
        console.error("Error closing trade:", e);
    }
}

function switchTicker(symbol) {
    selectTicker(symbol);
}

async function pollSystemStatus() {
    try {
        const res = await fetch("/api/status");
        const data = await res.json();

        // Market Dot
        const mktDot = document.getElementById("market-dot");
        const mktText = document.getElementById("market-text");
        if (data.market_open) {
            mktDot.className = "dot open";
            mktText.innerText = "US Market: Open";
        } else {
            mktDot.className = "dot closed";
            mktText.innerText = "US Market: Closed";
        }

        // Daemon Dot & Button
        const dDot = document.getElementById("daemon-dot");
        const dText = document.getElementById("daemon-text");
        const dBtn = document.getElementById("btn-toggle-daemon");

        if (data.daemon_running) {
            dDot.className = "dot open";
            dText.innerText = "Daemon: Active";
            dBtn.innerHTML = `<i class="fa-solid fa-stop"></i> Stop Monitor`;
        } else {
            dDot.className = "dot";
            dText.innerText = "Daemon: Standby";
            dBtn.innerHTML = `<i class="fa-solid fa-play"></i> Start Monitor`;
        }
    } catch (e) {
        console.error("Error polling system status:", e);
    }
}

async function toggleDaemon() {
    const dText = document.getElementById("daemon-text").innerText;
    const isRunning = dText.includes("Active");
    const endpoint = isRunning ? "/api/daemon/stop" : "/api/daemon/start";

    try {
        const res = await fetch(endpoint, { method: "POST" });
        if (res.ok) {
            await pollSystemStatus();
        }
    } catch (e) {
        console.error("Error toggling daemon:", e);
    }
}

// ==============================================================================
// Kronos Neural & Monte Carlo Trajectory Forecast Visualizer
// ==============================================================================
function renderKronosTrajectory(kronosData, timeframe) {
    if (!kronosSeries || !kronosUpperSeries || !kronosLowerSeries) return;

    const overlay = document.getElementById("kronos-chart-overlay");

    if (!kronosData || !kronosData.trajectory || kronosData.trajectory.length === 0) {
        kronosSeries.setData([]);
        kronosUpperSeries.setData([]);
        kronosLowerSeries.setData([]);
        kronosSeries.setMarkers([]);
        if (overlay) overlay.style.display = "none";
        return;
    }

    const trajectory = kronosData.trajectory;
    const tf = timeframe || currentTimeframe;

    const meanPoints = [];
    const upperPoints = [];
    const lowerPoints = [];

    trajectory.forEach((step) => {
        let timeVal = step.time;
        if (tf !== "1d" && tf !== "1w" && step.timestamp) {
            timeVal = step.timestamp;
        }
        meanPoints.push({ time: timeVal, value: step.predicted_price });
        upperPoints.push({ time: timeVal, value: step.upper_bound });
        lowerPoints.push({ time: timeVal, value: step.lower_bound });
    });

    kronosSeries.setData(meanPoints);
    kronosUpperSeries.setData(upperPoints);
    kronosLowerSeries.setData(lowerPoints);

    // Marker on the final predicted forward step
    if (meanPoints.length > 0) {
        const lastPt = meanPoints[meanPoints.length - 1];
        const targetPrice = kronosData.suggested_target_take_profit || lastPt.value;
        const winProb = kronosData.win_probability_pct || 50;
        const expRet = kronosData.expected_return_pct || 0;

        kronosSeries.setMarkers([
            {
                time: lastPt.time,
                position: "aboveBar",
                color: "#ff76ac",
                shape: "arrowDown",
                text: `Kronos Target: $${targetPrice} (${winProb}% Win, +${expRet}%)`,
            },
        ]);
    }

    // Update on-chart floating overlay badge
    if (overlay) {
        overlay.style.display = "flex";
        const probEl = document.getElementById("kronos-overlay-prob");
        const retEl = document.getElementById("kronos-overlay-return");
        const targetEl = document.getElementById("kronos-overlay-target");

        if (probEl) probEl.innerText = `${kronosData.win_probability_pct}% Win`;
        if (retEl) {
            const ret = kronosData.expected_return_pct || 0;
            retEl.innerText = `${ret >= 0 ? "+" : ""}${ret}% Exp`;
            retEl.className = `kronos-metric-val ${ret >= 0 ? "green" : "red"}`;
        }
        if (targetEl) {
            targetEl.innerText = `Target: $${kronosData.suggested_target_take_profit || "--"}`;
        }
    }
}

// ==============================================================================
// Indicator Visibility Management (Show / Hide Controls)
// ==============================================================================
function setupIndicatorToggles() {
    const saved = localStorage.getItem("swing_indicator_visibility");
    if (saved) {
        try {
            indicatorVisibility = Object.assign(indicatorVisibility, JSON.parse(saved));
        } catch (e) {}
    }

    document.querySelectorAll(".legend-toggle-btn").forEach((btn) => {
        const ind = btn.getAttribute("data-indicator");
        if (!ind) return;

        const isVisible = indicatorVisibility[ind] !== false;
        updateIndicatorButtonUI(btn, isVisible);
        applyIndicatorVisibility(ind, isVisible);

        btn.addEventListener("click", () => {
            const current = indicatorVisibility[ind] !== false;
            const nextState = !current;
            indicatorVisibility[ind] = nextState;
            try {
                localStorage.setItem("swing_indicator_visibility", JSON.stringify(indicatorVisibility));
            } catch (e) {}

            updateIndicatorButtonUI(btn, nextState);
            applyIndicatorVisibility(ind, nextState);
        });
    });
}

function updateIndicatorButtonUI(btn, isVisible) {
    const eye = btn.querySelector(".eye-icon");
    if (isVisible) {
        btn.classList.remove("dimmed");
        btn.classList.add("active");
        if (eye) eye.className = "fa-solid fa-eye eye-icon";
    } else {
        btn.classList.remove("active");
        btn.classList.add("dimmed");
        if (eye) eye.className = "fa-solid fa-eye-slash eye-icon";
    }
}

function applyIndicatorVisibility(ind, isVisible) {
    if (ind === "ema200" && ema200Series) {
        ema200Series.applyOptions({ visible: isVisible });
    } else if (ind === "ema50" && ema50Series) {
        ema50Series.applyOptions({ visible: isVisible });
    } else if (ind === "ema20" && ema20Series) {
        ema20Series.applyOptions({ visible: isVisible });
    } else if (ind === "volume" && volumeSeries) {
        volumeSeries.applyOptions({ visible: isVisible });
    } else if (ind === "kronos") {
        if (kronosSeries) kronosSeries.applyOptions({ visible: isVisible });
        if (kronosUpperSeries) kronosUpperSeries.applyOptions({ visible: isVisible });
        if (kronosLowerSeries) kronosLowerSeries.applyOptions({ visible: isVisible });
        const overlay = document.getElementById("kronos-chart-overlay");
        if (overlay) {
            overlay.style.opacity = isVisible ? "1" : "0.2";
        }
    } else if (ind === "levels") {
        if (candleSeries) {
            if (!isVisible) {
                activePriceLines.forEach((l) => candleSeries.removePriceLine(l));
                activePriceLines = [];
            } else if (currentExecutionPlan) {
                redrawPriceLines(currentExecutionPlan);
            }
        }
    }
}

function applyAllIndicatorVisibility() {
    Object.keys(indicatorVisibility).forEach((key) => {
        applyIndicatorVisibility(key, indicatorVisibility[key] !== false);
    });
}

// ==============================================================================
// Live Hot Reloading (Browser SSE Client)
// ==============================================================================
function initHotReload() {
    try {
        const es = new EventSource("/api/dev/live-reload");
        const dot = document.getElementById("live-reload-dot");
        const text = document.getElementById("live-reload-text");

        es.onopen = () => {
            if (dot) dot.className = "dot green";
            if (text) text.innerText = "Hot Reload: Active";
        };

        es.onmessage = (e) => {
            if (e.data === "reload") {
                console.log("[HotReload] Static assets updated, reloading page...");
                window.location.reload();
            }
        };

        es.onerror = () => {
            if (dot) dot.className = "dot amber";
            if (text) text.innerText = "Hot Reload: Reconnecting...";
        };
    } catch (err) {
        console.warn("Hot reload SSE could not initialize:", err);
    }
}
