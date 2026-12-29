"""Comprobación del capítulo 8 contra el motor: ejecutar auctionBid y auctionMaxBid de kr.js con node y comparar con ch08_try_b.py.
Carpeta del motor: AIPORT_ENGINE. 72 casos que varían viviendas, zona de ajuste, tenencia, superficie, préstamo y tipo de venta."""
import itertools, json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch08_try_b import auction_bid, auction_max_bid  # noqa: E402

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comparación: vea los resultados en out/")
    sys.exit(0)

M = 10_000
cases = []
for kind, houses, adj, hold, area, ltv in itertools.product(
        ("court", "onbid"), (1, 2, 3), (False, True), (6, 18), (84, 102), (0, 50)):
    if area == 102 and ltv == 50:
        continue
    cases.append(dict(kind=kind, appraisal=80000 * M, market=75000 * M, rounds=2, bid=52000 * M,
                      houses=houses, adjusted=adj, hold_m=hold, area=area, ltv=ltv, rate=5.0,
                      evict=500 * M, repair=1500 * M, arrears=200 * M, assumed=0, sell_pct=0.5, discount=20))

js = """
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const eng = process.argv[2], cs = JSON.parse(readFileSync(process.argv[3], "utf8"));
const K = await import(pathToFileURL(eng + "/kr.js").href);
const { loadRules } = await import(pathToFileURL(eng + "/rules.js").href);
const R = loadRules(JSON.parse(readFileSync(eng + "/rules_kr.json", "utf8")));
console.log(JSON.stringify(cs.map(c => {
  const s = { kind: c.kind, appraisal: c.appraisal, marketPrice: c.market, rounds: c.rounds, discountPct: c.discount,
    loanLtvPct: c.ltv, loanRatePct: c.rate, evictCost: c.evict, repair: c.repair, arrears: c.arrears,
    assumedDeposit: c.assumed, holdMonths: c.hold_m, sellCostPct: c.sell_pct, houses: c.houses, adjusted: c.adjusted, areaM2: c.area };
  const r = K.auctionBid({ ...s, bid: c.bid }, R);
  return { min: r.minPrice, acq: r.acq.total, tax: r.cgt.total, profit: r.profit, roe: r.roePct, max: K.auctionMaxBid(s, R, 10) };
})));
"""
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "c.mjs").write_text(js, encoding="utf-8")
    (Path(td) / "in.json").write_text(json.dumps(cases), encoding="utf-8")
    res = json.loads(subprocess.run(["node", str(Path(td) / "c.mjs"), eng, str(Path(td) / "in.json")],
                                    capture_output=True, text=True, encoding="utf-8", check=True).stdout)

worst = dict(min=0.0, acq=0.0, tax=0.0, profit=0.0, roe=0.0, max=0.0)
bad = []
for c, e in zip(cases, res):
    p = auction_bid(c, c["bid"])
    py = dict(min=p["min"], acq=p["acq"], tax=p["tax"], profit=p["profit"], roe=p["roe"], max=auction_max_bid(c, 10))
    for k in worst:
        d = abs((e[k] or 0) - (py[k] or 0))
        worst[k] = max(worst[k], d)
        if d > (1e-6 if k == "roe" else 1.0):
            bad.append((c["kind"], c["houses"], c["adjusted"], c["hold_m"], k, e[k], py[k]))
print(f"{len(cases)} casos (avalúo KRW 800M, mercado KRW 750M, 2 rondas desiertas, oferta KRW 520M, meta 10%)")
for k, v in worst.items():
    print(f"  {k:6s} mayor diferencia {v:.6g}")
print("discrepancias:", len(bad))
for b in bad[:10]:
    print("  ", b)
sample = [(c, e) for c, e in zip(cases, res) if c["area"] == 84 and c["ltv"] == 0 and c["hold_m"] == 6][:6]
print("\nMuestra: tipo, viviendas, zona de ajuste -> ganancia del motor después de impuestos / impuesto sobre la ganancia")
for c, e in sample:
    print(f"  {c['kind']:5s} viviendas={c['houses']} ajuste={c['adjusted']!s:5s}: "
          f"KRW {e['profit'] / 1e6:,.2f}M / KRW {e['tax'] / 1e6:,.2f}M")
