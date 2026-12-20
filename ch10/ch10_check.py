"""10장 엔진 대조: 사이트와 같은 kr.js redevelopment() 를 node 로 돌려 파이썬 재구현과 비교한다.
앱 엔진 폴더는 환경 변수 AIPORT_ENGINE 으로 받는다."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라")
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
cases = {"화면 기본값": BASE, "가정 사례": CASE,
         "사업비 500억": {**CASE, "totalCost": 500e8},
         "분양가 6억(환급)": {**CASE, "newUnitPrice": 600e6},
         "delayYears=3": {**CASE, "delayYears": 3},
         "조합원 1000명": {**CASE, "members": 1000}}
for d in (-20, -10, 10, 20):
    cases[f"종후자산 {d:+d}%"] = {**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)}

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

names = ["비례율%", "권리가액", "분담금", "환수금", "순이익+0", "순이익+3", "순이익+6"]
bad = 0
for k, s in cases.items():
    py, je = py_redev(s), js_out[k]
    diff = max(abs(a - b) for a, b in zip(py, je))
    ok = diff < 1e-3
    bad += not ok
    print(f"{'일치' if ok else '불일치'}  {k:<16} 비례율 {je[0]:.2f}%  분담금 {je[2] / 1e8:.4f}억  "
          f"순이익 {je[4] / 1e8:.4f}/{je[5] / 1e8:.4f}/{je[6] / 1e8:.4f}억  최대차 {diff:.2e}")
print(f"사례 {len(cases)}개, 항목 {len(cases) * len(names)}개 중 불일치 사례 {bad}개")
