# ch18_check.py: compares the Python values of ch18_try.py and ch18_try_b.py with the site engine
# (kr.js, tax_kr.js) run in node. The engine folder comes from the AIPORT_ENGINE environment variable.
# With AIPORT_SITE (folder of a site copy), the competition ratios are also checked from the notice data.
import io, json, os, runpy, subprocess, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("No app engine folder, comparison skipped: see the results in out/"); sys.exit(0)
SITE = os.environ.get("AIPORT_SITE", "")
APPLY = Path(SITE) / "assets" / "data" / "kr_apply.json" if SITE else None
HERE = Path(__file__).parent
with redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
    A = runpy.run_path(str(HERE / "ch18_try.py"))
    B = runpy.run_path(str(HERE / "ch18_try_b.py"))
SEOUL, LOCAL = "\uC11C\uC6B8", "\uD574\uB2F9\uC9C0\uC5ED"   # data keys: the region Seoul, "residents of the area"

JS = r"""
import { pathToFileURL } from "node:url"; import { readFileSync, existsSync } from "node:fs";
const e = process.argv[2], ap = process.argv[3], u = f => pathToFileURL(e + "/" + f).href;
const K = await import(u("kr.js")), { loadRules } = await import(u("rules.js"));
const R = loadRules(JSON.parse(readFileSync(e + "/rules_kr.json", "utf8"))), o = {}, SEOUL = "\uC11C\uC6B8";
const g = { price: 4.78e8, jeonse: 3.2e8, loan: 0, loanRatePct: 4.88, growthPct: 0, years: 4, jeonseGrowthPct: 0, houses: 2, adjusted: false, metro: true, areaM2: 84, officialRatio: 0.7, other: 3e6 };
const gi = K.gapInvest(g, R); o.gCash = gi.cashIn; o.gIrr = gi.annualIrr;
o.gWorst = [[10, 10], [20, 10], [20, 20]].map(([p, j]) => K.gapWorstCase(g, R, p, j).equityLeft);
o.gGrid = [-10, -5, 0, 3, 5, 10].map(x => [2, 4, 6].map(y => K.gapInvest({ ...g, growthPct: x, years: y }, R).flows.reduce((a, v) => a + v, 0)));
const s = { kind: "court", appraisal: 1e9, marketPrice: 1e9, rounds: 2, discountPct: 20, loanLtvPct: 0, loanRatePct: 5, evictCost: 5e6, repair: 2e7, arrears: 0, assumedDeposit: 0, holdMonths: 6, sellCostPct: 0.5, houses: 2, adjusted: false, areaM2: 84 };
const ab = K.auctionBid({ ...s, bid: 6.8e8 }, R); o.aMin = ab.minPrice; o.aAcq = ab.acq.total; o.aCgt = ab.cgt.total; o.aProfit = ab.profit; o.aRoe = ab.roePct;
o.aMax = [0, 5, 10].map(t => K.auctionMaxBid(s, R, t));
o.aTbl = [6e8, 7e8, 8e8, 9e8, 1e9].map(b => K.auctionBid({ ...s, bid: b }, R).profit);
o.onbid = [0, 1, 2, 3, 4, 5, 6, 8].map(n => K.minPriceAfter(1e9, n, "onbid", R));
o.score = K.presaleScore({ homelessYears: 8, dependents: 3, accountYears: 10, spouseAccountYears: 0 }, R).total;
const cf = K.presaleCashflow({ price: 9e8, depositPct: 10, interimPct: 60, interimCount: 6, interimEveryMonths: 4, interimLoanPct: 60, loanRatePct: 4.88, balanceMonth: 30, balanceLoan: 3e8, savings: 1.2e8, monthlySaving: 150e4, interestAtEnd: false });
o.cfNeed = cf.worstNeed; o.cfFirst = cf.shortfallMonth; o.cfCurve = cf.curve.map(c => c.cash);
const rs = { priorAppraisal: 5e8, priorTotal: 5e10, afterTotal: 9e10, totalCost: 3e10, newUnitPrice: 8e8, purchasePrice: 9e8, financeRatePct: 4, baseYears: 8, marketAfter: 1.8e9, members: 1000, avgExcessGain: 1e8 };
const rd = K.redevelopment(rs, R); o.rd = [rd.proportionalPct, rd.contribution, rd.levy, ...rd.scenarios.map(x => x.net)];
o.rdDelay = K.redevelopment({ ...rs, delayYears: 2 }, R).scenarios[0].net;
if (ap && existsSync(ap)) {
  const raw = JSON.parse(readFileSync(ap, "utf8"));
  const ns = raw.notices.map(n => ({ ...n, competition: n.competition.map(r => Object.fromEntries(raw.comp_cols.map((c, i) => [c, r[i]]))) }));
  o.ns = ns.map(n => ({ region: n.region, announced: n.announced, competition: n.competition }));
  o.comp = ["2025-11-11", "2025-12-20"].map(c => { const r = ns.filter(n => n.announced >= c && n.region === SEOUL); return [r.length, K.regionCompetition(r, SEOUL)]; });
}
console.log(JSON.stringify(o));
"""
with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "ch18_js.mjs"; f.write_text(JS, encoding="utf-8")
    J = json.loads(subprocess.run(["node", str(f), str(Path(ENG).resolve()), str(APPLY.resolve()) if APPLY else ""],
                                  capture_output=True, text=True, check=True, encoding="utf-8").stdout)

gap, auction, cashflow, redev = A["gap"], A["auction"], B["cashflow"], B["redev"]
P, Jn = 4.78e8, 3.2e8
cash, fl = gap(P, Jn, 0, 4)
rows = [("gap own cash", cash, J["gCash"]), ("gap annual return (%)", A["irr"](fl), J["gIrr"])]
rows += [(f"gap worst {i + 1} equity", P * (1 - p / 100) - Jn, J["gWorst"][i]) for i, p in enumerate((10, 20, 20))]
gd = max(abs(sum(gap(P, Jn, x, y)[1]) - J["gGrid"][i][k]) for i, x in enumerate((-10, -5, 0, 3, 5, 10)) for k, y in enumerate((2, 4, 6)))
rows += [("gap 18-cell max diff", gd, 0.0)]
a = auction(6.8e8)
rows += [("auction minimum", 1e9 * .8 ** 2, J["aMin"]), ("auction acq. taxes", a[0], J["aAcq"]), ("auction gains tax", a[2], J["aCgt"]),
         ("auction net profit", a[3], J["aProfit"]), ("auction return (%)", a[4], J["aRoe"])]
rows += [(f"bid {b / 1e6:,.0f}M net profit", auction(b)[3], J["aTbl"][i]) for i, b in enumerate((6e8, 7e8, 8e8, 9e8, 1e9))]
rows += [(f"public sale round {n}", max(1e9 * (1 - .1 * n), 5e8), J["onbid"][i]) for i, n in enumerate((0, 1, 2, 3, 4, 5, 6, 8))]
c = cashflow()
rows += [("score total", B["score"](8, 3, 10)[3], J["score"]), ("largest shortfall", c[3], J["cfNeed"]),
         ("first short month", c[4], J["cfFirst"]), ("curve 31-point max diff", max(abs(x - y) for x, y in zip(c[5], J["cfCurve"])), 0.0)]
r = redev()
rows += [("redev rate (%)", r[0], J["rd"][0]), ("redev contribution", r[2], J["rd"][1]), ("redev levy", r[3], J["rd"][2])]
rows += [(f"redev +{d} yr net", r[4][i][4], J["rd"][3 + i]) for i, d in enumerate((0, 3, 6))]
rows += [("base net, delay 2 in", redev(delay_input=2)[4][0][4], J["rdDelay"])]
bad = 0
print(f"{'item':23s} {'Python':>16s} {'engine':>16s} result")
for name, x, y in rows:
    ok = abs(x - y) <= max(1e-6, 1e-9 * abs(y)) or (name.endswith("max diff") and x < 1e-6)
    bad += not ok
    print(f"{name:23s} {x:16,.2f} {y:16,.2f} {'match' if ok else 'DIFF'}")
print(f"\n{len(rows) - bad} match, {bad} differ")
print("[engine only] maximum bid by target return:\n  " + ", ".join(f"{t}% KRW {v / 1e6:,.2f}M" for t, v in zip((0, 5, 10), J["aMax"])))
if "comp" in J:
    def comp(ns, cut):                     # kr.js regionCompetition in Python: first rank, local residents only
        v = sorted(x["rate"] for n in ns if n["region"] == SEOUL and n["announced"] >= cut for x in n["competition"]
                   if x["rank"] == 1 and x["area"] == LOCAL and x["rate"] is not None)
        k = len(v); return k, sum(v) / k, (v[k // 2] if k % 2 else (v[k // 2 - 1] + v[k // 2]) / 2)
    for cut, (cnt, rc) in zip(("2025-11-11", "2025-12-20"), J["comp"]):
        n, mean, med = comp(J["ns"], cut)
        same = n == rc["n"] and abs(mean - rc["mean"]) < 1e-9 and med == rc["median"]
        print(f"[notice data] Seoul, announced from {cut}:\n  {cnt} notices, {n} unit types, mean {mean:.1f} : 1, median {med:.1f} : 1 ({'matches the engine' if same else 'DIFFERS'})")
else:
    print("[notice data] no AIPORT_SITE, competition check skipped")
