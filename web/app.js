// Solana Trading Bot — demo UI. Vanilla JS, no build step.
// Wallet use is READ-ONLY: Phantom connect (if installed) or a pasted
// address, balance via public Solana RPC getBalance. Nothing is signed.
const COINS = [
  ["solana", "SOL"], ["bitcoin", "BTC"], ["ethereum", "ETH"], ["bonk", "BONK"],
  ["dogwifcoin", "WIF"], ["jupiter-exchange-solana", "JUP"], ["raydium", "RAY"],
  ["pyth-network", "PYTH"], ["orca", "ORCA"], ["jito-governance-token", "JTO"],
  ["helium", "HNT"], ["render-token", "RENDER"],
];
const $ = (id) => document.getElementById(id);
const fmt = (n, d = 2) => n == null ? "—" : Number(n).toLocaleString("en-US",
  { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (n) => n == null ? "—" : `${n > 0 ? "+" : ""}${fmt(n, 2)}%`;

function fillCoins() {
  for (const [id, sym] of COINS) {
    for (const sel of [$("btCoin"), $("paperCoin")]) {
      const o = document.createElement("option");
      o.value = id; o.textContent = `${sym} (${id})`;
      sel.appendChild(o);
    }
  }
}

async function loadMarkets() {
  try {
    const r = await fetch("/api/markets");
    const { markets } = await r.json();
    const tb = document.querySelector("#marketsTable tbody");
    tb.innerHTML = "";
    for (const m of markets) {
      const tr = document.createElement("tr");
      const c24 = m.price_change_percentage_24h, c7 = m.price_change_percentage_7d_in_currency;
      tr.innerHTML = `<td><b>${m.symbol.toUpperCase()}</b> <span class="muted">${m.name}</span></td>
        <td>$${fmt(m.current_price, m.current_price < 1 ? 4 : 2)}</td>
        <td class="${c24 >= 0 ? "up" : "down"}">${pct(c24)}</td>
        <td class="${c7 >= 0 ? "up" : "down"}">${pct(c7)}</td>
        <td>$${fmt(m.market_cap, 0)}</td>
        <td><button data-coin="${m.id}" data-sym="${m.symbol}">Backtest</button></td>`;
      tb.appendChild(tr);
    }
    tb.querySelectorAll("button[data-coin]").forEach((b) => b.onclick = () => {
      $("btCoin").value = b.dataset.coin;
      runBacktest();
      document.querySelector("#btSummary").scrollIntoView({ behavior: "smooth" });
    });
    $("health").textContent = `CoinGecko live · ${markets.length} coins · updated ${new Date().toLocaleTimeString()}`;
  } catch (e) {
    $("health").textContent = `CoinGecko unreachable: ${e.message} — backtests use cached data if available.`;
  }
}

function drawChart(curve) {
  const cv = $("equityChart"), ctx = cv.getContext("2d");
  ctx.clearRect(0, 0, cv.width, cv.height);
  if (!curve || curve.length < 2) {
    ctx.fillStyle = "#9aa3b2"; ctx.font = "14px system-ui";
    ctx.fillText("Run a backtest to see the equity curve.", 16, 30);
    return;
  }
  const vals = curve.map((p) => p.equity);
  const min = Math.min(...vals), max = Math.max(...vals);
  const pad = (max - min) * 0.1 || 1;
  const X = (i) => 10 + (i / (curve.length - 1)) * (cv.width - 20);
  const Y = (v) => 10 + (1 - (v - min + pad) / (max - min + 2 * pad)) * (cv.height - 20);
  ctx.strokeStyle = "#14f195"; ctx.lineWidth = 2; ctx.beginPath();
  curve.forEach((p, i) => (i ? ctx.lineTo(X(i), Y(p.equity)) : ctx.moveTo(X(i), Y(p.equity))));
  ctx.stroke();
  ctx.fillStyle = "#9aa3b2"; ctx.font = "12px system-ui";
  ctx.fillText(`Equity: $${fmt(min, 0)} – $${fmt(max, 0)}`, 12, 18);
}

async function runBacktest() {
  const coin = $("btCoin").value, days = $("btDays").value, tf = $("btTf").value;
  const capital = $("btCapital").value;
  $("btSummary").innerHTML = "Running backtest on live CoinGecko data…";
  try {
    const r = await fetch(`/api/backtest?coin=${coin}&days=${days}&timeframe=${tf}&capital=${capital}`);
    const d = await r.json();
    if (d.error) throw new Error(d.error);
    const cls = (v) => (v >= 0 ? "up" : "down");
    $("btSummary").innerHTML = [
      ["Final equity", `$${fmt(d.final_equity)}`, ""],
      ["Total return", `${d.total_return_pct > 0 ? "+" : ""}${d.total_return_pct}%`, cls(d.total_return_pct)],
      ["Sharpe", d.sharpe, ""], ["Sortino", d.sortino, ""],
      ["Max drawdown", `${d.max_drawdown_pct}%`, ""],
      ["Trades", d.num_trades, ""], ["Win rate", `${d.win_rate_pct}%`, ""],
      ["Profit factor", d.profit_factor, ""],
    ].map(([k, v, c]) => `<div class="metric"><span>${k}</span><b class="${c}">${v}</b></div>`).join("");
    drawChart(d.equity_curve);
    $("btTrades").innerHTML = d.trades.length
      ? `<table><thead><tr><th>Exit reason</th><th>Entry</th><th>Exit</th><th>PnL</th></tr></thead><tbody>${
          d.trades.map((t) => `<tr><td>${t.exit_reason}</td><td>$${fmt(t.entry_price, 4)}</td>
            <td>$${fmt(t.exit_price, 4)}</td><td class="${t.pnl >= 0 ? "up" : "down"}">$${fmt(t.pnl)}</td></tr>`).join("")
        }</tbody></table>`
      : `<p class="muted">No trades in this window — the bot stayed flat (often the right call in a downtrend). Try 180d / 365d or the 4h bars.</p>`;
  } catch (e) {
    $("btSummary").innerHTML = `<span class="down">Backtest failed: ${e.message}</span>`;
  }
}

async function paperStatus() {
  try {
    const d = await (await fetch("/api/paper/status")).json();
    $("paperState").textContent = d.running ? `● RUNNING on ${d.coin.toUpperCase()}` : "○ stopped";
    $("paperSummary").innerHTML = [
      ["Equity", `$${fmt(d.equity)}`, ""], ["PnL", `$${fmt(d.pnl)} (${d.pnl_pct}%)`, d.pnl >= 0 ? "up" : "down"],
      ["Position", d.size ? `${d.size} @ $${fmt(d.entry_price, 2)}` : "flat", ""],
      ["Last price", d.last_price ? `$${fmt(d.last_price, 2)}` : "—", ""],
    ].map(([k, v, c]) => `<div class="metric"><span>${k}</span><b class="${c}">${v}</b></div>`).join("");
    $("paperTrades").innerHTML = d.trades.length
      ? `<table><thead><tr><th>Exit reason</th><th>Entry</th><th>Exit</th><th>PnL</th></tr></thead><tbody>${
          d.trades.map((t) => `<tr><td>${t.exit_reason}</td><td>$${fmt(t.entry_price, 4)}</td>
            <td>$${fmt(t.exit_price, 4)}</td><td class="${t.pnl >= 0 ? "up" : "down"}">$${fmt(t.pnl)}</td></tr>`).join("")
        }</tbody></table>`
      : "No paper trades closed yet.";
    $("paperLog").textContent = (d.log || []).join("\n") || "(empty)";
  } catch (e) { /* server may be down; leave UI as-is */ }
}

async function paperAction(path, body) {
  await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}) });
  paperStatus();
}

// --- read-only wallet -------------------------------------------------------
async function lookupAddress(addr) {
  $("balanceLine").textContent = "Reading balance from public Solana RPC…";
  try {
    const r = await fetch("https://api.mainnet-beta.solana.com", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "getBalance",
        params: [addr.trim()] }),
    });
    const d = await r.json();
    if (d.error) throw new Error(d.error.message);
    const sol = d.result.value / 1e9;
    $("balanceLine").textContent = `Balance: ${sol.toLocaleString()} SOL (read-only lookup)`;
    $("walletStatus").textContent = `Viewing ${addr.trim().slice(0, 6)}…${addr.trim().slice(-4)} (read-only)`;
  } catch (e) {
    $("balanceLine").textContent = `RPC lookup failed: ${e.message}. Address is still usable as a label only.`;
  }
}

$("connectBtn").onclick = async () => {
  const sol = window.solana;
  if (!sol || !sol.isPhantom) {
    alert("Phantom not detected in this browser. You can paste any Solana address instead — lookup is read-only.");
    return;
  }
  try {
    const resp = await sol.connect({ onlyIfTrusted: false });
    lookupAddress(resp.publicKey.toString());
  } catch (e) {
    $("balanceLine").textContent = `Wallet connect cancelled/failed: ${e.message}`;
  }
};
$("addrBtn").onclick = () => {
  const a = $("addrInput").value.trim();
  if (a) lookupAddress(a);
};

$("refreshMarkets").onclick = loadMarkets;
$("runBt").onclick = runBacktest;
$("paperStart").onclick = () => paperAction("/api/paper/start", { coin: $("paperCoin").value });
$("paperStop").onclick = () => paperAction("/api/paper/stop");
$("paperReset").onclick = () => paperAction("/api/paper/reset");

fillCoins();
loadMarkets();
runBacktest();
paperStatus();
setInterval(loadMarkets, 60000);
setInterval(paperStatus, 15000);
