"""Solana Trading Bot — demo server. Python standard library only.

Run:  python3 server.py        (then open http://localhost:8000)
No pip install needed. No API key needed (CoinGecko free tier).

Endpoints:
  GET  /                  -> web UI
  GET  /api/health        -> {ok, coingecko_up}
  GET  /api/markets       -> live CoinGecko market snapshot
  GET  /api/ohlc?coin=solana&days=7
  GET  /api/backtest?coin=solana&days=90&capital=10000
  POST /api/paper/start   {coin}   -> start paper bot
  POST /api/paper/stop    -> stop paper bot
  POST /api/paper/reset   -> reset paper bot to $10,000 flat
  GET  /api/paper/status  -> paper bot status, PnL, trades
"""
from __future__ import annotations

import json
import urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bot.backtest import run_backtest
from bot.coingecko import MARKETS, get_daily_bars, get_markets, get_ohlc, ping
from bot.paper import PaperBot
from bot.strategy import StrategyConfig

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
PAPER = PaperBot()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(WEB), **kw)

    def log_message(self, *a):  # keep console quiet
        pass

    def _json(self, obj, status: int = 200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _params(self):
        return dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query))

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            if path == "/api/health":
                return self._json({"ok": True, "coingecko_up": ping()})
            if path == "/api/markets":
                return self._json({"markets": get_markets()})
            if path == "/api/ohlc":
                p = self._params()
                return self._json({
                    "coin": p.get("coin", "solana"),
                    "bars": get_ohlc(p.get("coin", "solana"), int(p.get("days", 7))),
                })
            if path == "/api/backtest":
                p = self._params()
                coin = p.get("coin", "solana")
                if coin not in MARKETS:
                    return self._json({"error": f"unknown coin '{coin}'"}, 400)
                days = int(p.get("days", 90))
                capital = float(p.get("capital", 10_000))
                if p.get("timeframe") == "4h":
                    bars = get_ohlc(coin, min(days, 30))
                else:
                    bars = get_daily_bars(coin, days=days)
                cfg = StrategyConfig(
                    entry_z=float(p.get("entry_z", -1.0)),
                    take_profit=float(p.get("take_profit", 0.08)),
                    stop_loss=float(p.get("stop_loss", 0.05)),
                )
                return self._json(run_backtest(bars, coin, cfg, capital).to_dict())
            if path == "/api/paper/status":
                return self._json(PAPER.status())
            return super().do_GET()
        except Exception as e:
            return self._json({"error": str(e)}, 500)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        try:
            length = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(length) or b"{}")
            if path == "/api/paper/start":
                return self._json(PAPER.start(body.get("coin")))
            if path == "/api/paper/stop":
                return self._json(PAPER.stop())
            if path == "/api/paper/reset":
                return self._json(PAPER.reset())
            return self._json({"error": "unknown endpoint"}, 404)
        except Exception as e:
            return self._json({"error": str(e)}, 500)


if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f"Solana Trading Bot demo at http://localhost:{port}")
    print("Paper mode only. No real orders. CoinGecko free API, no key needed.")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
