"""Backtester: runs the strategy over historical bars, returns honest metrics.

No look-ahead: every signal at bar i uses only bars <= i.
No fabricated data: bars come from CoinGecko (bot/coingecko.py) or from a
CSV the user supplies. If the API is down, the backtester fails loudly
instead of inventing prices.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .strategy import StrategyConfig, annualised_vol, rolling_std, sma, zscore


@dataclass
class Trade:
    entry_t: int
    exit_t: int
    entry_price: float
    exit_price: float
    size: float          # units of coin
    pnl: float           # USD, net of fees
    pnl_pct: float
    exit_reason: str


@dataclass
class BacktestResult:
    coin: str
    bars: int
    initial_capital: float
    final_equity: float
    total_return_pct: float
    sharpe: float
    sortino: float
    max_drawdown_pct: float
    win_rate_pct: float
    trades: list[Trade] = field(default_factory=list)
    equity_curve: list[dict] = field(default_factory=list)  # [{t, equity}]
    profit_factor: float = 0.0

    def to_dict(self) -> dict:
        return {
            "coin": self.coin,
            "bars": self.bars,
            "initial_capital": self.initial_capital,
            "final_equity": round(self.final_equity, 2),
            "total_return_pct": round(self.total_return_pct, 2),
            "sharpe": round(self.sharpe, 3),
            "sortino": round(self.sortino, 3),
            "max_drawdown_pct": round(self.max_drawdown_pct, 2),
            "win_rate_pct": round(self.win_rate_pct, 1),
            "profit_factor": round(self.profit_factor, 3),
            "num_trades": len(self.trades),
            "trades": [
                {
                    "entry_t": t.entry_t, "exit_t": t.exit_t,
                    "entry_price": round(t.entry_price, 4),
                    "exit_price": round(t.exit_price, 4),
                    "size": round(t.size, 4), "pnl": round(t.pnl, 2),
                    "pnl_pct": round(t.pnl_pct * 100, 2),
                    "exit_reason": t.exit_reason,
                }
                for t in self.trades
            ],
            "equity_curve": self.equity_curve,
        }


def _sharpe_sortino(equity_returns: list[float]) -> tuple[float, float]:
    if len(equity_returns) < 2:
        return 0.0, 0.0
    m = sum(equity_returns) / len(equity_returns)
    var = sum((r - m) ** 2 for r in equity_returns) / len(equity_returns)
    sd = math.sqrt(var)
    sharpe = (m / sd * math.sqrt(365)) if sd else 0.0
    downside = [r for r in equity_returns if r < 0]
    if downside:
        dvar = sum(r * r for r in downside) / len(equity_returns)
        dsd = math.sqrt(dvar)
        sortino = (m / dsd * math.sqrt(365)) if dsd else 0.0
    else:
        sortino = sharpe if m > 0 else 0.0
    return sharpe, sortino


def run_backtest(
    bars: list[dict], coin: str, cfg: StrategyConfig | None = None,
    initial_capital: float = 10_000.0,
) -> BacktestResult:
    cfg = cfg or StrategyConfig()
    closes = [b["close"] for b in bars]
    sma20 = sma(closes, cfg.sma_period)
    sd20 = rolling_std(closes, cfg.sma_period)
    rets = [0.0] + [
        closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))
    ]
    vols = annualised_vol(rets)

    equity = initial_capital
    peak = equity
    max_dd = 0.0
    position = None  # dict(entry_price, size, entry_t, cost_basis)
    trades: list[Trade] = []
    curve: list[dict] = []
    eq_rets: list[float] = []
    prev_equity = equity
    guard_on = False

    for i, bar in enumerate(bars):
        close = bar["close"]
        # mark-to-market
        if position is not None:
            equity = position["cash"] + position["size"] * close
        if equity > peak:
            peak = equity
        dd = (peak - equity) / peak if peak else 0.0
        max_dd = max(max_dd, dd)
        guard_on = dd >= cfg.max_drawdown_guard

        # equity return for Sharpe/Sortino (daily, on closed equity)
        eq_rets.append(equity / prev_equity - 1 if prev_equity else 0.0)
        prev_equity = equity
        curve.append({"t": bar["t"], "equity": round(equity, 2)})

        if sma20[i] is None:
            continue
        z = zscore(close, sma20[i], sd20[i])
        vol = vols[i]
        if z is None:
            continue

        if position is None:
            if guard_on:
                continue
            if vol is not None and vol > cfg.hard_vol:
                continue  # volatility gate: no new trades
            # Trend = SMA20 still rising over the last 5 bars.
            trend_up = i >= 5 and sma20[i - 5] is not None and sma20[i] > sma20[i - 5]
            if trend_up and z < cfg.entry_z:
                # position sizing: risk 1% of equity, stop distance = SL
                risk_amt = equity * cfg.risk_per_trade
                stop_dist = close * cfg.stop_loss
                size = risk_amt / stop_dist if stop_dist else 0.0
                cost = size * close
                fee = cost * cfg.fee_per_side
                if cost + fee > equity:
                    size = (equity * 0.95) / close  # never over-leverage
                    cost = size * close
                    fee = cost * cfg.fee_per_side
                if size <= 0:
                    continue
                position = {
                    "entry_price": close, "size": size,
                    "entry_t": bar["t"], "cash": equity - cost - fee,
                    "entry_fee": fee,
                }
        else:
            entry = position["entry_price"]
            ret = close / entry - 1
            reason = None
            if ret >= cfg.take_profit:
                reason = "take_profit"
            elif ret <= -cfg.stop_loss:
                reason = "stop_loss"
            elif i >= 5 and sma20[i - 5] is not None and sma20[i] < sma20[i - 5]:
                reason = "trend_break"
            elif z > cfg.exit_z:
                reason = "mean_reversion_exit"
            if reason is not None:
                proceeds = position["size"] * close
                fee = proceeds * cfg.fee_per_side
                pnl = proceeds - fee - (position["size"] * entry) - position["entry_fee"]
                equity = position["cash"] + proceeds - fee
                trades.append(Trade(
                    entry_t=position["entry_t"], exit_t=bar["t"],
                    entry_price=entry, exit_price=close,
                    size=position["size"], pnl=pnl,
                    pnl_pct=pnl / (position["size"] * entry) if entry else 0.0,
                    exit_reason=reason,
                ))
                position = None

    # close any open position at the last bar (marked, not hidden)
    if position is not None:
        close = closes[-1]
        proceeds = position["size"] * close
        fee = proceeds * cfg.fee_per_side
        pnl = proceeds - fee - (position["size"] * position["entry_price"]) - position["entry_fee"]
        equity = position["cash"] + proceeds - fee
        trades.append(Trade(
            entry_t=position["entry_t"], exit_t=bars[-1]["t"],
            entry_price=position["entry_price"], exit_price=close,
            size=position["size"], pnl=pnl,
            pnl_pct=pnl / (position["size"] * position["entry_price"]),
            exit_reason="end_of_data",
        ))

    sharpe, sortino = _sharpe_sortino(eq_rets[1:])
    wins = [t for t in trades if t.pnl > 0]
    gross_win = sum(t.pnl for t in wins)
    gross_loss = -sum(t.pnl for t in trades if t.pnl <= 0)
    profit_factor = (gross_win / gross_loss) if gross_loss else (float("inf") if gross_win else 0.0)
    return BacktestResult(
        coin=coin, bars=len(bars), initial_capital=initial_capital,
        final_equity=equity,
        total_return_pct=(equity / initial_capital - 1) * 100,
        sharpe=sharpe, sortino=sortino,
        max_drawdown_pct=max_dd * 100,
        win_rate_pct=(len(wins) / len(trades) * 100) if trades else 0.0,
        trades=trades, equity_curve=curve,
        profit_factor=profit_factor if profit_factor != float("inf") else 0.0,
    )
