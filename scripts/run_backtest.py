"""CLI backtest: python3 -m scripts.run_backtest --coin solana --days 90

Prints honest metrics computed from live CoinGecko data. Nothing is
hard-coded: re-run any time and the numbers change with the market.
"""
from __future__ import annotations

import argparse
import json

from bot.backtest import run_backtest
from bot.coingecko import MARKETS, get_daily_bars, get_ohlc
from bot.strategy import StrategyConfig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coin", default="solana", choices=list(MARKETS))
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--timeframe", default="daily", choices=["daily", "4h"],
                    help="daily: market_chart daily bars; 4h: OHLC 4h bars (days<=30)")
    ap.add_argument("--capital", type=float, default=10_000)
    ap.add_argument("--entry-z", type=float, default=-1.0)
    ap.add_argument("--take-profit", type=float, default=0.08)
    ap.add_argument("--stop-loss", type=float, default=0.05)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.timeframe == "4h":
        bars = get_ohlc(args.coin, days=min(args.days, 30))
        label = f"{args.days}d 4h bars"
    else:
        bars = get_daily_bars(args.coin, days=args.days)
        label = f"{args.days}d daily bars"
    cfg = StrategyConfig(entry_z=args.entry_z, take_profit=args.take_profit,
                         stop_loss=args.stop_loss)
    res = run_backtest(bars, args.coin, cfg, args.capital)
    if args.json:
        print(json.dumps(res.to_dict(), indent=2))
        return
    print(f"Coin:            {args.coin}  ({label}, {res.bars} bars)")
    print(f"Initial capital: ${res.initial_capital:,.2f}")
    print(f"Final equity:    ${res.final_equity:,.2f}")
    print(f"Total return:    {res.total_return_pct:+.2f}%")
    print(f"Sharpe:          {res.sharpe:.3f}   Sortino: {res.sortino:.3f}")
    print(f"Max drawdown:    {res.max_drawdown_pct:.2f}%")
    print(f"Trades:          {len(res.trades)}   Win rate: {res.win_rate_pct:.1f}%")
    print(f"Profit factor:   {res.profit_factor:.3f}")
    for t in res.trades:
        print(f"  {t.exit_reason:20s} ${t.entry_price:>10.2f} -> "
              f"${t.exit_price:>10.2f}  PnL ${t.pnl:>9.2f}")


if __name__ == "__main__":
    main()
