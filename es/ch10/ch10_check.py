"""Comprobación del capítulo 10 contra el motor: ejecutar redevelopment() de kr.js del sitio con node y comparar con la versión en Python.
La carpeta del motor de la aplicación se toma de la variable de entorno AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comparación: vea los resultados en out/")
    sys.exit(0)

LEVY = [(80e6, 0), (130e6, 10), (180e6, 20), (230e6, 30), (280e6, 40), (None, 50)]


def bracket_tax(br, x):
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def py_redev(s):
    prop = (s["afterTotal"] - s["totalCost"]) / s["priorTotal"] * 100
    right = s["priorAppraisal"] * prop / 100
    contrib = s["newUnitPrice"] - right
    levy = bracket_tax(LEVY, s.get("avgExcessGain", 0))
    nets = []
    for d in (0, 3, 6):
        years = s["baseYears"] + d
        inv = s["purchasePrice"] + max(contrib, 0) + s["purchasePrice"] * s["financeRatePct"] / 100 * years + levy
        nets.append(s["marketAfter"] + max(-contrib, 0) - inv)
    return [prop, right, contrib, levy] + nets


BASE = dict(priorAppraisal=500e6, priorTotal=500e8, afterTotal=900e8, totalCost=300e8, newUnitPrice=800e6,
            purchasePrice=900e6, financeRatePct=4, baseYears=8, marketAfter=1800e6, avgExcessGain=100e6)
CASE = dict(priorAppraisal=600e6, priorTotal=700e8, afterTotal=1200e8, totalCost=400e8, newUnitPrice=900e6,
            purchasePrice=800e6, financeRatePct=4, baseYears=8, marketAfter=1200e6, avgExcessGain=200e6)
cases = {"valores iniciales": BASE, "caso de ejemplo": CASE,
         "costo del proyecto 50,000M": {**CASE, "totalCost": 500e8},
         "precio 600M (devolución)": {**CASE, "newUnitPrice": 600e6},
         "delayYears=3": {**CASE, "delayYears": 3},
         "1,000 socios": {**CASE, "members": 1000}}
for d in (-20, -10, 10, 20):
    cases[f"valor posterior {d:+d}%"] = {**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)}

eng = Path(ENG).resolve().as_uri()
js = f"""
import * as K from "{eng}/kr.js";
import {{ loadRules }} from "{eng}/rules.js";
import {{ readFileSync }} from "node:fs";
const R = loadRules(JSON.parse(readFileSync(new URL("{eng}/rules_kr.json"))));
const cases = JSON.parse(process.argv[2]), out = {{}};
for (const [k, s] of Object.entries(cases)) {{ const r = K.redevelopment(s, R);
  out[k] = [r.proportionalPct, r.rightValue, r.contribution, r.levy, ...r.scenarios.map(x => x.net)]; }}
console.log(JSON.stringify(out));
"""
with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "c.mjs"
    f.write_text(js, encoding="utf-8")
    res = subprocess.run(["node", str(f), json.dumps(cases)], capture_output=True, text=True, encoding="utf-8")
if res.returncode != 0:
    print(res.stderr)
    sys.exit(1)
js_out = json.loads(res.stdout)

names = ["ratio%", "valor del derecho", "aporte", "gravamen", "neta+0", "neta+3", "neta+6"]
bad = 0
for k, s in cases.items():
    py, je = py_redev(s), js_out[k]
    diff = max(abs(a - b) for a, b in zip(py, je))
    ok = diff < 1e-3
    bad += not ok
    print(f"{'igual' if ok else 'DIFF'}  {k:<26} ratio {je[0]:.2f}%  aporte {je[2] / 1e6:,.2f}M  "
          f"neta {je[4] / 1e6:,.2f}/{je[5] / 1e6:,.2f}/{je[6] / 1e6:,.2f}M  máx. dif. {diff:.2e}")
print(f"{len(cases)} casos, {len(cases) * len(names)} valores: {bad} casos con discrepancias")
