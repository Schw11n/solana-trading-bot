# Demo Video Script — max 3:00 (Long Tail requirement; reuse for Solana)

Record the screen at http://localhost:8000 after running
`python3 -m scripts.fetch_data` (warms the cache, avoids CoinGecko 429s
mid-recording). Narrate in English. Total target: 2:30–2:50.

## Shots

| Time | Show | Say (approx.) |
|---|---|---|
| 0:00–0:20 | Terminal UI, live markets table | "This is Solana Trading Bot — a paper trading terminal and backtester for Solana-ecosystem tokens, powered by the CoinGecko API." |
| 0:20–0:55 | Click a coin → Run backtest (SOL, 90d daily) | "Every number comes from live CoinGecko data — daily bars, no look-ahead, 0.1% fees. The strategy is a volatility-gated dip-buy: it only buys when price is a standard deviation below a still-rising trend, with a stop-loss, take-profit and a volatility gate." |
| 0:55–1:20 | Equity curve + trades table; point at the numbers | "In the last 90 days SOL fell about 48% — the bot lost 0.75% by mostly staying flat. It's conservative by design: it preserves capital instead of chasing every move." |
| 1:20–1:45 | Switch to 4h bars / another coin (WIF or BTC 180d) | "Same strategy, different market — 4-hour bars give more trades, and the parameters are all adjustable." |
| 1:45–2:20 | Paper bot: Start, watch status/PnL, Stop | "Paper mode runs the same strategy on live prices, polling CoinGecko once a minute. No real orders, nothing is signed." |
| 2:20–2:45 | Wallet box: paste an address, balance appears | "Wallet is read-only — connect Phantom or paste any address to see its SOL balance via the public Solana RPC. We never ask for keys." |
| 2:45–2:55 | README / GitHub repo on screen | "Code, strategy and full results are in the public repo linked below. Next step: live perps execution." |

## Don'ts

- Don't claim live trading, profits, or guaranteed returns — everything is paper.
- Don't show any API key, seed phrase or wallet secret on screen.
- Don't exceed 3:00 — Superteam rejects longer videos.
