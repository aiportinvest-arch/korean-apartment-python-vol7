"""Comprobación del capítulo 12: (1) ejecutar test_engine.js en una copia temporal,
(2) dar una cuadrícula de entradas a engine.js, tax_us.js y a la versión Python (ch12_try, ch12_try_b)
y comparar. La carpeta del motor se toma de AIPORT_ENGINE."""
import json, os, shutil, subprocess, sys, tempfile
from itertools import product
from pathlib import Path

ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "tax_us.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/")
    sys.exit(0)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch12_try import amortize, itemize_saving, salt_cap, pmi_end, PMI_AUTO_LTV, PMI_REQUEST_LTV
from ch12_try_b import sale_tax

cases = {"mort": [], "item": [], "sale": []}
for price, down, rate in product([300000, 600000, 900000], [3.5, 5, 10, 19, 20, 25], [4, 6.5, 8]):
    cases["mort"].append(dict(price=price, down=down, rate=rate))
for it, pt, st, f, magi in product([10000, 31042, 50000], [3000, 7200, 20000], [0, 15000, 40000],
                                   ["mfj", "single"], [None, 400000, 560000, 700000]):
    cases["item"].append(dict(interestYr=it, propertyTaxYr=pt, stateIncomeTaxYr=st, filing=f, magi=magi, marginalPct=22))
for sale, dep, inc, f, prim in product([500000, 900000, 1500000], [0, 100000, 177818], [0, 100000, 300000, 700000],
                                       ["mfj", "single"], [True, False]):
    cases["sale"].append(dict(salePrice=sale, sellCost=sale * 0.06, costBasis=600000, depTaken=dep,
                              taxableIncome=inc, filing=f, primaryResidence=prim))

eng = Path(ENG).resolve()
with tempfile.TemporaryDirectory() as td:
    copy = Path(td) / "engine"
    shutil.copytree(eng, copy)                                         # la prueba escribe un archivo: copia
    t = subprocess.run(["node", "test_engine.js"], cwd=copy, capture_output=True, text=True, encoding="utf-8")
    print("test_engine.js:", t.stdout.strip().splitlines()[-1])
    res = json.loads((copy / "tests_result_js.json").read_text(encoding="utf-8"))
    pmi = [r for r in res["results"] if "PMI" in r["name"]]
    print(f"  pruebas con PMI en el nombre: {len(pmi)}, fallidas: {sum(not r['ok'] for r in pmi)}")
    js = f"""import * as E from "{copy.as_uri()}/engine.js";
import {{ readFileSync }} from "node:fs";
const R = E.loadRules(JSON.parse(readFileSync(new URL("{copy.as_uri()}/rules_us.json"))));
const C = JSON.parse(readFileSync(process.argv[2], "utf8"));
const home = c => ({{ price: c.price, taxRatePct: 1.2, insuranceYr: 1800, hoaMonthly: 0 }});
const loan = c => ({{ downPct: c.down, rate: c.rate, termYears: 30, pmiRatePct: 0.5, holdYears: 10 }});
console.log(JSON.stringify({{
 mort: C.mort.map(c => {{ const o = E.mortgageOption(home(c), loan(c), R);
   return [o.pi, o.totalInterest, o.interestInHold, o.balanceAtHold, o.pmiMonthly, o.pmiAutoEnd ?? 0, o.pmiRequestEnd ?? 0]; }}),
 item: C.item.map(c => {{ const s = E.TAX.itemizeSaving(c, R); return [s.itemized, s.extra, s.saving]; }}),
 sale: C.sale.map(c => {{ const s = E.TAX.saleTax(c, R); return [s.recaptureTax, s.ltcgTax, s.niitTax, s.total]; }}) }}));"""
    (Path(td) / "c.mjs").write_text(js, encoding="utf-8")
    (Path(td) / "c.json").write_text(json.dumps(cases), encoding="utf-8")
    r = subprocess.run(["node", str(Path(td) / "c.mjs"), str(Path(td) / "c.json")], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        print(r.stderr)
        sys.exit(1)
    J = json.loads(r.stdout)


def mort(c):
    L = c["price"] * (1 - c["down"] / 100)
    rows = amortize(L, c["rate"], 360)
    pm = L * 0.5 / 100 / 12 if c["down"] < 20 else 0
    ends = [pmi_end(rows, c["price"], x) or 0 if pm else 0 for x in (PMI_AUTO_LTV, PMI_REQUEST_LTV)]
    return [rows[0][1] + rows[0][2], sum(x[1] for x in rows), sum(x[1] for x in rows[:120]), rows[119][3], pm] + ends


py = {
    "mort": [mort(c) for c in cases["mort"]],
    "item": [list(itemize_saving(c["interestYr"], c["propertyTaxYr"], c["stateIncomeTaxYr"], c["filing"], c["magi"], 22)) for c in cases["item"]],
    "sale": [[(t := sale_tax(c["salePrice"], c["sellCost"], 600000, c["depTaken"], c["taxableIncome"], c["filing"],
                             c["primaryResidence"]))["recap_tax"], t["ltcg_tax"], t["niit"], t["total"]] for c in cases["sale"]],
}
total_bad = 0
for k in py:
    bad = [(i, a, b) for i, (a, b) in enumerate(zip(py[k], J[k])) if any(abs(x - y) > 1e-6 for x, y in zip(a, b))]
    total_bad += len(bad)
    print(f"{k:<5} {len(py[k]):>3} casos x {len(py[k][0])} valores, diferencias: {len(bad)}" + (f"  p. ej. {bad[0]}" if bad else ""))
print(f"diferencias en los {sum(len(v) for v in py.values())} casos: {total_bad}")
print("Comprobación del tope SALT:", [salt_cap(m) for m in (None, 505000, 538333, 600000)])
