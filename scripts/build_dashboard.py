"""Build the team-lead retention dashboard from the dbt marts.

Usage (from the project root, after `dbt build`):
    .venv/bin/python scripts/build_dashboard.py
Reads target/debt_review.duckdb, writes docs/retention_dashboard.html.
"""
import argparse
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "target" / "debt_review.duckdb"
OUT = ROOT / "docs" / "retention_dashboard.html"

ap = argparse.ArgumentParser()
ap.add_argument("--public", metavar="OUTPUT",
                help="write a public version with no client-level rows (totals only) to OUTPUT")
args = ap.parse_args()
if args.public:
    OUT = Path(args.public).resolve()


def rows(con, sql):
    rel = con.sql(sql)
    cols = rel.columns
    return [{k: ("" if v is None else str(v)) for k, v in zip(cols, r)} for r in rel.fetchall()]


con = duckdb.connect(str(DB), read_only=True)
data = {
    "monthly": rows(con, """
        select strftime(month_start, '%Y-%m') as month, clients_on_plan, dropouts,
               watch_1_missed, call_new_2_missed, call_followup_3plus_missed,
               case when outcome_window_complete then round(call_new_dropout_rate_3m, 3) end
                   as new_call_list_dropout_rate_3m
        from main.mart_retention_monthly
        where month_start >= add_months_start
        order by month_start""".replace("add_months_start", "date '2024-07-01'")),
    "curve": rows(con, """
        select month_on_plan, clients_at_risk, dropouts, cumulative_dropout_rate
        from main.mart_dropout_curve where month_on_plan <= 30 order by 1"""),
    # warning signs: only months whose 3-month outcome window is complete
    "signs": rows(con, """
        select case least(consecutive_missed, 3) when 0 then '0 (paid)' when 3 then '3 or more'
                    else cast(consecutive_missed as varchar) end as missed_in_a_row,
               count(*) as client_months,
               round(avg(case when drops_out_within_3m then 1 else 0 end), 3) as dropout_rate_3m
        from main.fct_client_month
        where month_start <= (select max(month_start) from main.fct_client_month) - interval 3 month
        group by least(consecutive_missed, 3), 1 order by least(consecutive_missed, 3)"""),
    "calls": [] if args.public else rows(con, """
        select client_id, consultant_id,
               case when consecutive_missed >= 3 then 'Follow-up: 3+ missed' else 'New: 2 missed' end as priority,
               consecutive_missed as missed_in_a_row, month_on_plan, amount_due as instalment,
               round(arrears, 0) as arrears, instalments_behind,
               cast(last_payment_on as varchar) as last_payment_on, reversals_last_3m
        from main.mart_call_list
        order by priority, consecutive_missed desc, arrears desc"""),
}

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Client retention: monthly check</title>
<style>
.viz-root {
  color-scheme: light;
  --surface-0: #f7f7f5; --surface-1: #ffffff; --border: #e3e3e0;
  --text-primary: #191919; --text-secondary: #666666;
  --grid: #ececec; --axis: #c8c8c8;
  --series-1: #0F4C5C; --series-2: #E36414;
  --good: #0a7d24; --bad: #c62828;
}
@media (prefers-color-scheme: dark) {
  :root:where(:not([data-theme="light"])) .viz-root {
    color-scheme: dark;
    --surface-0: #111111; --surface-1: #191919; --border: #2e2e2e;
    --text-primary: #efefef; --text-secondary: #9c9c9c;
    --grid: #2a2a2a; --axis: #444444;
    --series-1: #5fb3c4; --series-2: #f07b3a;
    --good: #3fbf5a; --bad: #ef6b6b;
  }
}
* { box-sizing: border-box; }
body { margin: 0; }
.viz-root { background: var(--surface-0); color: var(--text-primary);
  font: 15px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; min-height: 100vh;
  padding: 24px clamp(12px, 3vw, 40px) 48px; }
.wrap { max-width: 1180px; margin: 0 auto; }
h1 { font-size: 28px; font-weight: 600; margin: 0 0 4px; }
h2 { font-size: 16px; font-weight: 600; margin: 0 0 2px; }
.sub { color: var(--text-secondary); margin: 0 0 4px; }
.lede { font-size: 17px; margin: 12px 0 20px; max-width: 900px; }
.grid { display: grid; gap: 16px; }
.kpis { grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); margin-bottom: 16px; }
.two { grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); }
@media (max-width: 520px) { .two { grid-template-columns: 1fr; } }
.card { background: var(--surface-1); border: 1px solid var(--border); border-radius: 10px; padding: 18px; min-width: 0; }
.kpi .label { color: var(--text-secondary); font-size: 13px; }
.kpi .value { font-size: 34px; font-weight: 600; font-variant-numeric: tabular-nums; margin: 2px 0; }
.kpi .note { color: var(--text-secondary); font-size: 13px; }
.chart { position: relative; min-height: 240px; margin-top: 10px; }
.chart svg { display: block; width: 100%; overflow: visible; }
.chart text { fill: var(--text-secondary); font-size: 12px; }
.legend { display: flex; gap: 16px; flex-wrap: wrap; font-size: 13px; color: var(--text-secondary); margin-top: 6px; }
.legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 6px; vertical-align: -1px; }
.tip { position: absolute; pointer-events: none; background: var(--surface-1); border: 1px solid var(--border);
  box-shadow: 0 4px 14px rgba(0,0,0,.15); border-radius: 6px; padding: 8px 10px; font-size: 13px;
  white-space: nowrap; display: none; z-index: 2; }
.tip b { font-variant-numeric: tabular-nums; }
.section { margin-top: 16px; }
table { border-collapse: collapse; width: 100%; font-size: 13px; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--border); white-space: nowrap; }
th { color: var(--text-secondary); font-weight: 500; position: sticky; top: 0; background: var(--surface-1); }
td.num, th.num { text-align: right; }
.scroll { overflow: auto; max-height: 460px; margin-top: 10px; }
.pill { display: inline-block; padding: 1px 8px; border-radius: 10px; font-size: 12px; border: 1px solid var(--border); }
.pill.hi { border-color: var(--series-2); }
.pill.hi::before { content: "▲ "; color: var(--series-2); }
.pill.md::before { content: "● "; color: var(--series-1); }
.controls { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-top: 8px; }
select, input { font: inherit; padding: 4px 8px; border-radius: 6px; border: 1px solid var(--border);
  background: var(--surface-1); color: var(--text-primary); }
details { margin-top: 16px; }
summary { cursor: pointer; font-weight: 600; }
.muted { color: var(--text-secondary); }
.be td, .be th { padding: 8px; }
.foot { color: var(--text-secondary); font-size: 12px; margin-top: 24px; }
</style>
</head>
<body>
<div class="viz-root"><div class="wrap">

<h1>Client retention: monthly check</h1>
<p class="sub">Cyberdyne Debt Counselling · clients on an accepted debt-review plan · data to <span id="asof"></span> (simulated data)</p>
<p class="lede" id="lede"></p>

<div class="grid kpis">
  <div class="card kpi"><div class="label">Clients on a plan</div><div class="value" id="k-onplan"></div><div class="note" id="k-onplan-n"></div></div>
  <div class="card kpi"><div class="label">Dropped out this month</div><div class="value" id="k-drop"></div><div class="note" id="k-drop-n"></div></div>
  <div class="card kpi"><div class="label">Call list this month</div><div class="value" id="k-calls"></div><div class="note" id="k-calls-n"></div></div>
  <div class="card kpi"><div class="label">Hit rate of the call list</div><div class="value" id="k-hit"></div><div class="note" id="k-hit-n"></div></div>
</div>

<div class="grid two">
  <div class="card" id="c-calls">
    <h2>Call list size per month</h2>
    <p class="sub">Clients who have missed 2 payments in a row (new) or 3 or more (follow-up)</p>
    <div class="legend"><span><i style="background:var(--series-1)"></i>New: 2 missed in a row</span><span><i style="background:var(--series-2)"></i>Follow-up: 3+ missed in a row</span></div>
    <div class="chart" id="ch-calls"></div>
  </div>
  <div class="card" id="c-drops">
    <h2>Dropouts per month</h2>
    <p class="sub">Clients whose dropout was recorded in the month</p>
    <div class="chart" id="ch-drops"></div>
  </div>
  <div class="card" id="c-signs">
    <h2>The warning sign: missed payments in a row</h2>
    <p class="sub">Share of clients who drop out within the next 3 months, by how many payments they have missed in a row</p>
    <div class="chart" id="ch-signs" style="min-height:200px"></div>
  </div>
  <div class="card" id="c-curve">
    <h2>How soon clients drop out</h2>
    <p class="sub">Share of clients who have dropped out, by months since their plan started</p>
    <div class="chart" id="ch-curve"></div>
  </div>
</div>

<div class="card section" id="c-be">
  <h2>Does a two-person retention team pay for itself?</h2>
  <p class="sub">Finance's working assumptions: R<span id="fee"></span> a month per active client after costs; R<span id="cost"></span> a month per caller.</p>
  <p>Two callers cost <b id="teamcost"></b> a month, the same as the fees from <b id="cm"></b> client-months. How many dropouts the team must prevent depends on how long a rescued client stays:</p>
  <div class="scroll" style="max-height:none"><table class="be" id="be"><thead><tr>
    <th>If a rescued client stays another…</th><th class="num">Dropouts to prevent per month</th><th class="num">Share of the call list's expected dropouts</th></tr></thead><tbody></tbody></table></div>
  <p class="muted" id="be-note"></p>
</div>

<div class="card section" id="c-list">
  <h2>This month's call list</h2>
  <p class="sub">Clients still on a plan who missed 2 or more payments in a row in <span id="listm"></span>. Look up contact details in the CRM by client ID.</p>
  <div class="controls">
    <label>Priority <select id="f-pri"><option value="">All</option><option>Follow-up: 3+ missed</option><option>New: 2 missed</option></select></label>
    <label>Consultant <select id="f-con"><option value="">All</option></select></label>
    <span class="muted" id="f-count"></span>
  </div>
  <div class="scroll"><table id="calls"><thead><tr>
    <th>Priority</th><th>Client</th><th>Consultant</th><th class="num">Missed in a row</th><th class="num">Months on plan</th>
    <th class="num">Instalment (R)</th><th class="num">Behind (instalments)</th><th>Last payment</th><th class="num">Reversals, last 3 months</th>
  </tr></thead><tbody></tbody></table></div>
</div>

<details>
<summary>How these numbers are worked out</summary>
<ul>
<li><b>Missed payment:</b> less than half the month's instalment came in, after reversed debit orders. A double payment the month before covers the month (it was paid early).</li>
<li><b>Missed in a row:</b> consecutive missed months. A paid month resets it to zero.</li>
<li><b>Hit rate:</b> of the clients who first reached 2 missed in a row in a month, the share who dropped out within the following 3 months. It can only be measured for months at least 3 months ago.</li>
<li><b>How soon clients drop out:</b> a life table, so recent clients who haven't been on a plan long are counted only for the months we have seen.</li>
<li><b>Source:</b> dbt models <code>fct_client_month</code>, <code>mart_retention_monthly</code>, <code>mart_call_list</code>, <code>mart_dropout_curve</code>. Payments arrive in monthly files and about 2% load late, so check a client's latest payment before calling.</li>
</ul>
</details>
<p class="foot">All data is simulated (scripts/simulate_debt_review.py). Client IDs are fictional.</p>
</div></div>

<script>
const D = __DATA__;
const FEE = 400, CALLER = 25000, CALLERS = 2, WORKDAYS = 20;
const num = (v) => v === "" || v == null ? null : +v;
const fmt = (v) => v.toLocaleString("en-ZA");
const pct = (v, d = 0) => (v * 100).toFixed(d) + "%";
const mlabel = (m) => { const [y, mo] = m.split("-"); return new Date(Date.UTC(+y, +mo - 1, 1)).toLocaleString("en-GB", { month: "short", year: "numeric", timeZone: "UTC" }); };
const mshort = (m) => { const [y, mo] = m.split("-"); return new Date(Date.UTC(+y, +mo - 1, 1)).toLocaleString("en-GB", { month: "short", timeZone: "UTC" }) + (mo === "01" ? " " + y.slice(2) : ""); };
const $ = (id) => document.getElementById(id);
const set = (id, t) => { const e = $(id); if (e) e.textContent = t; };

const M = D.monthly.map((r) => ({ m: r.month, on: +r.clients_on_plan, drop: +r.dropouts, watch: +r.watch_1_missed,
  nw: +r.call_new_2_missed, fu: +r.call_followup_3plus_missed, rate: num(r.new_call_list_dropout_rate_3m) }));
const last = M[M.length - 1], prev = M[M.length - 2];
const done = M.filter((r) => r.rate != null);
const recent = done.slice(-6);
const hit = recent.reduce((a, r) => a + r.rate * r.nw, 0) / recent.reduce((a, r) => a + r.nw, 0);
const yr = M.slice(-12);
const avgNew = yr.reduce((a, r) => a + r.nw, 0) / yr.length;
const avgDrop = yr.reduce((a, r) => a + r.drop, 0) / yr.length;

// ---------- header + KPIs
set("asof", mlabel(last.m));
set("listm", mlabel(last.m));
const callsNow = last.nw + last.fu;
set("lede", `In ${mlabel(last.m)}, ${fmt(last.drop)} clients dropped out and ${fmt(callsNow)} clients are on the call list (${fmt(last.nw)} new, ${fmt(last.fu)} follow-up). Historically about ${pct(hit)} of clients on the new list drop out within 3 months if nothing changes.`);
set("k-onplan", fmt(last.on));
set("k-onplan-n", `${last.on >= prev.on ? "+" : "−"}${fmt(Math.abs(last.on - prev.on))} on ${mlabel(prev.m)}`);
set("k-drop", fmt(last.drop));
set("k-drop-n", `${mlabel(prev.m)}: ${fmt(prev.drop)} · 12-month average: ${avgDrop.toFixed(0)}`);
set("k-calls", fmt(callsNow));
set("k-calls-n", `${fmt(last.nw)} new + ${fmt(last.fu)} follow-up · about ${(callsNow / (CALLERS * WORKDAYS)).toFixed(0)} per caller per working day`);
set("k-hit", pct(hit));
set("k-hit-n", `of the new list dropped out within 3 months (${mlabel(recent[0].m)}–${mlabel(recent[recent.length - 1].m)}, before any calls)`);

// ---------- break-even
const team = CALLER * CALLERS, cm = team / FEE;
set("fee", fmt(FEE)); set("cost", fmt(CALLER)); set("teamcost", "R" + fmt(team)); set("cm", fmt(cm));
const expected = avgNew * hit;
const tb = document.querySelector("#be tbody");
for (const months of [6, 12, 24]) {
  const need = cm / months;
  const tr = document.createElement("tr");
  for (const [t, c] of [[`${months} months (worth R${fmt(FEE * months)})`, ""], [need.toFixed(1), "num"], [pct(need / expected), "num"]]) {
    const td = document.createElement("td"); td.textContent = t; if (c) td.className = c; tr.appendChild(td);
  }
  tb.appendChild(tr);
}
set("be-note", `Over the last 12 months about ${avgNew.toFixed(0)} clients a month reached 2 missed payments in a row, and about ${expected.toFixed(0)} of them would be expected to drop out within 3 months. At 12 months' stay, the team pays for itself if it keeps about 1 in ${Math.round(expected / (cm / 12))} of them.`);

// ---------- chart helpers (plain SVG)
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs, parent) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
function niceMax(v) { const p = Math.pow(10, Math.floor(Math.log10(v))); for (const s of [1, 2, 2.5, 5, 10]) if (s * p >= v) return s * p; return v; }
function tipFor(box) { const t = document.createElement("div"); t.className = "tip"; box.appendChild(t); return t; }
function showTip(t, box, x, y, html) {
  t.innerHTML = html; t.style.display = "block";
  const bw = box.clientWidth, tw = t.offsetWidth;
  t.style.left = Math.max(0, Math.min(bw - tw, x - tw / 2)) + "px"; t.style.top = Math.max(0, y - t.offsetHeight - 10) + "px";
}
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function barChart(id, rows, series, opts = {}) {
  const box = $(id); box.innerHTML = "";
  const W = box.clientWidth, H = opts.h || 240, ml = 40, mr = 8, mt = 18, mb = 26;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img", "aria-label": opts.label }, box);
  const tip = tipFor(box);
  const tot = rows.map((r) => series.reduce((a, s) => a + r[s.k], 0));
  const ymax = niceMax(Math.max(...tot) * 1.08);
  const pw = W - ml - mr, ph = H - mt - mb, bw = pw / rows.length, gap = Math.max(2, bw * 0.25);
  const y = (v) => mt + ph - (v / ymax) * ph;
  for (let i = 0; i <= 4; i++) { const v = (ymax / 4) * i;
    el("line", { x1: ml, x2: W - mr, y1: y(v), y2: y(v), stroke: "var(--grid)" }, svg);
    el("text", { x: ml - 6, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = fmt(v); }
  const every = Math.ceil(rows.length / Math.max(2, Math.floor(pw / 52)));
  rows.forEach((r, i) => {
    const x = ml + i * bw + gap / 2, w = bw - gap; let base = 0;
    series.forEach((s, si) => {
      const v = r[s.k]; if (!v) return;
      const top = si === series.length - 1;
      const h = (v / ymax) * ph - (si > 0 ? 2 : 0);
      const yy = y(base + v);
      const rr = Math.min(4, w / 2);
      if (top) el("path", { d: `M${x},${yy + h} V${yy + rr} q0,-${rr} ${rr},-${rr} h${w - 2 * rr} q${rr},0 ${rr},${rr} V${yy + h} Z`, fill: s.c }, svg);
      else el("rect", { x, y: yy, width: w, height: h, fill: s.c }, svg);
      base += v;
    });
    if (i % every === (rows.length - 1) % every) el("text", { x: x + w / 2, y: H - 8, "text-anchor": "middle" }, svg).textContent = mshort(r.m);
    const hit = el("rect", { x: ml + i * bw, y: mt, width: bw, height: ph, fill: "transparent" }, svg);
    hit.addEventListener("pointerenter", () => {
      const lines = series.map((s) => `<div><span style="color:${s.c}">■</span> ${s.n}: <b>${fmt(r[s.k])}</b></div>`).join("");
      showTip(tip, box, x + w / 2, y(tot[i]), `<div><b>${mlabel(r.m)}</b></div>${lines}${series.length > 1 ? `<div>Total: <b>${fmt(tot[i])}</b></div>` : ""}`);
    });
    hit.addEventListener("pointerleave", () => (tip.style.display = "none"));
  });
  const li = rows.length - 1;
  el("text", { x: ml + li * bw + bw / 2, y: y(tot[li]) - 6, "text-anchor": "middle", style: "fill:var(--text-primary);font-weight:600" }, svg).textContent = fmt(tot[li]);
}

function signsChart() {
  const box = $("ch-signs"); box.innerHTML = "";
  const rows = D.signs.map((r) => ({ k: r.missed_in_a_row, n: +r.client_months, v: +r.dropout_rate_3m }));
  const W = box.clientWidth, rh = 40, ml = 90, mr = 56, H = rows.length * rh + 10;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img", "aria-label": "Dropout within 3 months by missed payments in a row" }, box);
  const tip = tipFor(box);
  const x = (v) => (v / 0.6) * (W - ml - mr);
  rows.forEach((r, i) => {
    const yy = i * rh + 6, bh = 24;
    el("text", { x: ml - 10, y: yy + 16, "text-anchor": "end" }, svg).textContent = r.k + (r.k.startsWith("0") ? "" : " missed");
    const w = Math.max(2, x(r.v));
    el("path", { d: `M${ml},${yy} h${w - 4} q4,0 4,4 v${bh - 8} q0,4 -4,4 h-${w - 4} Z`, fill: "var(--series-1)" }, svg);
    el("text", { x: ml + w + 6, y: yy + 16, style: "fill:var(--text-primary);font-weight:600" }, svg).textContent = pct(r.v, r.v < 0.01 ? 1 : 0);
    const h = el("rect", { x: 0, y: yy - 4, width: W, height: rh, fill: "transparent" }, svg);
    h.addEventListener("pointerenter", () => showTip(tip, box, ml + w / 2, yy, `<b>${r.k}</b> missed in a row<div>Dropped out within 3 months: <b>${pct(r.v, 1)}</b></div><div class="muted">${fmt(r.n)} client-months observed</div>`));
    h.addEventListener("pointerleave", () => (tip.style.display = "none"));
  });
}

function curveChart() {
  const box = $("ch-curve"); box.innerHTML = "";
  const rows = D.curve.map((r) => ({ m: +r.month_on_plan, v: +r.cumulative_dropout_rate, n: +r.clients_at_risk })).filter((r) => r.n >= 300);
  const W = box.clientWidth, H = 240, ml = 40, mr = 16, mt = 14, mb = 30;
  const svg = el("svg", { viewBox: `0 0 ${W} ${H}`, height: H, role: "img", "aria-label": "Cumulative dropout by month on plan" }, box);
  const tip = tipFor(box);
  const xmax = rows[rows.length - 1].m, ymax = niceMax(rows[rows.length - 1].v * 1.15);
  const x = (m) => ml + ((m - 1) / (xmax - 1)) * (W - ml - mr), y = (v) => mt + (1 - v / ymax) * (H - mt - mb);
  for (let i = 0; i <= 4; i++) { const v = (ymax / 4) * i;
    el("line", { x1: ml, x2: W - mr, y1: y(v), y2: y(v), stroke: "var(--grid)" }, svg);
    el("text", { x: ml - 6, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = pct(v); }
  for (const m of [1, 6, 12, 18, 24, 30].filter((m) => m <= xmax)) el("text", { x: x(m), y: H - 12, "text-anchor": "middle" }, svg).textContent = m === 1 ? "Month 1" : m;
  el("path", { d: rows.map((r, i) => `${i ? "L" : "M"}${x(r.m)},${y(r.v)}`).join(""), fill: "none", stroke: "var(--series-1)", "stroke-width": 2 }, svg);
  for (const m of [12, 24]) { const r = rows.find((d) => d.m === m); if (!r) continue;
    el("circle", { cx: x(m), cy: y(r.v), r: 4, fill: "var(--series-1)", stroke: "var(--surface-1)", "stroke-width": 2 }, svg);
    el("text", { x: x(m) - 6, y: y(r.v) - 10, "text-anchor": "end", style: "fill:var(--text-primary);font-weight:600" }, svg).textContent = `${pct(r.v)} by month ${m}`; }
  const dot = el("circle", { r: 4, fill: "var(--series-1)", stroke: "var(--surface-1)", "stroke-width": 2, style: "display:none" }, svg);
  const ov = el("rect", { x: ml, y: mt, width: W - ml - mr, height: H - mt - mb, fill: "transparent" }, svg);
  ov.addEventListener("pointermove", (e) => {
    const b = svg.getBoundingClientRect(), px = ((e.clientX - b.left) / b.width) * W;
    const m = Math.max(1, Math.min(xmax, Math.round(1 + ((px - ml) / (W - ml - mr)) * (xmax - 1))));
    const r = rows.find((d) => d.m === m); if (!r) return;
    dot.setAttribute("cx", x(m)); dot.setAttribute("cy", y(r.v)); dot.style.display = "";
    showTip(tip, box, x(m), y(r.v), `<b>Month ${m} on plan</b><div>Dropped out by now: <b>${pct(r.v, 1)}</b></div><div class="muted">${fmt(r.n)} clients observed</div>`);
  });
  ov.addEventListener("pointerleave", () => { tip.style.display = "none"; dot.style.display = "none"; });
}

// ---------- call list table
const calls = D.calls;
if ($("calls")) {
const cons = [...new Set(calls.map((c) => c.consultant_id).filter(Boolean))].sort();
for (const c of cons) $("f-con").appendChild(new Option(c));
function renderCalls() {
  const p = $("f-pri").value, c = $("f-con").value;
  const rows = calls.filter((r) => (!p || r.priority === p) && (!c || r.consultant_id === c));
  const tb = document.querySelector("#calls tbody"); tb.innerHTML = "";
  for (const r of rows) {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td><span class="pill ${r.priority.startsWith("Follow") ? "hi" : "md"}">${esc(r.priority)}</span></td><td>${esc(r.client_id)}</td><td>${esc(r.consultant_id || "—")}</td>
      <td class="num">${esc(r.missed_in_a_row)}</td><td class="num">${esc(r.month_on_plan)}</td><td class="num">${fmt(+r.instalment)}</td>
      <td class="num">${(+r.instalments_behind).toFixed(1)}</td><td>${esc(r.last_payment_on || "none")}</td><td class="num">${esc(r.reversals_last_3m)}</td>`;
    tb.appendChild(tr);
  }
  set("f-count", `${fmt(rows.length)} of ${fmt(calls.length)} clients`);
}
$("f-pri").onchange = renderCalls; $("f-con").onchange = renderCalls;
renderCalls();
}

function drawAll() {
  const cs = getComputedStyle(document.querySelector(".viz-root"));
  const c1 = "var(--series-1)", c2 = "var(--series-2)";
  barChart("ch-calls", M, [{ k: "nw", n: "New: 2 missed", c: c1 }, { k: "fu", n: "Follow-up: 3+ missed", c: c2 }], { label: "Call list size per month, stacked new and follow-up" });
  barChart("ch-drops", M, [{ k: "drop", n: "Dropouts", c: c1 }], { label: "Dropouts per month" });
  signsChart(); curveChart();
}
drawAll();
let rt; new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(drawAll, 100); }).observe(document.querySelector(".wrap"));
</script>
</body>
</html>
"""
html = HTML.replace("__DATA__", json.dumps(data))
if args.public:
    start = html.index('<div class="card section" id="c-list">')
    end = html.index("<details>", start)
    html = html[:start] + html[end:]
    html = html.replace("<code>mart_call_list</code>, ", "")
OUT.write_text(html)
print(f"wrote {OUT}" + (" (public: totals only)" if args.public else f" ({len(data['calls'])} clients on the call list)"))
