# Submission Checklist — both hackathons, one codebase

Today is **Sat 6 Dec 2026** (Beijing). Solana deadline is in ~3 days — do
that one first; Long Tail reuses the same repo + video.

## 0. Done already (in this repo)

- [x] Working backtester on live CoinGecko data (daily + 4h bars)
- [x] Paper-trading bot (start/stop, live PnL, trade log)
- [x] Web UI: live markets, backtest + equity curve, paper bot, read-only wallet
- [x] README with strategy, real measured results, run instructions
- [x] No API keys committed; `.gitignore` covers `data/`, `.env`, keys
- [x] `scripts/fetch_data.py` to warm the cache before recording

## 1. Solana Perps and Prediction Markets Hackathon — deadline Tue 8 Dec 2026 16:00 ET (Wed 9 Dec 05:00 Beijing)

Submit at **hackathons.solana.com**. Needs: register, then Submit Project
with at least one link — GitHub repo, live demo, or video. One submission
per team; work must be built during the hackathon (1–8 Dec).

- [ ] **USER:** create a GitHub repo (public) and push this folder
  ```bash
  cd ~/workspace/competitions/solana-trading-bot
  git init && git add . && git commit -m "Solana trading bot MVP — paper trading terminal + backtester"
  git remote add origin <your-repo-url> && git push -u origin main
  ```
  Double-check no key is committed: `git log --all -p | grep -i -E "api[_-]?key|secret"` should print nothing.
- [ ] **USER:** register / sign in on hackathons.solana.com (needs a wallet or email — user does this step).
- [ ] Submit Project: paste the GitHub URL. Add the demo video URL too if recorded (see §3).
- [ ] In the submission description, use this one-liner: "Paper trading terminal + backtester for Solana perps/prediction markets: volatility-gated trend + mean-reversion bot on live CoinGecko data, with read-only Solana wallet, live PnL and risk limits. Paper mode only."
- [ ] Judging runs through 15 Dec — no action needed after submitting, but keep the repo public.

## 2. CoinGecko Long Tail — Trading & Financial Markets track (Superteam Earn) — deadline 15 Dec 2026 23:59 UTC, results 22 Dec

Submit on **Superteam Earn** (superteam.fun/earn). Requirements specific to
this track: public GitHub repo, **demo video max 3 min**, project name,
role of CoinGecko API, how it uses Solana, team names on X.

- [ ] Same GitHub repo as §1 (public). No second repo needed.
- [ ] Record the demo video (script in `VIDEO_SCRIPT.md`, max 3:00). Upload to YouTube / Loom (unlisted is fine) and paste the link.
- [ ] Submission fields to fill in:
  - **Project name:** Solana Trading Bot — Paper Trading Terminal
  - **Role of CoinGecko API:** core market data — live prices (`/coins/markets`), daily bars (`/coins/{id}/market_chart`), 4h OHLC (`/coins/{id}/ohlc`), live polling (`/simple/price`). Free tier, no key. The backtester and paper bot cannot run without it.
  - **How it uses Solana:** read-only wallet connect (Phantom `window.solana`) or pasted address; SOL balance via public mainnet RPC `getBalance`; strategy covers Solana-ecosystem tokens (SOL, BONK, WIF, JUP, RAY, PYTH, ORCA, JTO, HNT, RENDER). No program deployed in the MVP; perps execution is the stated next step.
  - **Team:** add your name + X handle (USER fills in).
- [ ] Sanity-check the video: shows the UI running on real data, the backtest numbers, and the paper bot starting/stopping. No fake live trading claims anywhere.

## 3. Still missing (needs the USER — the agent cannot do these)

| Item | Who | Why the agent can't |
|---|---|---|
| GitHub account + push | USER | needs your account |
| Register on hackathons.solana.com | USER | needs your sign-in / wallet |
| Register/submit on Superteam Earn | USER | needs your account |
| Demo video (≤3 min) | USER (agent wrote the script) | needs a screen recording with your voice/narration |
| Solana wallet for registration | USER | never create/share keys via an agent |
| Team names on X | USER | your handles |

## 4. Before you hit submit (5-minute check)

- [ ] `python3 -m scripts.run_backtest --coin solana --days 90` runs clean
- [ ] `python3 server.py` → http://localhost:8000 loads, markets table fills
- [ ] `python3 -m scripts.fetch_data` run once (warms cache, avoids 429s in the video)
- [ ] README numbers match a fresh backtest run (they will drift with the market — that is expected; update the table if you re-run)
- [ ] No API key, seed phrase or private key anywhere in the repo
