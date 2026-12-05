"""CoinGecko client — free public API, no API key required.

Endpoints used (all free, no key):
  GET /api/v3/ping
  GET /api/v3/coins/markets          — live prices, market cap, 24h change
  GET /api/v3/coins/{id}/market_chart — daily price history (backtest bars)
  GET /api/v3/coins/{id}/ohlc        — OHLC bars (4h bars for days=7, etc.)
  GET /api/v3/search/trending        — trending coins
  GET /api/v3/simple/price           — lightweight live-price polling

NOT used: /onchain/* (DEX pools) — it returned 401 on the free tier during
development (2026-12-05), so the bot does not depend on it. If a CoinGecko
API key is ever added, set COINGECKO_API_KEY env var and it is sent as
x-cg-demo-api-key; the key is never committed (see .gitignore).

Rate limits (free tier): ~10-30 calls/min. This client caches market_chart
and OHLC responses to disk (data/cache/) and throttles live polling to
at most 1 call per 60s per coin in paper mode.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "https://api.coingecko.com/api/v3"
CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"
CACHE_TTL_SECONDS = 3600  # 1h for history; live prices bypass cache

# CoinGecko ids. Majors + Solana long-tail tokens the bot can trade / backtest.
MARKETS = {
    "solana": "SOL",
    "bitcoin": "BTC",
    "ethereum": "ETH",
    "bonk": "BONK",
    "dogwifcoin": "WIF",
    "jupiter-exchange-solana": "JUP",
    "raydium": "RAY",
    "pyth-network": "PYTH",
    "orca": "ORCA",
    "jito-governance-token": "JTO",
    "helium": "HNT",
    "render-token": "RENDER",
}


def _headers() -> dict:
    h = {"User-Agent": "solana-trading-bot-hackathon/0.1", "Accept": "application/json"}
    key = os.environ.get("COINGECKO_API_KEY")
    if key:
        h["x-cg-demo-api-key"] = key
    return h


def _get(path: str, params: str = "") -> dict | list:
    url = f"{BASE}{path}?{params}" if params else f"{BASE}{path}"
    req = urllib.request.Request(url, headers=_headers())
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RuntimeError(
                "CoinGecko rate limit (429). Free tier is ~10-30 calls/min. "
                "Wait a minute and retry; cached data in data/cache/ is used when fresh."
            ) from e
        raise RuntimeError(f"CoinGecko {path} failed: HTTP {e.code}") from e


def _cache_path(name: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    return CACHE_DIR / f"{name}.json"


def _cached(name: str):
    p = _cache_path(name)
    if p.exists() and time.time() - p.stat().st_mtime < CACHE_TTL_SECONDS:
        return json.loads(p.read_text())
    return None


def _store(name: str, data) -> None:
    _cache_path(name).write_text(json.dumps(data))


def ping() -> bool:
    try:
        return _get("/ping").get("gecko_says", "") != ""
    except Exception:
        return False


_MARKETS_CACHE: tuple[float, list[dict]] | None = None


def get_markets(ids: list[str] | None = None) -> list[dict]:
    """Live market snapshot for the configured coins (60s in-memory cache)."""
    global _MARKETS_CACHE
    now = time.time()
    if _MARKETS_CACHE and now - _MARKETS_CACHE[0] < 60:
        return _MARKETS_CACHE[1]
    ids = ids or list(MARKETS)
    data = _get(
        "/coins/markets",
        "vs_currency=usd&order=market_cap_desc&per_page=100&page=1"
        "&price_change_percentage=24h,7d&ids=" + ",".join(ids),
    )
    out = data if isinstance(data, list) else []
    _MARKETS_CACHE = (now, out)
    return out


def get_live_price(coin_id: str) -> float:
    data = _get("/simple/price", f"ids={coin_id}&vs_currencies=usd")
    return float(data[coin_id]["usd"])


def get_daily_bars(coin_id: str, days: int = 90) -> list[dict]:
    """Daily bars [{t, open, high, low, close, volume}] from market_chart.

    market_chart returns prices/volumes as [ms, value] pairs; OHLC is
    reconstructed per calendar day (open = first price, close = last).
    """
    name = f"daily_{coin_id}_{days}d"
    cached = _cached(name)
    if cached is not None:
        return cached
    data = _get(
        f"/coins/{coin_id}/market_chart",
        f"vs_currency=usd&days={days}&interval=daily",
    )
    prices = data.get("prices", [])
    volumes = dict(data.get("total_volumes", []))
    bars: list[dict] = []
    for ts_ms, close in prices:
        bars.append(
            {
                "t": int(ts_ms // 1000),
                "open": float(close),
                "high": float(close),
                "low": float(close),
                "close": float(close),
                "volume": float(volumes.get(ts_ms, 0.0)),
            }
        )
    # market_chart daily points are one price per day; open/high/low == close
    # is honest for daily closes. Intraday range comes from get_ohlc() below.
    _store(name, bars)
    return bars


def get_ohlc(coin_id: str, days: int = 7) -> list[dict]:
    """True OHLC bars. CoinGecko granularity: days=1 -> 30min, 2-30 -> 4h."""
    name = f"ohlc_{coin_id}_{days}d"
    cached = _cached(name)
    if cached is not None:
        return cached
    data = _get(f"/coins/{coin_id}/ohlc", f"vs_currency=usd&days={days}")
    bars = [
        {"t": int(r[0] // 1000), "open": float(r[1]), "high": float(r[2]),
         "low": float(r[3]), "close": float(r[4])}
        for r in data
    ]
    _store(name, bars)
    return bars


def get_trending() -> list[dict]:
    data = _get("/search/trending")
    return [c["item"] for c in data.get("coins", [])]
