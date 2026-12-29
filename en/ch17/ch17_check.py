# ch17_check.py: compares the Python values of ch17_try.py and ch17_try_b.py with the site engine
# (kr.js, tax_kr.js) run in node. The engine folder comes from the AIPORT_ENGINE environment variable.
# The purchase screen grid is rebuilt with the engine only (no Python port).
import io, json, os, runpy, subprocess, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("No app engine folder, comparison skipped: see the results in out/"); sys.exit(0)
HERE = Path(__file__).parent
with redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
    A = runpy.run_path(str(HERE / "ch17_try.py"))
    B = runpy.run_path(str(HERE / "ch17_try_b.py"))

JS = r"""
import { pathToFileURL } from "node:url"; import { readFileSync } from "node:fs";
const e = process.argv[2], u = f => pathToFileURL(e + "/" + f).href;
const K = await import(u("kr.js")), T = await import(u("tax_kr.js")), { loadRules } = await import(u("rules.js")), E = await import(u("engine.js"));
const R = loadRules(JSON.parse(readFileSync(e + "/rules_kr.json", "utf8"))), o = {};
for (const k of ["annuity", "principal", "grace", "graduated"]) { const r = K.amortizeKr(4e8, 4.88, 360, k, { graceMonths: 12, stepPct: 4 }); o[k] = [r[0].pay, r.at(-1).pay, r.at(-1).cumInterest]; }
const ml = K.maxLoan({ price: 8e8, regulated: true, metro: true, houses: 0 }, R);
o.byLtv = ml.byLtv; o.cap = ml.cap;
o.dsr = K.dsr({ income: 9e7, L: 4e8, ratePct: 4.88, years: 30, stressPct: 3 }).ratio;
o.dsrMax = K.maxLoanByDsr({ income: 9e7, ratePct: 4.88, years: 30, stressPct: 3, limitPct: 40 });
o.grid = [-1, -.5, 0, .5, 1].map(d => [.7, .85, 1, 1.15, 1.3].map(f => K.amortizeKr(Math.round(4e8 * f / 1e6) * 1e6, 4.88 + d, 360)[0].pay));
o.wolse = K.jeonseToWolse(5.58e8, 5e7, 5.33); o.cap5 = K.conversionCapPct(3, R);
const tc = K.tenantCompare({ jeonse: 5.58e8, wolseDeposit: 5e7, wolseMonthly: 130e4, loanRatio: 70, loanRatePct: 4, depositRatePct: 3 }); o.jm = tc.jeonseMonthly; o.wm = tc.wolseMonthly;
o.land = K.landlordYield({ price: 10.86e8, deposit: 1e8, monthly: 150e4, depositRatePct: 3 }).yieldPct;
o.acq = T.acquisitionTax({ price: 8e8, areaM2: 84, houses: 1, adjusted: false, metro: true }, R).total;
o.prop = T.propertyTax({ official: 9e8, oneHome: true }, R).total;
o.cgt15 = T.capitalGainsTax({ salePrice: 15e8, buyPrice: 8e8, expenses: 3e7, holdYears: 5, residYears: 5, houses: 1, adjusted: false, oneHomeExempt: true }, R).tax;
o.fee = T.brokerageFee({ kind: "sale", amount: 8e8 }, R).fee; o.lease = T.brokerageFee({ kind: "lease", deposit: 5e8, monthly: 0 }, R).fee; o.stamp = T.stampTax(8e8, R);
const s = { price: 1086e6, loan: 434e6, loanRatePct: 4.88, loanYears: 30, kind: "annuity", graceMonths: 12, stepPct: 4, growthPct: 0, horizonYears: 5, depositRatePct: 3, areaM2: 84, houses: 1, adjusted: true, metro: true, firstHome: false, officialRatio: 0.7, moveCost: 5e6, oneHome: true };
const p = K.purchaseScenario(s, R); o.pNet = p.netGain; o.pCash = p.cashNeeded; o.pIrr = p.annualIrr; o.pBe = K.breakevenGrowth(s, R);
o.heat = [-4, -2, 0, 2, 4, 6].map(g => [3.88, 4.88, 5.88].map(r => K.purchaseScenario({ ...s, growthPct: g, loanRatePct: r }, R).netGain));
o.sens = E.sensitivity(s, [{ path: "growthPct", delta: 1 }, { path: "loanRatePct", delta: 1 }, { path: "price", rel: 0.1 }, { path: "loan", rel: 0.1 }], x => K.purchaseScenario(x, R).netGain, 4);
console.log(JSON.stringify(o));
"""
with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "ch17_js.mjs"; f.write_text(JS, encoding="utf-8")
    J = json.loads(subprocess.run(["node", str(f), str(Path(ENG).resolve())], capture_output=True, text=True, check=True).stdout)

amort, pay, solve = A["amortize"], A["pay"], A["solve"]
rows = []
for k in ("annuity", "principal", "grace", "graduated"):
    r = amort(4e8, 4.88, 360, k)
    rows += [(f"{k} first month", r[0][0], J[k][0]), (f"{k} last month", r[-1][0], J[k][1]), (f"{k} interest", sum(x[1] for x in r), J[k][2])]
fy = lambda amt: sum(p for p, _ in amort(amt, 7.88, 360)[:12])
rows += [("LTV limit", 8e8 * .4, J["byLtv"]), ("region cap", 6e8, J["cap"]), ("DSR(%)", fy(4e8) / 9e7 * 100, J["dsr"]),
         ("DSR 40% limit", solve(fy, 3.6e7, 0, 5e10, 1), J["dsrMax"])]
amts = [round(4e8 * f / 1e6) * 1e6 for f in (.7, .85, 1, 1.15, 1.3)]
gmax = max(abs(pay(a, 4.88 + d) - J["grid"][i][j]) for i, d in enumerate((-1, -.5, 0, .5, 1)) for j, a in enumerate(amts))
rows += [("25-cell grid max diff", gmax, 0.0)]
rows += [("rent (rate 5.33%)", B["wm"], J["wolse"]), ("conversion cap (%)", B["cap"], J["cap5"]),
         ("jeonse per month", B["jm"], J["jm"]), ("rent per month", B["wm2"], J["wm"]),
         ("landlord yield (%)", B["inc"] / (B["P"] - 1e8) * 100, J["land"]),
         ("acquisition (800M)", B["tax"] + B["edu"], J["acq"]), ("property tax (900M)", B["pt"] + B["city"] + B["pedu"], J["prop"]),
         ("capital gains (1,500M)", B["cgt"](15e8, 8e8, 3e7, 5, 5)[4], J["cgt15"]), ("sale broker fee", B["f"], J["fee"]),
         ("lease broker fee", B["fl"], J["lease"]), ("stamp duty", B["st"], J["stamp"])]
bad = 0
print(f"{'item':22s} {'Python':>14s} {'engine':>14s} result")
for name, a, b in rows:
    ok = abs(a - b) <= max(1e-6, 1e-9 * abs(b)) or (name.endswith("max diff") and a < 1e-6)
    bad += not ok
    print(f"{name:22s} {a:14,.2f} {b:14,.2f} {'match' if ok else 'DIFF'}")
print(f"\n{len(rows) - bad} match, {bad} differ")
print(f"\n[engine only] purchase screen defaults (Seoul KRW 1,086M, loan 434M, 5 years):")
print(f"  net gain KRW {J['pNet'] / 1e6:,.2f}M, own cash KRW {J['pCash'] / 1e6:,.2f}M")
print(f"  return {J['pIrr']:.2f}% a year, growth that matches the deposit {J['pBe']:.2f}%")
print("[engine only] net gain (KRW million), price change x rate: 3.88% / 4.88% / 5.88%")
for g, line in zip((-4, -2, 0, 2, 4, 6), J["heat"]):
    print(f"  {g:+d}%/yr  " + " / ".join(f"{v / 1e6:,.2f}" for v in line))
print("[engine only] 4 sensitivity rows, KRW million\n  (the screen shows the 3 widest):")
for x in J["sens"]:
    print(f"  {x['path']:12s} up {x['up'] / 1e6:+,.2f}  down {x['down'] / 1e6:+,.2f}  swing {x['swing'] / 1e6:,.2f}")
