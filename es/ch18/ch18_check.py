# ch18_check.py: compara los valores de Python de ch18_try.py y ch18_try_b.py con el motor del sitio
# (kr.js, tax_kr.js) ejecutado en node. La carpeta del motor viene de la variable AIPORT_ENGINE.
# Con AIPORT_SITE (copia del sitio) también se revisan las tasas de competencia con los datos de anuncios.
import io, json, os, runpy, subprocess, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("Sin carpeta del motor de la aplicación; se omite la comparación: vea los resultados en out/"); sys.exit(0)
SITE = os.environ.get("AIPORT_SITE", "")
APPLY = Path(SITE) / "assets" / "data" / "kr_apply.json" if SITE else None
HERE = Path(__file__).parent
with redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
    A = runpy.run_path(str(HERE / "ch18_try.py"))
    B = runpy.run_path(str(HERE / "ch18_try_b.py"))
SEOUL, LOCAL = "\uC11C\uC6B8", "\uD574\uB2F9\uC9C0\uC5ED"   # claves de datos: Seúl y "residentes de la zona"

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
rows = [("gap: efectivo propio", cash, J["gCash"]), ("gap: rend. anual (%)", A["irr"](fl), J["gIrr"])]
rows += [(f"gap: peor {i + 1}, capital", P * (1 - p / 100) - Jn, J["gWorst"][i]) for i, p in enumerate((10, 20, 20))]
gd = max(abs(sum(gap(P, Jn, x, y)[1]) - J["gGrid"][i][k]) for i, x in enumerate((-10, -5, 0, 3, 5, 10)) for k, y in enumerate((2, 4, 6)))
rows += [("gap 18 celdas, dif.", gd, 0.0)]
a = auction(6.8e8)
rows += [("subasta: mínimo", 1e9 * .8 ** 2, J["aMin"]), ("subasta: adquisición", a[0], J["aAcq"]), ("subasta: imp. ganancia", a[2], J["aCgt"]),
         ("subasta: neto", a[3], J["aProfit"]), ("subasta: rend. (%)", a[4], J["aRoe"])]
rows += [(f"oferta {b / 1e6:,.0f}M, neto", auction(b)[3], J["aTbl"][i]) for i, b in enumerate((6e8, 7e8, 8e8, 9e8, 1e9))]
rows += [(f"venta púb. ronda {n}", max(1e9 * (1 - .1 * n), 5e8), J["onbid"][i]) for i, n in enumerate((0, 1, 2, 3, 4, 5, 6, 8))]
c = cashflow()
rows += [("puntos totales", B["score"](8, 3, 10)[3], J["score"]), ("faltante máximo", c[3], J["cfNeed"]),
         ("primer mes faltante", c[4], J["cfFirst"]), ("curva 31 puntos, dif.", max(abs(x - y) for x, y in zip(c[5], J["cfCurve"])), 0.0)]
r = redev()
rows += [("reconstr.: tasa (%)", r[0], J["rd"][0]), ("reconstr.: aporte", r[2], J["rd"][1]), ("reconstr.: gravamen", r[3], J["rd"][2])]
rows += [(f"reconstr.: neto +{d}", r[4][i][4], J["rd"][3 + i]) for i, d in enumerate((0, 3, 6))]
rows += [("neto base, atraso 2", redev(delay_input=2)[4][0][4], J["rdDelay"])]
bad = 0
print(f"{'concepto':22s} {'Python':>15s} {'motor':>15s} res.")
for name, x, y in rows:
    ok = abs(x - y) <= max(1e-6, 1e-9 * abs(y)) or (name.endswith("dif.") and x < 1e-6)
    bad += not ok
    print(f"{name:22s} {x:15,.2f} {y:15,.2f} {'igual' if ok else 'DIFIERE'}")
print(f"\n{len(rows) - bad} iguales, {bad} distintos")
print("[solo motor] oferta máxima según el rendimiento meta:\n  " + ", ".join(f"{t}% KRW {v / 1e6:,.2f}M" for t, v in zip((0, 5, 10), J["aMax"])))
if "comp" in J:
    def comp(ns, cut):                     # kr.js regionCompetition in Python: first rank, local residents only
        v = sorted(x["rate"] for n in ns if n["region"] == SEOUL and n["announced"] >= cut for x in n["competition"]
                   if x["rank"] == 1 and x["area"] == LOCAL and x["rate"] is not None)
        k = len(v); return k, sum(v) / k, (v[k // 2] if k % 2 else (v[k // 2 - 1] + v[k // 2]) / 2)
    for cut, (cnt, rc) in zip(("2025-11-11", "2025-12-20"), J["comp"]):
        n, mean, med = comp(J["ns"], cut)
        same = n == rc["n"] and abs(mean - rc["mean"]) < 1e-9 and med == rc["median"]
        print(f"[anuncios] Seúl, publicados desde {cut}:\n  {cnt} anuncios, {n} tipos, media {mean:.1f} : 1, mediana {med:.1f} : 1 ({'igual al motor' if same else 'DIFIERE'})")
else:
    print("[anuncios] sin AIPORT_SITE; se omite la revisión de competencia")
