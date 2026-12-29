"""Verificación cruzada, capítulo 22: las mismas entradas al motor del sitio (engine.js) en node,
comparadas con los valores Python de ch22_try y ch22_try_b.
La carpeta del motor viene de la variable de entorno AIPORT_ENGINE (con engine.js y rules_us.json)."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch22_try import refinance, rental
from ch22_try_b import reit

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "engine.js").exists():
    print("Sin carpeta del motor; se omite la verificación: vea los resultados en out/")
    sys.exit(0)
E = Path(eng).resolve()
RX = {"price": 300000, "rentMonthly": 2500, "units": 1, "vacancyPct": 5, "taxYr": 3600, "insuranceYr": 1500,
      "hoaYr": 0, "mgmtPct": 8, "maintPct": 1, "capexPct": 5, "downPct": 25, "rate": 7.5, "termYears": 30,
      "closingCost": 9000, "rehab": 0}
OHIO = {**RX, "rentMonthly": 1048, "vacancyPct": 7.6, "taxYr": 3930, "rate": 7.86}  # valores de la pantalla de análisis de alquiler
REIT = {"equity": 84000, "years": 10, "divYieldPct": 4, "growthPct": 3, "feePct": 0.12, "divTaxPct": 24,
        "capGainTaxPct": 15, "netWorth": 500000}
DIRECT = {**OHIO, "rentMonthly": 1344, "vacancyPct": 6, "taxYr": 3942}  # lado de propiedad directa de la pantalla REIT
JS = """
import * as E from "%(uri)s";
import { readFileSync } from "node:fs";
const R = E.loadRules(JSON.parse(readFileSync(%(rules)s, "utf8")));
const I = JSON.parse(process.argv[2]), out = {};
const cur = { balance: 320000, rate: 7.75, remainingMonths: 324 };
for (const [k, roll, term] of [["cash", false, 360], ["roll", true, 360], ["keep", false, 324]])
  out["refi_" + k] = E.refinance(cur, { rate: 7.11, termMonths: term, closing: 6000, rollClosing: roll, cashOut: 0 });
for (const k of ["RX", "OHIO"]) { const r = E.rental(I[k]); const c = E.metrics.check(r.ledger);
  delete r.ledger; out["rental_" + k] = { ...r, transferOK: c.transferOK, reconcileOK: c.reconcileOK }; }
const hold7 = E.rentalHold(I.OHIO, R, { years: 7, rentGrowthPct: 3, expenseGrowthPct: 3, exit: "cap", exitCapPct: 6,
  priceGrowthPct: 3, sellCostPct: 6, landPct: 20, marginalPct: 24, filing: "mfj", taxableIncome: 120000 });
out.hold7 = { irr: hold7.irr, mult: hold7.equityMultiple, saleNet: hold7.saleNet, salePrice: hold7.salePrice };
const d = E.rentalHold(I.DIRECT, R, { years: 10, rentGrowthPct: 3, expenseGrowthPct: 3, exit: "growth", priceGrowthPct: 7.7,
  sellCostPct: 6, landPct: 20, marginalPct: 24, taxableIncome: 120000, filing: "mfj" });
out.reit = E.reitVsDirect(I.REIT, d);
out.reit_vnq = E.reitVsDirect({ ...I.REIT, divYieldPct: 3.62, growthPct: 4.8 }, d);
console.log(JSON.stringify(out));
"""
mjs = Path(tempfile.mkdtemp()) / "ch22_js.mjs"
mjs.write_text(JS % {"uri": (E / "engine.js").as_uri(), "rules": json.dumps(str(E / "rules_us.json"))}, encoding="utf-8")
arg = json.dumps({"RX": RX, "OHIO": OHIO, "DIRECT": DIRECT, "REIT": REIT})
js = json.loads(subprocess.run(["node", str(mjs), arg], capture_output=True, text=True, check=True).stdout)

rows, bad = [], 0
def cmp(name, py, en, tol=1e-6):
    global bad
    ok = (py is None and en is None) or (py is not None and en is not None and abs(py - en) <= tol)
    bad += not ok
    rows.append(f"{'igual' if ok else 'DIF':5s} {name:28s} Python {py if py is None else round(py, 4)!s:>14s}  motor {en if en is None else round(en, 4)!s:>14s}")

cur = {"balance": 320000, "rate": 7.75, "remainingMonths": 324}
for k, roll, term in [("cash", False, 360), ("roll", True, 360), ("keep", False, 324)]:
    p, e = refinance(cur, {"rate": 7.11, "termMonths": term, "closing": 6000, "rollClosing": roll}), js["refi_" + k]
    cmp(f"refi_{k} ahorro mensual", p["save"], e["monthlySaving"]); cmp(f"refi_{k} equilibrio (mes)", p["be"], e["breakevenMonths"], 0)
    cmp(f"refi_{k} interés préstamo nuevo", p["intNew"], e["interestNew"], 1e-4)
for k, x in [("RX", RX), ("OHIO", OHIO)]:
    p, e = rental(x), js["rental_" + k]
    for a, b in [("NOI", "NOI"), ("DS", "DS"), ("CFBT", "CFBT"), ("DSCR", "DSCR"), ("beOcc", "breakevenOccupancy"), ("spread", "leverageSpread")]:
        cmp(f"rental_{k} {b}", p[a], e[b], 1e-6)
    rows.append(f"     rental_{k} control del libro: motor transferOK={e['transferOK']} reconcileOK={e['reconcileOK']}")
for k, extra in [("reit", {}), ("reit_vnq", {"divYieldPct": 3.62, "growthPct": 4.8})]:
    p, e = reit({**REIT, **extra}), js[k]
    cmp(f"{k} monto neto", p["after"], e["reit"]["afterTax"], 1e-6); cmp(f"{k} TIR(%)", p["irr"], e["reit"]["irr"], 1e-6)
    cmp(f"{k} % del patrimonio", p["conc"], e["concentrationPct"], 1e-9)
print("\n".join(rows))
d, h = js["reit"]["direct"], js["hold7"]
print(f"\nSolo motor: pantalla REIT, TIR de propiedad directa {d['irr']:.2f}%, recuperado por $1 {d['multiple']:.2f}, invertido ${d['cashInvested']:,.0f}")
print(f"Solo motor: alquiler por defecto, 7 años (cap de salida 6%) TIR {h['irr']}, recuperado por $1 {h['mult']:.2f}, "
      f"precio de venta ${h['salePrice']:,.0f}, efectivo neto de la venta ${h['saleNet']:,.0f}")
print(f"Diferencias: {bad}")
