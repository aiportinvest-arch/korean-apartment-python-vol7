"""Comprobación del capítulo 11: (1) ejecutar en una copia temporal las pruebas calculadas a mano test_kr.js,
y (2) dar la misma cuadrícula de entradas a tax_kr.js y a la versión Python. Motor: AIPORT_ENGINE."""
import json, os, shutil, subprocess, sys, tempfile
from itertools import product
from pathlib import Path

ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "tax_kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/")
    sys.exit(0)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch11_try import acquisition_tax, property_tax, jongbu_tax, brokerage, stamp
from ch11_try_b import cgt

cases = {"acq": [], "prop": [], "jb": [], "cgt": [], "fee": []}
for p, a, h, adj in product([3e8, 6e8, 7.5e8, 8e8, 9e8, 9.5e8, 12e8], [59, 84, 120], [1, 2, 3, 4], [True, False]):
    cases["acq"].append(dict(price=p, areaM2=a, houses=h, adjusted=adj))
for off, one in product([1e8, 3e8, 4.5e8, 6e8, 9e8, 12e8, 20e8], [True, False]):
    cases["prop"].append(dict(official=off, oneHome=one))
for prices, age, hold in product([[15e8], [25e8], [9e8, 8e8], [15e8, 15e8, 15e8]], [45, 70], [3, 15]):
    cases["jb"].append(dict(prices=prices, houses=len(prices), oneHome=len(prices) == 1, age=age, holdYears=hold))
for sale, hold, houses, adj, one in product([9e8, 12e8, 15e8, 30e8], [0.5, 1.5, 5, 10], [1, 2, 3], [True, False], [True, False]):
    if one and houses > 1:
        continue
    cases["cgt"].append(dict(salePrice=sale, buyPrice=6e8, expenses=0, holdYears=hold, residYears=hold,
                             houses=houses, adjusted=adj, oneHomeExempt=one))
for amt in [3e7, 1e8, 1.5e8, 5e8, 8e8, 9e8, 11e8, 14e8, 20e8]:
    cases["fee"].append(dict(kind="sale", amount=amt))

eng = Path(ENG).resolve()
with tempfile.TemporaryDirectory() as td:
    copy = Path(td) / "engine"
    shutil.copytree(eng, copy)                                         # la prueba escribe un archivo: copia
    t = subprocess.run(["node", "test_kr.js"], cwd=copy, capture_output=True, text=True, encoding="utf-8")
    print("test_kr.js:", t.stdout.strip().splitlines()[-1])
    res = json.loads((copy / "tests_result_kr.json").read_text(encoding="utf-8"))
    hand = [r for r in res["results"] if r["ref"] == "\uc190\uacc4\uc0b0"]   # etiqueta "cálculo a mano" de la app
    print(f"  casos calculados a mano: {len(hand)}, fallidos: {sum(not r['ok'] for r in hand)}")
    js = f"""import * as T from "{copy.as_uri()}/tax_kr.js"; import {{ loadRules }} from "{copy.as_uri()}/rules.js";
import {{ readFileSync }} from "node:fs";
const R = loadRules(JSON.parse(readFileSync(new URL("{copy.as_uri()}/rules_kr.json"))));
const C = JSON.parse(readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify({{
 acq: C.acq.map(h => T.acquisitionTax(h, R).total), prop: C.prop.map(h => T.propertyTax(h, R).total),
 jb: C.jb.map(h => T.jongbuTax(h, R).totalWithNong), cgt: C.cgt.map(h => T.capitalGainsTax(h, R).total),
 fee: C.fee.map(h => T.brokerageFee(h, R).fee), stamp: C.fee.map(h => T.stampTax(h.amount, R)) }}));"""
    (Path(td) / "c.mjs").write_text(js, encoding="utf-8")
    (Path(td) / "c.json").write_text(json.dumps(cases), encoding="utf-8")
    r = subprocess.run(["node", str(Path(td) / "c.mjs"), str(Path(td) / "c.json")], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        print(r.stderr)
        sys.exit(1)
    J = json.loads(r.stdout)

py = {
    "acq": [acquisition_tax(c["price"], c["areaM2"], c["houses"], c["adjusted"])[4] for c in cases["acq"]],
    "prop": [sum(property_tax(c["official"], c["oneHome"])[2:]) for c in cases["prop"]],
    "jb": [sum(jongbu_tax(c["prices"], c["oneHome"], c["age"], c["holdYears"])[4:]) for c in cases["jb"]],
    "cgt": [cgt(c["salePrice"], 6e8, 0, c["holdYears"], c["residYears"], c["houses"], c["adjusted"], c["oneHomeExempt"])["total"] for c in cases["cgt"]],
    "fee": [brokerage(c["amount"])[0] for c in cases["fee"]],
    "stamp": [stamp(c["amount"]) for c in cases["fee"]],
}
total_bad = 0
for k in py:
    bad = [(i, a, b) for i, (a, b) in enumerate(zip(py[k], J[k])) if abs(a - b) > 1e-3]
    total_bad += len(bad)
    print(f"{k:<6} casos {len(py[k]):>3}, diferencias {len(bad)}" + (f"  p. ej. {bad[0]}" if bad else ""))
print(f"total {sum(len(v) for v in py.values())} casos, diferencias {total_bad}")
