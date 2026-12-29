"""Chapter 9 engine check: compare minPriceAfter (onbid, court) of kr.js with ch09_try.py, and see in the
engine what changes when only kind is changed in auctionBid. Engine folder: AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import io, contextlib  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):           # hide the table printout of ch09_try
    from ch09_try import min_price_after  # noqa: E402

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("No app engine folder, comparison skipped: see the results in out/")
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
print(f"minPriceAfter, {len(GRID)} cases (3 appraisals x 0-10 failed rounds x 2 types): max gap KRW {max(diff):.6g},",
      "mismatches:", sum(d > 1 for d in diff))
print("\nSame property (KRW 500M, 3 failed rounds), same bid of KRW 360M, only kind changed")
print("| Item | Court (20% cut) | Onbid |")
print("|---|---:|---:|")
for k, label in [("min", "Minimum price"), ("deposit", "Deposit"), ("cost", "Total cost"),
                 ("before", "Pre-tax profit"), ("profit", "After-tax profit"), ("roe", "Return on own funds (%)")]:
    c, o = res["court"][k], res["onbid"][k]
    fmt = (lambda v: f"{v:.2f}") if k == "roe" else (lambda v: f"{v / 1e6:,.2f}M")
    print(f"| {label} | {fmt(c)} | {fmt(o)} |")
print("\nRule table onbidPayDays:", res["payDays"], "(auctionBid returns no schedule item)")
