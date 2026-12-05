"""Fetch + cache CoinGecko data: python3 -m scripts.fetch_data [--coin solana]

Warms data/cache/ so the demo UI works even if CoinGecko rate-limits
during a live demo. Run this before recording the demo video.
"""
from __future__ import annotations

import argparse

from bot.coingecko import MARKETS, get_daily_bars, get_markets, get_ohlc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--coin", default="solana", choices=list(MARKETS))
    args = ap.parse_args()
    print("markets:", len(get_markets()), "coins")
    for days in (30, 90, 180):
        bars = get_daily_bars(args.coin, days=days)
        print(f"{args.coin} daily {days}d: {len(bars)} bars, "
              f"last close ${bars[-1]['close']:,.2f}")
    ohlc = get_ohlc(args.coin, days=7)
    print(f"{args.coin} OHLC 7d: {len(ohlc)} bars")


if __name__ == "__main__":
    main()
