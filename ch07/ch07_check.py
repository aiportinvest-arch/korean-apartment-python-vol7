"""7장 엔진 대조: 사이트 엔진 kr.js 의 presaleScore·presaleCashflow 를 node 로 돌려
ch07_try.py 의 파이썬 값과 비교한다. 엔진 폴더는 환경 변수 AIPORT_ENGINE 으로 받는다."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch07_try import presale_score, presale_cashflow  # noqa: E402

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라")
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
print("가점 (무주택, 부양, 통장, 배우자) → 엔진 / 파이썬")
for args, js_s in zip(SCORES, res["score"]):
    py = presale_score(*args)
    eng_t = (js_s["homeless"], js_s["dependents"], js_s["account"], js_s["total"])
    ok = all(abs(a - b) < 1e-9 for a, b in zip(eng_t, py))
    bad += not ok
    print(f"  {args}: {eng_t} / {py} {'일치' if ok else '불일치'}")
print("자금 곡선 → 엔진(부족액, 처음 부족한 달) / 파이썬")
for f, js_f in zip(FLOWS, res["flow"]):
    py = presale_cashflow(f["price"], f["depositPct"], f["interimPct"], f["interimCount"], f["interimEveryMonths"],
                          f["interimLoanPct"], f["loanRatePct"], f["balanceMonth"], f["balanceLoan"],
                          f["savings"], f["monthlySaving"], f["interestAtEnd"])
    ok = abs(js_f["need"] - py["need"]) < 1 and js_f["short"] == py["short"]
    bad += not ok
    print(f"  분양가 {f['price'] / 1e8:g}억·잔금 대출 {f['balanceLoan'] / 1e8:g}억: "
          f"({js_f['need']:,.0f}, {js_f['short']}) / ({py['need']:,.0f}, {py['short']}) {'일치' if ok else '불일치'}")
print("불일치", bad, "건")
