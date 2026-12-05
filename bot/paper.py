"""Paper-trading engine: runs the same strategy live on CoinGecko prices.

PAPER ONLY. No real orders, no wallet signing, no funds move. The engine
polls CoinGecko simple/price at most once per 60s (free-tier friendly),
re-evaluates the strategy on the latest daily bars + live price, and logs
every (simulated) fill to data/paper_state.json so the UI can show live PnL.

State is in-memory + JSON file; restarting the server resets to flat with
$10,000 paper capital unless a saved state file exists.
"""
from __future__ import annotations

import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from .backtest import run_backtest
from .coingecko import get_daily_bars, get_live_price
from .strategy import StrategyConfig

STATE_PATH = Path(__file__).resolve().parent.parent / "data" / "paper_state.json"
POLL_SECONDS = 60


@dataclass
class PaperBot:
    coin: str = "solana"
    capital: float = 10_000.0
    running: bool = False
    cfg: StrategyConfig = field(default_factory=StrategyConfig)
    cash: float = 10_000.0
    size: float = 0.0
    entry_price: float = 0.0
    entry_t: int = 0
    last_price: float = 0.0
    last_update: int = 0
    trades: list[dict] = field(default_factory=list)
    equity_curve: list[dict] = field(default_factory=list)
    log: list[str] = field(default_factory=list)
    started_at: int = 0
    _thread: threading.Thread | None = None
    _stop: threading.Event = field(default_factory=threading.Event)

    # -- lifecycle ------------------------------------------------------
    def start(self, coin: str | None = None) -> dict:
        if coin:
            self.coin = coin
        if self.running:
            return self.status()
        self.running = True
        self._stop.clear()
        self.started_at = int(time.time())
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        self._note(f"Paper bot started on {self.coin} (paper ${self.capital:,.0f})")
        return self.status()

    def stop(self) -> dict:
        self.running = False
        self._stop.set()
        self._note("Paper bot stopped (position held in paper, no real order sent)")
        self._save()
        return self.status()

    def reset(self) -> dict:
        self.stop()
        self.cash, self.size = self.capital, 0.0
        self.entry_price, self.entry_t = 0.0, 0
        self.trades, self.equity_curve, self.log = [], [], []
        self._save()
        return self.status()

    # -- core loop ------------------------------------------------------
    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                self.tick()
            except Exception as e:  # never kill the loop on one bad poll
                self._note(f"poll error (will retry): {e}")
            self._stop.wait(POLL_SECONDS)

    def tick(self) -> None:
        """One live evaluation. Paper state starts flat at $10,000 when the
        bot starts and only changes on signals that occur AFTER start —
        historical backtest trades are never imported as live trades."""
        price = get_live_price(self.coin)
        now = int(time.time())
        self.last_price, self.last_update = price, now
        bars = get_daily_bars(self.coin, days=90)
        live_bars = bars + [{
            "t": now, "open": bars[-1]["close"], "high": max(bars[-1]["close"], price),
            "low": min(bars[-1]["close"], price), "close": price, "volume": 0.0,
        }]
        result = run_backtest(live_bars, self.coin, self.cfg, self.capital)
        # Does the strategy want to be in a position at the live price?
        want_open = bool(result.trades and result.trades[-1].exit_reason == "end_of_data")
        if want_open and self.size == 0:
            # Open: risk 1% of cash, 5% stop distance -> ~20% of cash in size.
            risk_amt = self.cash * self.cfg.risk_per_trade
            stop_dist = price * self.cfg.stop_loss
            size = risk_amt / stop_dist if stop_dist else 0.0
            cost = size * price
            fee = cost * self.cfg.fee_per_side
            if cost + fee > self.cash:
                size = (self.cash * 0.95) / price
                cost, fee = size * price, size * price * self.cfg.fee_per_side
            if size > 0:
                self.size, self.entry_price, self.entry_t = size, price, now
                self.cash -= cost + fee
                self._note(f"Paper BUY {size:.4f} {self.coin} @ ${price:,.2f} (paper)")
        elif not want_open and self.size > 0:
            proceeds = self.size * price
            fee = proceeds * self.cfg.fee_per_side
            pnl = proceeds - fee - self.size * self.entry_price
            self.trades.append({
                "entry_t": self.entry_t, "exit_t": now,
                "entry_price": round(self.entry_price, 4),
                "exit_price": round(price, 4),
                "pnl": round(pnl, 2), "exit_reason": "strategy_exit",
            })
            self.cash += proceeds - fee
            self._note(f"Paper SELL {self.size:.4f} @ ${price:,.2f} PnL ${pnl:,.2f} (paper)")
            self.size, self.entry_price = 0.0, 0.0
        self.equity_curve.append({"t": now, "equity": round(self.equity(), 2)})
        self.equity_curve = self.equity_curve[-500:]
        self._save()

    # -- helpers --------------------------------------------------------
    def equity(self) -> float:
        return self.cash + self.size * self.last_price if self.last_price else self.cash

    def status(self) -> dict:
        eq = self.equity()
        return {
            "coin": self.coin, "running": self.running,
            "capital": self.capital, "cash": round(self.cash, 2),
            "size": round(self.size, 4), "entry_price": self.entry_price,
            "last_price": self.last_price, "last_update": self.last_update,
            "equity": round(eq, 2),
            "pnl": round(eq - self.capital, 2),
            "pnl_pct": round((eq / self.capital - 1) * 100, 2) if self.capital else 0.0,
            "trades": self.trades[-50:],
            "equity_curve": self.equity_curve[-200:],
            "log": self.log[-30:],
            "mode": "PAPER ONLY — no real orders, no wallet signing",
        }

    def _note(self, msg: str) -> None:
        self.log.append(f"{time.strftime('%H:%M:%S')} {msg}")
        self.log = self.log[-100:]

    def _save(self) -> None:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        STATE_PATH.write_text(json.dumps(self.status(), indent=2))
