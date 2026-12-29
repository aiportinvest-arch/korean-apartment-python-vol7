"""Comprobación del capítulo 9 contra el motor: comparar minPriceAfter (onbid, court) de kr.js con ch09_try.py y ver
en el motor qué cambia cuando en auctionBid solo cambia kind. Carpeta del motor: AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import io, contextlib  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):           # ocultar las tablas que imprime ch09_try
    from ch09_try import min_price_after  # noqa: E402

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comparación: vea los resultados en out/")
    sys.exit(0)

M = 10_000
GRID = [(a * M, n, k) for a in (50000, 100000, 33300) for n in range(0, 11) for k in ("onbid", "court")]
SCEN = dict(appraisal=50000 * M, marketPrice=50000 * M, rounds=3, evictCost=1500 * M, arrears=300 * M,
            holdMonths=6, sellCostPct=0.4, houses=1, areaM2=84)

js = """
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const eng = process.argv[2], inp = JSON.parse(readFileSync(process.argv[3], "utf8"));
const K = await import(pathToFileURL(eng + "/kr.js").href);
const { loadRules } = await import(pathToFileURL(eng + "/rules.js").href);
const R = loadRules(JSON.parse(readFileSync(eng + "/rules_kr.json", "utf8")));
const grid = inp.grid.map(([a, n, k]) => K.minPriceAfter(a, n, k, R));
const pick = r => ({ min: r.minPrice, deposit: r.deposit, cost: r.cost, before: r.profitBeforeTax, profit: r.profit, roe: r.roePct });
const court = pick(K.auctionBid({ ...inp.s, kind: "court", discountPct: 20, bid: 360000000 }, R));
const onbid = pick(K.auctionBid({ ...inp.s, kind: "onbid", bid: 360000000 }, R));
console.log(JSON.stringify({ grid, court, onbid, payDays: R.onbidPayDays }));
"""
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "c.mjs").write_text(js, encoding="utf-8")
    (Path(td) / "in.json").write_text(json.dumps({"grid": GRID, "s": SCEN}), encoding="utf-8")
    res = json.loads(subprocess.run(["node", str(Path(td) / "c.mjs"), eng, str(Path(td) / "in.json")],
                                    capture_output=True, text=True, encoding="utf-8", check=True).stdout)

diff = [abs(e - min_price_after(a, n, k)) for (a, n, k), e in zip(GRID, res["grid"])]
print(f"minPriceAfter, {len(GRID)} casos (3 avalúos x 0-10 rondas desiertas x 2 tipos): máx. diferencia KRW {max(diff):.6g},",
      "discrepancias:", sum(d > 1 for d in diff))
print("\nMisma propiedad (KRW 500M, 3 rondas desiertas), misma oferta de KRW 360M, solo cambia kind")
print("| Concepto | Judicial (rebaja 20%) | Onbid |")
print("|---|---:|---:|")
for k, label in [("min", "Precio mínimo"), ("deposit", "Depósito"), ("cost", "Costo total"),
                 ("before", "Ganancia sin impuestos"), ("profit", "Ganancia con impuestos"), ("roe", "Rend. sobre fondos propios (%)")]:
    c, o = res["court"][k], res["onbid"][k]
    fmt = (lambda v: f"{v:.2f}") if k == "roe" else (lambda v: f"{v / 1e6:,.2f}M")
    print(f"| {label} | {fmt(c)} | {fmt(o)} |")
print("\nTabla de reglas onbidPayDays:", res["payDays"], "(auctionBid no devuelve ningún dato de calendario)")
