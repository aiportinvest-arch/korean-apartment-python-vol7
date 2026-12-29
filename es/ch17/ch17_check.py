# ch17_check.py: compara los valores Python de ch17_try.py y ch17_try_b.py con el motor del sitio
# (kr.js, tax_kr.js) en node. La carpeta del motor se toma de la variable de entorno AIPORT_ENGINE.
# La cuadrícula de la pantalla de compra se rehace solo con el motor (sin versión Python).
import io, json, os, runpy, subprocess, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/"); sys.exit(0)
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
for k, lab in (("annuity", "cuota fija"), ("principal", "capital fijo"), ("grace", "gracia"), ("graduated", "creciente")):
    r = amort(4e8, 4.88, 360, k)
    rows += [(f"{lab}, 1.er mes", r[0][0], J[k][0]), (f"{lab}, último", r[-1][0], J[k][1]), (f"{lab}, interés", sum(x[1] for x in r), J[k][2])]
fy = lambda amt: sum(p for p, _ in amort(amt, 7.88, 360)[:12])
rows += [("límite LTV", 8e8 * .4, J["byLtv"]), ("tope regional", 6e8, J["cap"]), ("DSR(%)", fy(4e8) / 9e7 * 100, J["dsr"]),
         ("límite DSR 40%", solve(fy, 3.6e7, 0, 5e10, 1), J["dsrMax"])]
amts = [round(4e8 * f / 1e6) * 1e6 for f in (.7, .85, 1, 1.15, 1.3)]
gmax = max(abs(pay(a, 4.88 + d) - J["grid"][i][j]) for i, d in enumerate((-1, -.5, 0, .5, 1)) for j, a in enumerate(amts))
rows += [("25 celdas: máx. dif.", gmax, 0.0)]
rows += [("alquiler (5.33%)", B["wm"], J["wolse"]), ("tope conversión (%)", B["cap"], J["cap5"]),
         ("jeonse al mes", B["jm"], J["jm"]), ("alquiler al mes", B["wm2"], J["wm"]),
         ("rend. arrendador (%)", B["inc"] / (B["P"] - 1e8) * 100, J["land"]),
         ("adquisición (800M)", B["tax"] + B["edu"], J["acq"]), ("predial (900M)", B["pt"] + B["city"] + B["pedu"], J["prop"]),
         ("ganancia (1,500M)", B["cgt"](15e8, 8e8, 3e7, 5, 5)[4], J["cgt15"]), ("corretaje de venta", B["f"], J["fee"]),
         ("corretaje alquiler", B["fl"], J["lease"]), ("timbre", B["st"], J["stamp"])]
bad = 0
print(f"{'concepto':22s} {'Python':>14s} {'motor':>14s} estado")
for name, a, b in rows:
    ok = abs(a - b) <= max(1e-6, 1e-9 * abs(b)) or (name.endswith("máx. dif.") and a < 1e-6)
    bad += not ok
    print(f"{name:22s} {a:14,.2f} {b:14,.2f} {'igual' if ok else 'DIFF'}")
print(f"\n{len(rows) - bad} iguales, {bad} distintos")
print(f"\n[solo motor] compra, valores iniciales (Seúl KRW 1,086M, préstamo 434M, 5 años):")
print(f"  ganancia neta KRW {J['pNet'] / 1e6:,.2f}M, dinero propio KRW {J['pCash'] / 1e6:,.2f}M")
print(f"  rendimiento {J['pIrr']:.2f}% anual, alza que iguala al depósito {J['pBe']:.2f}%")
print("[solo motor] ganancia neta (millones de KRW), alza del precio x tasa: 3.88% / 4.88% / 5.88%")
for g, line in zip((-4, -2, 0, 2, 4, 6), J["heat"]):
    print(f"  {g:+d}%/año  " + " / ".join(f"{v / 1e6:,.2f}" for v in line))
print("[solo motor] 4 filas de sensibilidad, millones de KRW\n  (la pantalla muestra las 3 más amplias):")
for x in J["sens"]:
    print(f"  {x['path']:12s} sube {x['up'] / 1e6:+,.2f}  baja {x['down'] / 1e6:+,.2f}  amplitud {x['swing'] / 1e6:,.2f}")
