"""Verificación del motor, capítulo 21: ejecuta engine.js con node y compara con ch21_try y ch21_try_b.

AIPORT_ENGINE = carpeta del motor de la app con engine.js y rules_us.json. Si falta, se omite.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch21_try as A
import ch21_try_b as B

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "engine.js").exists():
    print("Sin carpeta del motor; se omite la verificación: vea los resultados en out/")
    sys.exit(0)

JS = r"""
import { readFileSync } from "fs";
import { pathToFileURL } from "url";
const dir = process.argv[2];
const E = await import(pathToFileURL(dir + "/engine.js").href);
const R = E.loadRules(JSON.parse(readFileSync(dir + "/rules_us.json", "utf8")));
const o = {};
o["fc.maxBid"] = E.foreclosureMaxBid({ arv: 300000, profitPct: 20, rehab: 40000, holdCost: 10000, costPct: 8, seniorLiens: 0, backTaxes: 3000, evictionCost: 2000 }).maxBid;
o["lien.expected80"] = E.taxLien({ cert: 10000, ratePct: 12, months: 18, penaltyPct: 0, redeemProbPct: 80, acquireCost: 5000, propertyValue: 80000 }).expected;
o["reo.adjusted"] = E.reoCompare({ ask: 260000, lastSale: 210000, hpiThen: 1, hpiNow: Math.pow(1.0811, 6) }).adjusted;
const h = E.houseHack({ price: 600000, downPct: 5, rate: 7.11, termYears: 30, taxRatePct: 1.49, insuranceYr: 2400, pmiRatePct: 0.5, units: 3, rentPerUnit: 1105, vacancyPct: 5, sharedOpexMonthly: 150, comparableRent: 1105 }, R);
o["hh.net"] = h.netHousingCost; o["hh.noi"] = h.moveOut.NOI; o["hh.dscr"] = h.moveOut.DSCR;
const nb = E.newBuild({ price: 450000, downPct: 10, rate: 7.11, termYears: 30, taxRatePct: 1.49, insuranceYr: 1800, pmiRatePct: 0.5, closingCosts: 12000, incentive: 15000, buydownRate: 6.11, temp: [2, 1], months: 84, discountPct: 4 }, R);
for (const k of ["A", "B", "C", "D"]) { o["nb." + k + ".total"] = nb.opts[k].totalCost; o["nb." + k + ".pv"] = nb.opts[k].pvCost; }
const home = { price: 400000, taxRatePct: 1.49, insuranceYr: 1800, hoaMonthly: 0 }, base = { downPct: 10, pmiRatePct: 0.5, holdYears: 7 };
const mA = E.mortgageOption(home, { ...base, rate: 7.11, termYears: 30 }, R), mC = E.mortgageOption(home, { ...base, rate: 6.86, termYears: 30, points: 1 }, R);
o["mort.A.piti"] = mA.piti; o["mort.A.holdBal"] = mA.balanceAtHold; o["mort.A.pmiAuto"] = mA.pmiAutoEnd; o["mort.A.pmiReq"] = mA.pmiRequestEnd;
o["mort.C.breakeven"] = E.pointsBreakeven(mC.pointsCost, mA.pi, mC.pi).simple;
const rs = E.rateSens({ budget: 3200, price: 400000, home: { taxRatePct: 1.49, insuranceYr: 1800, hoaMonthly: 0 }, loan: { downPct: 20, termYears: 30, pmiRatePct: 0.5 }, capRatePct: 6, noi: 24000 }, [5.11, 7.11, 9.11], R);
for (const r of rs) { o["rs.pmax@" + r.rate] = r.pmax; o["rs.k@" + r.rate] = r.loanConstant; }
console.log(JSON.stringify(o));
"""

with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "ch21_js.mjs"
    f.write_text(JS, encoding="utf-8")
    js = json.loads(subprocess.run(["node", str(f), str(Path(eng).resolve().as_posix())],
                                   capture_output=True, text=True, check=True).stdout)

py = {"fc.maxBid": A.foreclosure_max_bid(300_000, 20, 40_000, 10_000, 8, 0, 3_000, 2_000)[0],
      "lien.expected80": A.tax_lien(10_000, 12, 18, 0, 80, 5_000, 80_000)[3],
      "reo.adjusted": 210_000 * 1.0811 ** 6}
h = A.house_hack(dict(price=600_000, down=5, rate=7.11, tax=1.49, ins=2_400, pmi=0.5, units=3,
                      rent=1_105, vac=5, shared=150, comp=1_105))
py["hh.net"], py["hh.noi"], py["hh.dscr"] = h["net"], h["noi"], h["dscr"]
nb, _ = A.new_build(dict(price=450_000, down=10, rate=7.11, buydown=6.11, tax=1.49, ins=1_800,
                         pmi=0.5, closing=12_000, inc=15_000, years=7, disc=4))
for k, v in zip("ABCD", nb.values()):
    py[f"nb.{k}.total"], py[f"nb.{k}.pv"] = v["total"], v["pv"]
mA, mC = B.option(400_000, 10, 7.11, 30), B.option(400_000, 10, 6.86, 30, points=1)
py["mort.A.piti"], py["mort.A.holdBal"] = mA["piti"], mA["hold_bal"]
py["mort.A.pmiAuto"], py["mort.A.pmiReq"] = mA["auto"], mA["req"]
py["mort.C.breakeven"] = -(-mC["points"] // (mA["pi"] - mC["pi"]))
for r in (5.11, 7.11, 9.11):
    py[f"rs.pmax@{r}"] = B.solve(lambda P: B.option(P, 20, r, 30)["piti"], 3_200, 1000, 20_000_000)
    py[f"rs.k@{r}"] = 12 * B.payment(320_000, r, 360) / 320_000 * 100

bad = 0
print(f"{'partida':<20}{'Python':>14}{'motor':>14}  resultado")
for k, v in js.items():
    p = py[k]
    ok = abs(p - v) < 0.01
    bad += not ok
    print(f"{k:<20}{p:>14,.2f}{v:>14,.2f}  {'coincide' if ok else 'DIFIERE'}")
print(f"{len(js)} partidas, diferencias: {bad}")
