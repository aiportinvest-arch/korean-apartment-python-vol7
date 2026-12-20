"""4장 엔진 대조: 사이트와 같은 kr.js 를 node 로 돌려 ch04_try·ch04_try_b 의 파이썬 값과 비교한다.
엔진 폴더는 환경 변수 AIPORT_ENGINE(kr.js·engine.js·rules_kr.json 이 있는 폴더)으로 받는다."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch04_try import amortize_kr  # noqa: E402
from ch04_try_b import purchase, solve  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라")
    sys.exit(0)
base = Path(eng).resolve().as_uri() + "/"
CASES = [dict(price=6e8, loan=3e8, rate=4.0, growth=0.0), dict(price=6e8, loan=3e8, rate=4.0, growth=4.0),
         dict(price=1.5e9, loan=6e8, rate=4.0, growth=3.0), dict(price=1.5e9, loan=6e8, rate=4.0, growth=-2.0)]
js = f"""
import * as K from "{base}kr.js"; import * as E from "{base}engine.js"; import {{ loadRules }} from "{base}rules.js";
import {{ readFileSync }} from "fs";
const R = loadRules(JSON.parse(readFileSync(new URL("{base}rules_kr.json"), "utf8")));
const S = c => ({{ price: c.price, loan: c.loan, loanRatePct: c.rate, loanYears: 30, kind: "annuity", graceMonths: 12, stepPct: 4,
  growthPct: c.growth, horizonYears: 5, depositRatePct: 2.5, areaM2: 84, houses: 1, adjusted: true, metro: true, firstHome: false,
  officialRatio: 0.7, moveCost: 3e6, oneHome: true }});
const out = {{ amort: {{}}, cases: [], heat: [] }};
for (const k of ["annuity", "principal", "grace", "graduated"]) {{
  const r = K.amortizeKr(3e8, 4.0, 360, k, {{ graceMonths: 12, stepPct: 4 }});
  out.amort[k] = [r[0].pay, r.at(-1).pay, r.at(-1).cumInterest]; }}
for (const c of {json.dumps(CASES)}) {{
  const s = S(c), r = K.purchaseScenario(s, R);
  out.cases.push({{ upfront: r.upfront, cash: r.cashNeeded, hold1: r.holdTaxYear1, cgt: r.cgt.total, net: r.netGain, irr: r.annualIrr, be: K.breakevenGrowth(s, R) }}); }}
const s0 = S({json.dumps(CASES[0])});
for (const g of [-4, -2, 0, 2, 4, 6]) out.heat.push([3, 4, 5].map(x => K.purchaseScenario({{ ...s0, growthPct: g, loanRatePct: x }}, R).netGain));
out.sens = E.sensitivity(s0, [{{ path: "growthPct", delta: 1 }}, {{ path: "loanRatePct", delta: 1 }}, {{ path: "price", rel: 0.1 }}, {{ path: "loan", rel: 0.1 }}],
  o => K.purchaseScenario(o, R).netGain).map(x => [x.path, x.up, x.down]);
console.log(JSON.stringify(out));
"""
tmp = Path(tempfile.gettempdir()) / "ch04_check.mjs"
tmp.write_text(js, encoding="utf-8")
J = json.loads(subprocess.run(["node", str(tmp)], capture_output=True, text=True, check=True).stdout)
worst = 0.0


def cmp(name, py, en, unit=1.0):
    global worst
    d = abs(py - en)
    worst = max(worst, d / unit)
    print(f"  {name:<28} 파이썬 {py:>16,.2f}  엔진 {en:>16,.2f}  차이 {d:.4f}")


print("[상환표 4.0%·3억·30년: 첫 달 상환액과 총 이자]")
for k, (p1, pn, ti) in J["amort"].items():
    rows = amortize_kr(3e8, 4.0, 360, k)
    cmp(k + " 첫 달", rows[0][0], p1); cmp(k + " 총 이자", sum(r[1] for r in rows), ti)
for c, e in zip(CASES, J["cases"]):
    kw = dict(price=c["price"], loan=c["loan"], rate=c["rate"], years=30, growth=c["growth"], hold=5, move=3e6)
    r = purchase(**kw)
    be = solve(lambda g: purchase(**{**kw, "growth": g})["irr"], 2.5, -20, 30, 1e-4)
    print(f"[매매가 {c['price'] / 1e8:g}억 · 대출 {c['loan'] / 1e8:g}억 · 연 {c['growth']:+g}%]")
    for nm, a, b in [("취득 비용", r["upfront"], e["upfront"]), ("자기자금", r["cash"], e["cash"]), ("1년차 보유세", r["hold1"], e["hold1"]),
                     ("양도세+지방세", r["cgt"], e["cgt"]), ("순이익", r["net"], e["net"])]:
        cmp(nm, a, b)
    cmp("연환산 수익률(%)", r["irr"], e["irr"], 1e-6); cmp("손익분기 연 상승률(%)", be, e["be"], 1e-6)
print("[순이익 격자: 연 가격 변동 × 금리 3·4·5%, 만원]")
for g, row in zip((-4, -2, 0, 2, 4, 6), J["heat"]):
    py = [purchase(price=6e8, loan=3e8, rate=x, years=30, growth=g, hold=5, move=3e6)["net"] for x in (3.0, 4.0, 5.0)]
    for a, b in zip(py, row):
        worst = max(worst, abs(a - b))
    print(f"  {g:+d}%  " + "  ".join(f"{b / 1e4:>9,.0f}" for b in row) + f"   (파이썬과 최대 차이 {max(abs(a - b) for a, b in zip(py, row)):.4f}원)")
print("[민감도(engine.js sensitivity, 상위 3개만 돌려줌), 만원]")
for path, up, dn in J["sens"]:
    print(f"  {path:<12} 올리면 {up / 1e4:>+10,.0f}  내리면 {dn / 1e4:>+10,.0f}")
print(f"최대 차이(원 또는 %의 1e-6 배): {worst:.6f} → {'일치' if worst < 0.01 else '불일치'}")
