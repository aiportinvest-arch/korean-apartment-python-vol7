"""Capítulo 20, control con el motor: ejecuta engine.js del sitio en node y compara con ch20_try y ch20_try_b.

AIPORT_ENGINE = carpeta del motor con engine.js y rules_us.json. Si falta, se omite.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch20_try as A
import ch20_try_b as B

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "engine.js").exists():
    print("Sin carpeta del motor de la aplicación; se omite el control: vea los resultados en out/")
    sys.exit(0)

JS = r"""
import { readFileSync } from "fs";
import { pathToFileURL } from "url";
const dir = process.argv[2];
const E = await import(pathToFileURL(dir + "/engine.js").href);
const R = E.loadRules(JSON.parse(readFileSync(dir + "/rules_us.json", "utf8")));
const o = {}, home = { taxRatePct: 1.49, insuranceYr: 1800, hoaMonthly: 0 };
for (const r of [6.11, 7.11, 8.11]) o["maxPrice@" + r] = E.maxPrice(2700, { downPct: 10, rate: r, termYears: 30, pmiRatePct: 0.5 }, home, R);
o["piti@400k"] = E.mortgageOption({ ...home, price: 400000 }, { downPct: 10, rate: 7.11, termYears: 30, pmiRatePct: 0.5, holdYears: 1 }, R).piti;
const x = { price: 150000, buyCost: 4500, rehab: 40000, holdMonths: 6, shortLTCPct: 80, shortRatePct: 11, taxYr: 3144, insuranceYr: 1400, utilitiesMonthly: 150, arv: 240000, refiLTVPct: 75, refiCost: 5000, refiRate: 7.86, refiTermYears: 30, rentMonthly: 1920, units: 1, vacancyPct: 6, mgmtPct: 8, maintPct: 1, capexPct: 5 };
for (const [k, d] of [["base", {}], ["arv20", { arv: 192000 }], ["hold6", { holdMonths: 12 }]]) {
  const b = E.brrrr({ ...x, ...d }); o["brrrr." + k + ".ownCash"] = b.ownCash; o["brrrr." + k + ".left"] = b.left; o["brrrr." + k + ".cfMonthly"] = b.CFBT / 12;
}
const s = { price: 350000, downPct: 10, termYears: 30, rate: 7.11, investReturnPct: 5, priceGrowthPct: 6.1, rentGrowthPct: 3, costGrowthPct: 3, buyCostPct: 3, sellCostPct: 6, taxRatePct: 1.49, insuranceYr: 1800, maintPct: 1, rentMonthly: 1403, horizonYears: 15, pmiRatePct: 0.5, itemize: false };
const bv = E.buyVsRent(s, R);
for (const y of [1, 5, 15]) { o["bvr.owner@" + y] = bv.years[y - 1].owner; o["bvr.renter@" + y] = bv.years[y - 1].renter; }
o["bvr.breakeven"] = bv.breakevenYear;
const c = { price: 400000, downPct: 20, rate: 7.11, termYears: 30, assessCapPct: 2, priceGrowthPct: 3, insuranceYr: 1800, insGrowthPct: 5, insShockPct: 0, hoaMonthly: 0, hoaGrowthPct: 3, specialAssessment: 0, maintPct: 1, pmiRatePct: 0.5, years: 10 };
for (const a of ["market", "capped", "purchase"]) o["cost.TX." + a] = E.costOfOwnership({ ...c, assess: a, taxRatePct: 1.491 }, R).cumulative10;
o["cost.CA.market"] = E.costOfOwnership({ ...c, assess: "market", taxRatePct: 0.697 }, R).cumulative10;
o["cost.TX.monthly1"] = E.costOfOwnership({ ...c, assess: "market", taxRatePct: 1.491 }, R).monthly1;
console.log(JSON.stringify(o));
"""

with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "ch20_js.mjs"
    f.write_text(JS, encoding="utf-8")
    js = json.loads(subprocess.run(["node", str(f), str(Path(eng).resolve().as_posix())],
                                   capture_output=True, text=True, check=True).stdout)

py = {}
home = dict(tax=1.49, ins=1800, hoa=0, pmi=0.5)
for r in (6.11, 7.11, 8.11):
    py[f"maxPrice@{r}"] = A.max_price(2700, 10, r, **home)
py["piti@400k"] = A.piti(400_000, 10, 7.11, 1.49, 1800, 0, 0.5)[0]
x = dict(price=150_000, buy_cost=4_500, rehab=40_000, hold=6, ltc=80, short_rate=11, tax_yr=3144,
         ins_yr=1_400, util=150, arv=240_000, refi_ltv=75, refi_cost=5_000, refi_rate=7.86, rent=1_920, vac=6)
for k, d in (("base", {}), ("arv20", {"arv": 192_000}), ("hold6", {"hold": 12})):
    b = A.brrrr({**x, **d})
    py[f"brrrr.{k}.ownCash"], py[f"brrrr.{k}.left"], py[f"brrrr.{k}.cfMonthly"] = b["own_cash"], b["left"], b["cf"]
s = dict(price=350_000, down=10, rate=7.11, inv=5, pg=6.1, rg=3.0, bc=3, sc=6, tax=1.49, ins=1_800, mt=1, rent=1_403, hz=15)
yrs, be = B.buy_vs_rent(s)
for y in (1, 5, 15):
    py[f"bvr.owner@{y}"], py[f"bvr.renter@{y}"] = yrs[y - 1][1], yrs[y - 1][2]
py["bvr.breakeven"] = be
c = dict(price=400_000, down=20, rate=7.11, cap=2, pg=3, ins=1_800, insg=5, mt=1)
for a in ("market", "capped", "purchase"):
    py[f"cost.TX.{a}"] = B.cost_of_ownership(c, 1.491, a)[2]
py["cost.CA.market"] = B.cost_of_ownership(c, 0.697)[2]
py["cost.TX.monthly1"] = sum(B.cost_of_ownership(c, 1.491)[0])

bad = 0
print(f"{'concepto':<24}{'Python':>14}{'motor':>14}  res.")
for k, v in js.items():
    p = py[k]
    ok = (p is None and v is None) or (p is not None and v is not None and abs(p - v) < 0.01)
    bad += not ok
    fmt = lambda z: "None" if z is None else f"{z:,.2f}"
    print(f"{k:<24}{fmt(p):>14}{fmt(v):>14}  {'igual' if ok else 'DIFIERE'}")
print(f"{len(js)} conceptos, diferencias: {bad}")
