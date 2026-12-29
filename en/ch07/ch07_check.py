"""Chapter 7 engine check: run presaleScore and presaleCashflow of the site engine kr.js with node
and compare with the Python values of ch07_try.py. The engine folder comes from AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch07_try import presale_score, presale_cashflow  # noqa: E402

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("No app engine folder, comparison skipped: see the results in out/")
    sys.exit(0)

M = 10_000
SCORES = [(8, 3, 10, 0), (7, 2, 9, 0), (7, 2, 9, 4), (0.5, 0, 0.4, 0), (15.5, 7, 20, 10), (3.9, 1, 1.5, 2.5)]
FLOWS = [
    dict(price=90000 * M, depositPct=10, interimPct=60, interimCount=6, interimEveryMonths=4, interimLoanPct=60,
         loanRatePct=4.88, balanceMonth=30, balanceLoan=30000 * M, savings=12000 * M, monthlySaving=150 * M, interestAtEnd=False),
    dict(price=60000 * M, depositPct=20, interimPct=60, interimCount=6, interimEveryMonths=4, interimLoanPct=100,
         loanRatePct=4.88, balanceMonth=30, balanceLoan=0, savings=20000 * M, monthlySaving=0, interestAtEnd=True),
    dict(price=60000 * M, depositPct=20, interimPct=60, interimCount=6, interimEveryMonths=4, interimLoanPct=100,
         loanRatePct=4.88, balanceMonth=30, balanceLoan=-3000 * M, savings=20000 * M, monthlySaving=0, interestAtEnd=False),
]

js = """
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const eng = process.argv[2], inp = JSON.parse(readFileSync(process.argv[3], "utf8"));
const K = await import(pathToFileURL(eng + "/kr.js").href);
const { loadRules } = await import(pathToFileURL(eng + "/rules.js").href);
const R = loadRules(JSON.parse(readFileSync(eng + "/rules_kr.json", "utf8")));
const score = inp.scores.map(([h, d, a, s]) => K.presaleScore({ homelessYears: h, dependents: d, accountYears: a, spouseAccountYears: s }, R));
const flow = inp.flows.map(f => { const r = K.presaleCashflow(f); return { need: r.worstNeed, short: r.shortfallMonth }; });
console.log(JSON.stringify({ score, flow }));
"""
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "c.mjs").write_text(js, encoding="utf-8")
    (Path(td) / "in.json").write_text(json.dumps({"scores": SCORES, "flows": FLOWS}), encoding="utf-8")
    out = subprocess.run(["node", str(Path(td) / "c.mjs"), eng, str(Path(td) / "in.json")],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
res = json.loads(out)

bad = 0
print("Points (no home, dependents, account, spouse) -> engine / Python")
for args, js_s in zip(SCORES, res["score"]):
    py = presale_score(*args)
    eng_t = (js_s["homeless"], js_s["dependents"], js_s["account"], js_s["total"])
    ok = all(abs(a - b) < 1e-9 for a, b in zip(eng_t, py))
    bad += not ok
    print(f"  {args}: {eng_t} / {py} {'match' if ok else 'MISMATCH'}")
print("Cash curve -> engine (shortfall, first short month) / Python")
for f, js_f in zip(FLOWS, res["flow"]):
    py = presale_cashflow(f["price"], f["depositPct"], f["interimPct"], f["interimCount"], f["interimEveryMonths"],
                          f["interimLoanPct"], f["loanRatePct"], f["balanceMonth"], f["balanceLoan"],
                          f["savings"], f["monthlySaving"], f["interestAtEnd"])
    ok = abs(js_f["need"] - py["need"]) < 1 and js_f["short"] == py["short"]
    bad += not ok
    print(f"  price KRW {f['price'] / 1e6:g}M, balance loan KRW {f['balanceLoan'] / 1e6:g}M: "
          f"({js_f['need']:,.0f}, {js_f['short']}) / ({py['need']:,.0f}, {py['short']}) {'match' if ok else 'MISMATCH'}")
print("mismatches:", bad)
