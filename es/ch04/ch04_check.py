"""Comprobación del capítulo 4: ejecutar kr.js del sitio con node y comparar con los valores Python de ch04_try y ch04_try_b.
La carpeta del motor (con kr.js, engine.js, rules_kr.json) se toma de la variable de entorno AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch04_try import amortize_kr  # noqa: E402
from ch04_try_b import purchase, solve  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/")
    sys.exit(0)
base = Path(eng).resolve().as_uri() + "/"
CASES = [dict(price=6e8, loan=3e8, rate=4.0, growth=0.0), dict(price=6e8, loan=3e8, rate=4.0, growth=4.0),
         dict(price=1.5e9, loan=6e8, rate=4.0, growth=3.0), dict(price=1.5e9, loan=6e8, rate=4.0, growth=-2.0)]
js = f"""
import * as K from "{base}kr.js"; import * as E from "{base}engine.js"; import {{ loadRules }} from "{base}rules.js";
import {{ readFileSync }} from "fs";
const R = loadRules(JSON.parse(readFileSync(new URL("{base}rules_kr.json"), "utf8")));
const S = c => ({{ price: c.price, loan: c.loan, loanRatePct: c.rate, loanYears: 30, kind: "annuity", graceMonths: 12, stepPct: 4,
  growthPct: c.growth, horizonYears: 5, depositRatePct: 2.5, areaM2: 84, houses: 1, adjusted: true, metro: true, firstHome: false,
  officialRatio: 0.7, moveCost: 3e6, oneHome: true }});
const out = {{ amort: {{}}, cases: [], heat: [] }};
for (const k of ["annuity", "principal", "grace", "graduated"]) {{
  const r = K.amortizeKr(3e8, 4.0, 360, k, {{ graceMonths: 12, stepPct: 4 }});
  out.amort[k] = [r[0].pay, r.at(-1).pay, r.at(-1).cumInterest]; }}
for (const c of {json.dumps(CASES)}) {{
  const s = S(c), r = K.purchaseScenario(s, R);
  out.cases.push({{ upfront: r.upfront, cash: r.cashNeeded, hold1: r.holdTaxYear1, cgt: r.cgt.total, net: r.netGain, irr: r.annualIrr, be: K.breakevenGrowth(s, R) }}); }}
const s0 = S({json.dumps(CASES[0])});
for (const g of [-4, -2, 0, 2, 4, 6]) out.heat.push([3, 4, 5].map(x => K.purchaseScenario({{ ...s0, growthPct: g, loanRatePct: x }}, R).netGain));
out.sens = E.sensitivity(s0, [{{ path: "growthPct", delta: 1 }}, {{ path: "loanRatePct", delta: 1 }}, {{ path: "price", rel: 0.1 }}, {{ path: "loan", rel: 0.1 }}],
  o => K.purchaseScenario(o, R).netGain).map(x => [x.path, x.up, x.down]);
console.log(JSON.stringify(out));
"""
tmp = Path(tempfile.gettempdir()) / "ch04_check.mjs"
tmp.write_text(js, encoding="utf-8")
J = json.loads(subprocess.run(["node", str(tmp)], capture_output=True, text=True, check=True).stdout)
worst = 0.0


def cmp(name, py, en, unit=1.0):
    global worst
    d = abs(py - en)
    worst = max(worst, d / unit)
    print(f"  {name:<30} Python {py:>16,.2f}  motor {en:>16,.2f}  dif {d:.4f}")


print("[Planes, 4.0%, KRW 300M, 30 años: primera cuota e interés total]")
for k, (p1, pn, ti) in J["amort"].items():
    rows = amortize_kr(3e8, 4.0, 360, k)
    cmp(k + " primera", rows[0][0], p1); cmp(k + " interés", sum(r[1] for r in rows), ti)
for c, e in zip(CASES, J["cases"]):
    kw = dict(price=c["price"], loan=c["loan"], rate=c["rate"], years=30, growth=c["growth"], hold=5, move=3e6)
    r = purchase(**kw)
    be = solve(lambda g: purchase(**{**kw, "growth": g})["irr"], 2.5, -20, 30, 1e-4)
    print(f"[precio KRW {c['price'] / 1e6:,.0f}M, préstamo KRW {c['loan'] / 1e6:,.0f}M, {c['growth']:+g}% al año]")
    for nm, a, b in [("costos de compra", r["upfront"], e["upfront"]), ("dinero propio", r["cash"], e["cash"]), ("tenencia año 1", r["hold1"], e["hold1"]),
                     ("ganancia capital+local", r["cgt"], e["cgt"]), ("ganancia neta", r["net"], e["net"])]:
        cmp(nm, a, b)
    cmp("rendimiento anualizado (%)", r["irr"], e["irr"], 1e-6); cmp("alza de equilibrio (%/año)", be, e["be"], 1e-6)
print("[Cuadrícula de ganancia neta: cambio anual x tasa 3, 4, 5%, en unidades de KRW 10,000]")
for g, row in zip((-4, -2, 0, 2, 4, 6), J["heat"]):
    py = [purchase(price=6e8, loan=3e8, rate=x, years=30, growth=g, hold=5, move=3e6)["net"] for x in (3.0, 4.0, 5.0)]
    for a, b in zip(py, row):
        worst = max(worst, abs(a - b))
    print(f"  {g:+d}%  " + "  ".join(f"{b / 1e4:>9,.0f}" for b in row) + f"   (dif. máx. con Python KRW {max(abs(a - b) for a, b in zip(py, row)):.4f})")
print("[Sensibilidad (sensitivity de engine.js da solo las 3 mayores), en unidades de KRW 10,000]")
for path, up, dn in J["sens"]:
    print(f"  {path:<12} sube {up / 1e4:>+10,.0f}  baja {dn / 1e4:>+10,.0f}")
print(f"Mayor diferencia (KRW, o 1e-6 de un por ciento): {worst:.6f} -> {'coincide' if worst < 0.01 else 'no coincide'}")
