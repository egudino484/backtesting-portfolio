import argparse
import sys
import pandas as pd
from backtesting import Backtest

import config
import data
from strategy import MomentumSwing


METRICS = [
    "Start", "End", "Duration",
    "Equity Final [$]", "Equity Peak [$]",
    "Return [%]", "Buy & Hold Return [%]",
    "Return (Ann.) [%]", "Volatility (Ann.) [%]",
    "Sharpe Ratio", "Sortino Ratio", "Calmar Ratio",
    "Max. Drawdown [%]", "Avg. Drawdown [%]",
    "# Trades", "Win Rate [%]", "Profit Factor", "Expectancy [%]",
]


def run_one(ticker: str, plot: bool = False):
    df = data.load(ticker, config.START_DATE, config.END_DATE, interval=config.INTERVAL)
    bt = Backtest(
        df,
        MomentumSwing,
        cash=config.INITIAL_CASH,
        commission=config.COMMISSION,
        exclusive_orders=True,
    )
    stats = bt.run()
    last_price = float(df["Close"].iloc[-1])
    last_time  = df.index[-1]

    # --- Trades cerrados ---
    closed = stats.get("_trades")
    if closed is not None and not closed.empty:
        n = len(closed)
        closed = closed.copy()
        closed["Status"]     = "CLOSED"
        closed["Side"]       = MomentumSwing.trade_side[:n]
        closed["EntryRSI"]   = MomentumSwing.trade_entry_rsi[:n]
        closed["StopPrice"]  = MomentumSwing.trade_stop_price[:n]
        closed["ExitReason"] = MomentumSwing.trade_exit_reason[:n]
    else:
        closed = pd.DataFrame()

    # --- Posiciones abiertas (entradas sin salida registrada) ---
    n_entries = len(MomentumSwing.trade_side)
    n_exits   = len(MomentumSwing.trade_exit_reason)
    open_rows = []
    for i in range(n_exits, n_entries):
        side        = MomentumSwing.trade_side[i]
        entry_price = MomentumSwing.trade_entry_price[i]
        entry_time  = MomentumSwing.trade_entry_time[i]
        stop_price  = MomentumSwing.trade_stop_price[i]
        entry_rsi   = MomentumSwing.trade_entry_rsi[i]
        size_frac   = MomentumSwing.trade_size[i]
        # Calcular unidades y PnL al precio actual
        units = (size_frac * config.INITIAL_CASH) / entry_price
        if side == "LONG":
            pnl = (last_price - entry_price) * units
        else:
            pnl = (entry_price - last_price) * units
        ret_pct = pnl / (entry_price * units) if entry_price * units != 0 else 0
        duration = last_time - entry_time
        open_rows.append({
            "Status":      "OPEN",
            "Side":        side,
            "EntryTime":   entry_time,
            "ExitTime":    last_time,
            "EntryPrice":  entry_price,
            "ExitPrice":   last_price,
            "EntryRSI":    entry_rsi,
            "StopPrice":   stop_price,
            "ExitReason":  "(abierta al cierre)",
            "Size":        round(units, 2),
            "PnL":         round(pnl, 2),
            "ReturnPct":   round(ret_pct * 100, 2),
            "Duration":    duration,
        })
    open_df = pd.DataFrame(open_rows) if open_rows else pd.DataFrame()

    if plot:
        bt.plot(filename=f".cache/{ticker}_report.html", open_browser=False)
    return stats, closed, open_df


def _fmt_trades(trades: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in [
        "Status", "Side", "EntryTime", "ExitTime", "EntryPrice", "ExitPrice",
        "EntryRSI", "StopPrice", "ExitReason", "Size", "PnL", "ReturnPct", "Duration",
    ] if c in trades.columns]
    d = trades[cols].copy()
    for col in ["EntryPrice", "ExitPrice", "StopPrice"]:
        if col in d.columns:
            d[col] = d[col].map("${:,.2f}".format)
    if "PnL" in d.columns:
        d["PnL"] = d["PnL"].map("${:,.2f}".format)
    if "ReturnPct" in d.columns:
        d["ReturnPct"] = d["ReturnPct"].map("{:.2f}%".format)
    if "Size" in d.columns:
        d["Size"] = d["Size"].map("{:.2f}".format)
    if "EntryRSI" in d.columns:
        d["EntryRSI"] = d["EntryRSI"].map(lambda x: f"{x:.1f}" if x is not None else "-")
    return d


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--tickers", "-t", nargs="+", default=None,
        help="Override tickers from config.py",
    )
    parser.add_argument("--plot", action="store_true", help="Save HTML plot per ticker")
    args = parser.parse_args()

    tickers = args.tickers or config.TICKERS
    rows = []
    open_pnl_map = {}

    for ticker in tickers:
        print(f"\n=== {ticker} ===")
        try:
            stats, closed, open_df = run_one(ticker, plot=args.plot)
        except Exception as e:
            print(f"  ERROR: {e}", file=sys.stderr)
            continue

        summary = {m: stats.get(m) for m in METRICS if m in stats}
        summary["Ticker"] = ticker
        rows.append(summary)

        print(f"  {'Capital inicial':<28} ${config.INITIAL_CASH:>12,.2f}")
        for k, v in summary.items():
            if k == "Ticker":
                continue
            if k in ("Equity Final [$]", "Equity Peak [$]"):
                print(f"  {k:<28} ${v:>12,.2f}")
            elif isinstance(v, float):
                print(f"  {k:<28} {v:>12.2f}")
            else:
                print(f"  {k:<28} {v}")

        # Trades cerrados
        print(f"\n  --- Trades cerrados ({len(closed)}) ---")
        if not closed.empty:
            print(_fmt_trades(closed).to_string(index=True))
        else:
            print("  Ninguno.")

        # Posiciones abiertas
        open_pnl = open_df["PnL"].sum() if not open_df.empty else 0.0
        open_pnl_map[ticker] = round(open_pnl, 2)
        print(f"\n  --- Posiciones abiertas ({len(open_df)}) ---")
        if not open_df.empty:
            print(_fmt_trades(open_df).to_string(index=False))
            print(f"\n  PnL no realizado:            ${open_pnl:>12,.2f}")
        else:
            print("  Ninguna.")

    if rows:
        df = pd.DataFrame(rows).set_index("Ticker")
        print("\n=== RESUMEN ===")
        summary_df = df[["Return [%]", "Buy & Hold Return [%]", "Sharpe Ratio",
                          "Max. Drawdown [%]", "# Trades", "Win Rate [%]"]].round(2).copy()
        summary_df["Open PnL ($)"] = pd.Series(open_pnl_map).round(2)
        print(summary_df)


if __name__ == "__main__":
    main()
