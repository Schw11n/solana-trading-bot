# Solana Trading Bot — Paper Trading Terminal + Backtester

A volatility-gated trend + mean-reversion trading bot for Solana-ecosystem
tokens, with a live CoinGecko-powered backtester and a paper-trading mode.
Built 1–8 Dec 2026 for two hackathons from one codebase:

- **Solana Perps and Prediction Markets Hackathon** — submissions close
  **Tue 8 Dec 2026, 4:00pm ET** (9 Dec 05:00 Beijing), judging through 15 Dec.
  $50,000 main track, 1st $9,900. Submit at hackathons.solana.com.
- **CoinGecko Long Tail Hackathon, Trading & Financial Markets track**
  (Superteam Earn) — submissions close **15 Dec 2026, 23:59 UTC**,
  results 22 Dec. 1st $3,000 USDC + 1-year CoinGecko API Lite plan.

> **Paper mode only.** This bot never places a real order, never signs a
> transaction, never holds funds or keys. It is an educational demo, not
> financial advice. Past backtest results do not predict future returns.

## What it does

- **Live markets** — CoinGecko prices, 24h/7d change and market cap for
  SOL, BTC, ETH and Solana long-tail tokens (BONK, WIF, JUP, RAY, PYTH,
  ORCA, JTO, HNT, RENDER).
- **Backtester** — daily bars (30/90/180/365d) or 4-hour bars (30d) from
  CoinGecko, with equity curve, Sharpe / Sortino, max drawdown, win rate,
  profit factor and a per-trade log. No look-ahead, 0.10% fee per side.
- **Paper bot** — runs the same strategy on live CoinGecko prices (polls
  once/min, free-tier friendly), with start/stop, live PnL, trades and log.
- **Read-only wallet** — connect Phantom if installed, or paste any Solana
  address; SOL balance is read via the public Solana RPC `getBalance`.
  Nothing is signed, no wallet is created.

## The strategy (readable in 30 seconds)

Long-only dip-buy, in `bot/strategy.py`:

1. **Trend filter** — the 20-bar SMA must still be rising over the last
   5 bars (a dip inside an uptrend, not a falling knife).
2. **Mean-reversion entry** — enter long when price is >1σ below that
   rising SMA (z-score < −1.0).
3. **Volatility gate** — if annualised 14-bar vol >200%, no new trades;
   above 120% position size is halved.
4. **Exits** — +8% take-profit, −5% stop-loss, or trend break (SMA slope
   turns negative), whichever comes first.
5. **Risk** — 1% of equity risked per trade; max-drawdown guard pauses new
   trades after a 10% equity drawdown.

## Example results (measured 5 Dec 2026, live CoinGecko data)

Re-run any time — numbers move with the market:

| Run | Trades | Return | Win rate | Max DD | Sharpe |
|---|---|---|---|---|---|
| SOL, 90d daily | 1 | −0.75% | 0% | 1.04% | −1.41 |
| BTC, 180d daily | 3 | +0.53% | 66.7% | 0.48% | +1.07 |
| SOL, 30d 4h bars | 4 | −2.27% | 25% | 2.27% | −1.93 |
| WIF, 90d daily | 1 | +1.59% | 100% | 0.09% | +2.65 |

Honest read: this is a **conservative** bot — it trades rarely and stays
flat in downtrends. In the same 90d window SOL buy-and-hold fell
~48% ($106.49 → $54.92); the bot lost 0.75% by mostly staying out.
It preserves capital; it is not a money printer. Sharpe on mostly-flat
equity is noisy and is reported as-is, not cherry-picked.

## How to run

```bash
cd solana-trading-bot
python3 --version          # 3.11+; standard library only, no pip install
python3 -m scripts.fetch_data            # warm the cache (avoids rate limits in demos)
python3 -m scripts.run_backtest --coin solana --days 90
python3 -m scripts.run_backtest --coin solana --days 30 --timeframe 4h
python3 -m scripts.run_backtest --coin bitcoin --days 180 --json
python3 server.py                        # open http://localhost:8000
```

CoinGecko free tier needs **no API key**. If you have a demo key, set
`COINGECKO_API_KEY` as an env var — never commit it (see `.gitignore`).
Free-tier rate limit is ~10–30 calls/min; history is cached to
`data/cache/` for 1h and the UI polls markets at most once/min.

## How it uses CoinGecko (core data) and Solana

- **CoinGecko API** — `/coins/markets` (live prices),
  `/coins/{id}/market_chart` (daily bars), `/coins/{id}/ohlc` (4h bars),
  `/simple/price` (paper-bot polling), `/search/trending`.
  Note: `/onchain/*` (DEX pools) returned **401 on the free tier** during
  development, so the bot deliberately does not depend on it.
- **Solana** — read-only wallet connect (Phantom `window.solana`) or pasted
  address, balance via public mainnet RPC `getBalance`. No program is
  deployed in this MVP; the strategy trades Solana-ecosystem spot tokens
  in paper mode. Perps execution (e.g. via a perp venue API) is the
  documented next step — see "Limitations".

## Project structure

```
server.py                 stdlib HTTP server + JSON API (no framework)
bot/
  coingecko.py            free-tier client + disk cache + rate-limit handling
  strategy.py             the rules (SMA trend, z-score entry, vol gate, risk)
  backtest.py             no-look-ahead engine + Sharpe/Sortino/max-DD
  paper.py                live paper-trading loop (1 poll/min, JSON state)
web/
  index.html / app.js / styles.css   terminal UI, vanilla JS, no build step
scripts/
  run_backtest.py         CLI backtest (text or --json)
  fetch_data.py           warm the cache before a demo / video recording
data/cache/               CoinGecko responses (git-ignored)
SUBMISSION_CHECKLIST.md   per-hackathon steps, deadlines, what's still missing
VIDEO_SCRIPT.md           3-minute demo video outline (Long Tail requirement)
```

## Limitations & next steps

- Spot paper-trading only; no live perps execution yet (needs a venue API
  key + a funded account — deliberately out of scope for this MVP).
- Daily bars from `market_chart` are one close per day (open/high/low =
  close); true intraday range comes from the 4h OHLC endpoint.
- Backtests are single-asset, long-only, daily/4h resolution.
- Next: perp venue integration, on-chain DEX pools (needs CoinGecko Pro
  key), multi-asset portfolio mode, deployed Solana program for on-chain
  paper positions.

## License

MIT. Built Dec 2026. Not financial advice.
