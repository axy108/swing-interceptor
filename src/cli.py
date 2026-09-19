import sys
import io
import argparse
import asyncio
import logging

# Ensure UTF-8 encoding on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from src.config import get_settings
from src.database import get_active_watchlist, add_watchlist_ticker
from src.monitor.daemon import SwingMonitoringDaemon
from src.execution.paper import PaperTradingJournal

console = Console(highlight=False)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

def cmd_analyze(symbol: str):
    """Runs a full 4-pillar deep-dive analysis on a single ticker."""
    console.print(Panel(f"[bold cyan][SCAN] Analyzing Ticker:[/bold cyan] [bold green]{symbol.upper()}[/bold green]", expand=False))
    
    daemon = SwingMonitoringDaemon()
    result = daemon.analyze_ticker(symbol)

    if not result:
        console.print(f"[bold red]Failed to analyze {symbol}. Check logs for details.[/bold red]")
        return

    # 1. Price & Multi-Timeframe Panel
    curr_price = result.get("current_price", 0.0)
    mtf = result.get("mtf_confluence", {})
    fund = result.get("fundamental_eval", {})
    sector = result.get("sector_trend", {})

    overview_table = Table(title=f"Market & Confluence Overview: {symbol.upper()}")
    overview_table.add_column("Pillar", style="cyan", justify="left")
    overview_table.add_column("Status / Metrics", style="white")

    overview_table.add_row("Current Price", f"${curr_price:.2f}")
    overview_table.add_row("Multi-Timeframe", mtf.get("summary_text", "N/A"))
    overview_table.add_row("Fundamental Quality", fund.get("summary", "N/A"))
    overview_table.add_row("Sector & Industry", sector.get("summary", "N/A"))

    console.print(overview_table)

    # 2. Setup Evaluation
    if result.get("triggered"):
        sig = result["signal"]
        sizing = result["sizing"]
        ai = result["ai_result"]
        kronos = result.get("kronos", {})

        trade_panel = Panel(
            f"[bold green]HIGH-CONVICTION SETUP TRIGGERED: {sig['setup_name']}[/bold green]\n\n"
            f"- Conviction Score: [yellow]{ai.get('confidence_score')}/10[/yellow] ([bold]{ai.get('status')}[/bold])\n"
            f"- Suggested Entry: ${sig['suggested_entry']:.2f}\n"
            f"- Stop Loss: ${sig['suggested_stop_loss']:.2f}\n"
            f"- Take Profit Target: ${sig['suggested_take_profit']:.2f}\n"
            f"- Allocated Capital: [cyan]${sig['allocated_capital']:,.2f}[/cyan] ({sig['share_count']} shares)\n"
            f"- Target Profit (USD): [bold green]+${sig['target_profit_usd']:,.2f}[/bold green]\n"
            f"- Max Defined Loss: [bold red]-${sizing.get('max_loss_usd', 0):,.2f}[/bold red] (R:R {sizing.get('risk_reward_ratio')}:1)\n\n"
            f"- Kronos Neural / MC Win Prob: {kronos.get('win_probability_pct')}% (Expected Return: +{kronos.get('expected_return_pct')}%\n\n"
            f"[bold cyan]DeepSeek AI Rationale:[/bold cyan]\n{ai.get('rationale')}",
            title="Swing Trade Execution Plan",
            border_style="green"
        )
        console.print(trade_panel)
    else:
        console.print(f"[yellow]No quantitative swing setup triggered at current price (${curr_price:.2f}). Waiting for next 1H/4H/Daily update.[/yellow]")

def cmd_scan():
    """Runs a single scan cycle across the entire active watchlist."""
    console.print("[bold cyan]Executing single swing scan cycle across watchlist...[/bold cyan]")
    daemon = SwingMonitoringDaemon()
    results = daemon.run_scan_cycle()
    console.print(f"[bold green]Scan completed. Processed {len(results)} symbols.[/bold green]")

def cmd_monitor(interval_hours: int):
    """Starts continuous background monitoring."""
    interval_sec = interval_hours * 3600
    console.print(f"[bold green]Starting continuous monitoring daemon every {interval_hours} hour(s)... (Press Ctrl+C to stop)[/bold green]")
    daemon = SwingMonitoringDaemon()
    try:
        asyncio.run(daemon.start_monitoring(interval_seconds=interval_sec))
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Monitoring stopped by user.[/bold yellow]")

def cmd_watchlist(add_sym: str = None):
    """Displays or updates active watchlist."""
    if add_sym:
        add_watchlist_ticker(add_sym)
        console.print(f"[bold green]Added {add_sym.upper()} to watchlist.[/bold green]")
    
    symbols = get_active_watchlist()
    table = Table(title="Active Watchlist")
    table.add_column("Symbol", style="cyan")
    for s in symbols:
        table.add_row(s)
    console.print(table)

def cmd_paper():
    """Displays paper trading performance."""
    journal = PaperTradingJournal()
    summary = journal.get_portfolio_summary()

    table = Table(title="Paper Trading Portfolio Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Open Positions", str(summary["open_positions"]))
    table.add_row("Closed Trades", str(summary["closed_trades"]))
    table.add_row("Winning Trades", str(summary["win_count"]))
    table.add_row("Win Rate", f"{summary['win_rate_pct']}%")
    table.add_row("Total Realized PnL", f"${summary['total_realized_pnl']:,.2f}")

def cmd_serve(host: str = "127.0.0.1", port: int = 8000, reload: bool = True):
    """Launches the SwingInterceptor Visual Workstation web server."""
    import uvicorn
    console.print(f"[bold green]Starting SwingInterceptor Visual Workstation at http://{host}:{port} (Hot Reload: {'Enabled' if reload else 'Disabled'})[/bold green]")
    uvicorn.run("src.server:app", host=host, port=port, reload=reload, reload_dirs=["src"] if reload else None)

def main():
    parser = argparse.ArgumentParser(description="SwingInterceptor CLI")
    subparsers = parser.add_subparsers(dest="command")

    # serve / dashboard
    p_serve = subparsers.add_parser("serve", help="Launch Visual Workstation Web Dashboard")
    p_serve.add_argument("--host", type=str, default="127.0.0.1", help="Host address (default: 127.0.0.1)")
    p_serve.add_argument("--port", type=int, default=8000, help="Port number (default: 8000)")
    p_serve.add_argument("--reload", action="store_true", default=True, help="Enable auto-reload on code/static changes (default: True)")
    p_serve.add_argument("--no-reload", dest="reload", action="store_false", help="Disable auto-reload")

    # analyze
    p_analyze = subparsers.add_parser("analyze", help="Analyze a single ticker")
    p_analyze.add_argument("symbol", type=str, help="Stock ticker symbol (e.g. AAPL, NVDA)")

    # scan
    subparsers.add_parser("scan", help="Run a single scan cycle across watchlist")

    # monitor
    p_monitor = subparsers.add_parser("monitor", help="Start continuous monitoring daemon")
    p_monitor.add_argument("--interval-hours", type=int, default=1, help="Scan frequency in hours (default: 1)")

    # watchlist
    p_wl = subparsers.add_parser("watchlist", help="Manage watchlist")
    p_wl.add_argument("--add", type=str, help="Add a ticker symbol to watchlist")

    # paper
    subparsers.add_parser("paper", help="Show paper trading portfolio")

    args = parser.parse_args()

    if args.command == "serve":
        cmd_serve(args.host, args.port, args.reload)
    elif args.command == "analyze":
        cmd_analyze(args.symbol)
    elif args.command == "scan":
        cmd_scan()
    elif args.command == "monitor":
        cmd_monitor(args.interval_hours)
    elif args.command == "watchlist":
        cmd_watchlist(args.add)
    elif args.command == "paper":
        cmd_paper()
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
