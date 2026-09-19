import logging
import datetime
from typing import Dict, Any, List, Optional
from src.database import get_db_connection

logger = logging.getLogger("swing-interceptor")

class PaperTradingJournal:
    """
    Automated forward-testing paper journal for $100k-$300k swing trades.
    Tracks virtual entries, trailing exits at stop loss or profit targets,
    and maintains real-time performance metrics.
    """
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path

    def record_entry(
        self,
        symbol: str,
        direction: str,
        entry_price: float,
        shares: int,
        allocated_capital: float,
        stop_loss: float,
        take_profit: float,
        signal_id: Optional[int] = None,
        notes: str = ""
    ) -> int:
        conn = get_db_connection(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
        INSERT INTO paper_trades (
            signal_id, symbol, direction, entry_price, shares,
            allocated_capital, stop_loss, take_profit, status, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'OPEN', ?);
        """, (
            signal_id, symbol.upper(), direction, entry_price,
            shares, allocated_capital, stop_loss, take_profit, notes
        ))
        trade_id = cursor.lastrowid
        conn.commit()
        conn.close()
        logger.info(f"Opened paper trade #{trade_id} for {symbol}: {shares} shares @ ${entry_price:.2f}.")
        return trade_id

    def check_position_exits(self, symbol: str, current_price: float) -> List[Dict[str, Any]]:
        """
        Evaluates open positions for the given symbol against take-profit and stop-loss.
        """
        conn = get_db_connection(self.db_path)
        cursor = conn.cursor()
        cursor.execute("""
        SELECT id, direction, entry_price, shares, allocated_capital, stop_loss, take_profit
        FROM paper_trades
        WHERE symbol = ? AND status = 'OPEN';
        """, (symbol.upper(),))
        open_trades = cursor.fetchall()

        closed_events = []
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for trade in open_trades:
            t_id, direction, entry_p, shares, cap, sl, tp = trade
            should_close = False
            exit_status = "OPEN"

            if direction == "LONG":
                if current_price >= tp:
                    should_close = True
                    exit_status = "CLOSED_TP"
                elif current_price <= sl:
                    should_close = True
                    exit_status = "CLOSED_SL"
            else:
                if current_price <= tp:
                    should_close = True
                    exit_status = "CLOSED_TP"
                elif current_price >= sl:
                    should_close = True
                    exit_status = "CLOSED_SL"

            if should_close:
                realized_pnl = round(shares * (current_price - entry_p) if direction == "LONG" else shares * (entry_p - current_price), 2)
                return_pct = round((realized_pnl / max(1.0, cap)) * 100.0, 2)

                cursor.execute("""
                UPDATE paper_trades
                SET status = ?, exit_price = ?, exit_time = ?, realized_pnl = ?, return_pct = ?
                WHERE id = ?;
                """, (exit_status, current_price, now_str, realized_pnl, return_pct, t_id))

                closed_events.append({
                    "trade_id": t_id,
                    "symbol": symbol.upper(),
                    "status": exit_status,
                    "exit_price": current_price,
                    "realized_pnl": realized_pnl,
                    "return_pct": return_pct
                })
                logger.info(f"Closed paper trade #{t_id} ({exit_status}) at ${current_price:.2f} | PnL: ${realized_pnl:,.2f} ({return_pct:+.2f}%)")

        conn.commit()
        conn.close()
        return closed_events

    def get_portfolio_summary(self) -> Dict[str, Any]:
        """Calculates aggregate paper trading portfolio performance."""
        conn = get_db_connection(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM paper_trades WHERE status = 'OPEN';")
        open_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*), SUM(realized_pnl) FROM paper_trades WHERE status != 'OPEN';")
        closed_row = cursor.fetchone()
        closed_count = closed_row[0] or 0
        total_pnl = closed_row[1] or 0.0

        cursor.execute("SELECT COUNT(*) FROM paper_trades WHERE status = 'CLOSED_TP';")
        win_count = cursor.fetchone()[0] or 0

        win_rate = round((win_count / closed_count * 100.0), 1) if closed_count > 0 else 0.0

        conn.close()
        return {
            "open_positions": open_count,
            "closed_trades": closed_count,
            "win_count": win_count,
            "win_rate_pct": win_rate,
            "total_realized_pnl": round(total_pnl, 2)
        }
