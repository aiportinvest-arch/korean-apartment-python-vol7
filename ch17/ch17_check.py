# ch17_check.py — ch17_try.py·ch17_try_b.py 의 파이썬 값을 사이트와 같은 계산 엔진(kr.js·tax_kr.js)을 node 로 돌린 값과 비교한다.
# 엔진 폴더는 환경 변수 AIPORT_ENGINE 으로 받는다. 매매 화면의 결과 격자는 엔진으로만 다시 만든다(파이썬 재구현 없음).
import io, json, os, runpy, subprocess, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
HERE = Path(__file__).parent
with redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
    A = runpy.run_path(str(HERE / "ch17_try.py"))
    B = runpy.run_path(str(HERE / "ch17_try_b.py"))

JS = r"""
import { pathToFileURL } from "node:url"; import { readFileSync } from "node:fs";
const e = process.argv[2], u = f => pathToFileURL(e + "/" + f).href;
const K = await import(u("kr.js")), T = await import(u("tax_kr.js")), { loadRules } = await import(u("rules.js")), E = await import(u("engine.js"));
const R = loadRules(JSON.parse(readFileSync(e + "/rules_kr.json", "utf8"))), o = {};
for (const k of ["annuity", "principal", "grace", "graduated"]) { const r = K.amortizeKr(4e8, 4.88, 360, k, { graceMonths: 12, stepPct: 4 }); o[k] = [r[0].pay, r.at(-1).pay, r.at(-1).cumInterest]; }
const ml = K.maxLoan({ price: 8e8, regulated: true, metro: true, houses: 0 }, R);
o.byLtv = ml.byLtv; o.cap = ml.cap;
o.dsr = K.dsr({ income: 9e7, L: 4e8, ratePct: 4.88, years: 30, stressPct: 3 }).ratio;
o.dsrMax = K.maxLoanByDsr({ income: 9e7, ratePct: 4.88, years: 30, stressPct: 3, limitPct: 40 });
o.grid = [-1, -.5, 0, .5, 1].map(d => [.7, .85, 1, 1.15, 1.3].map(f => K.amortizeKr(Math.round(4e8 * f / 1e6) * 1e6, 4.88 + d, 360)[0].pay));
o.wolse = K.jeonseToWolse(5.58e8, 5e7, 5.33); o.cap5 = K.conversionCapPct(3, R);
const tc = K.tenantCompare({ jeonse: 5.58e8, wolseDeposit: 5e7, wolseMonthly: 130e4, loanRatio: 70, loanRatePct: 4, depositRatePct: 3 }); o.jm = tc.jeonseMonthly; o.wm = tc.wolseMonthly;
o.land = K.landlordYield({ price: 10.86e8, deposit: 1e8, monthly: 150e4, depositRatePct: 3 }).yieldPct;
o.acq = T.acquisitionTax({ price: 8e8, areaM2: 84, houses: 1, adjusted: false, metro: true }, R).total;
o.prop = T.propertyTax({ official: 9e8, oneHome: true }, R).total;
o.cgt15 = T.capitalGainsTax({ salePrice: 15e8, buyPrice: 8e8, expenses: 3e7, holdYears: 5, residYears: 5, houses: 1, adjusted: false, oneHomeExempt: true }, R).tax;
o.fee = T.brokerageFee({ kind: "sale", amount: 8e8 }, R).fee; o.lease = T.brokerageFee({ kind: "lease", deposit: 5e8, monthly: 0 }, R).fee; o.stamp = T.stampTax(8e8, R);
const s = { price: 1086e6, loan: 434e6, loanRatePct: 4.88, loanYears: 30, kind: "annuity", graceMonths: 12, stepPct: 4, growthPct: 0, horizonYears: 5, depositRatePct: 3, areaM2: 84, houses: 1, adjusted: true, metro: true, firstHome: false, officialRatio: 0.7, moveCost: 5e6, oneHome: true };
const p = K.purchaseScenario(s, R); o.pNet = p.netGain; o.pCash = p.cashNeeded; o.pIrr = p.annualIrr; o.pBe = K.breakevenGrowth(s, R);
o.heat = [-4, -2, 0, 2, 4, 6].map(g => [3.88, 4.88, 5.88].map(r => K.purchaseScenario({ ...s, growthPct: g, loanRatePct: r }, R).netGain));
o.sens = E.sensitivity(s, [{ path: "growthPct", delta: 1 }, { path: "loanRatePct", delta: 1 }, { path: "price", rel: 0.1 }, { path: "loan", rel: 0.1 }], x => K.purchaseScenario(x, R).netGain, 4);
console.log(JSON.stringify(o));
"""
with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "ch17_js.mjs"; f.write_text(JS, encoding="utf-8")
    J = json.loads(subprocess.run(["node", str(f), str(Path(ENG).resolve())], capture_output=True, text=True, check=True).stdout)

amort, pay, solve = A["amortize"], A["pay"], A["solve"]
rows = []
for k in ("annuity", "principal", "grace", "graduated"):
    r = amort(4e8, 4.88, 360, k)
    rows += [(f"{k} 첫 달", r[0][0], J[k][0]), (f"{k} 마지막 달", r[-1][0], J[k][1]), (f"{k} 총 이자", sum(x[1] for x in r), J[k][2])]
fy = lambda amt: sum(p for p, _ in amort(amt, 7.88, 360)[:12])
rows += [("LTV 한도", 8e8 * .4, J["byLtv"]), ("수도권 한도", 6e8, J["cap"]), ("DSR(%)", fy(4e8) / 9e7 * 100, J["dsr"]),
         ("DSR 40% 한도", solve(fy, 3.6e7, 0, 5e10, 1), J["dsrMax"])]
amts = [round(4e8 * f / 1e6) * 1e6 for f in (.7, .85, 1, 1.15, 1.3)]
gmax = max(abs(pay(a, 4.88 + d) - J["grid"][i][j]) for i, d in enumerate((-1, -.5, 0, .5, 1)) for j, a in enumerate(amts))
rows += [("금리×대출액 격자 25칸 최대 차이", gmax, 0.0)]
rows += [("월세(전환율 5.33%)", B["wm"], J["wolse"]), ("전환율 상한(%)", B["cap"], J["cap5"]),
         ("전세 월 환산", B["jm"], J["jm"]), ("월세 월 환산", B["wm2"], J["wm"]),
         ("임대인 수익률(%)", B["inc"] / (B["P"] - 1e8) * 100, J["land"]),
         ("취득세 합계(8억)", B["tax"] + B["edu"], J["acq"]), ("재산세 합계(9억·1주택)", B["pt"] + B["city"] + B["pedu"], J["prop"]),
         ("양도세(15억)", B["cgt"](15e8, 8e8, 3e7, 5, 5)[4], J["cgt15"]), ("매매 중개보수", B["f"], J["fee"]),
         ("임대차 중개보수", B["fl"], J["lease"]), ("인지세", B["st"], J["stamp"])]
bad = 0
print(f"{'항목':24s} {'파이썬':>16s} {'엔진':>16s}  결과")
for name, a, b in rows:
    ok = abs(a - b) <= max(1e-6, 1e-9 * abs(b)) or (name.endswith("최대 차이") and a < 1e-6)
    bad += not ok
    print(f"{name:24s} {a:16,.4f} {b:16,.4f}  {'일치' if ok else '불일치'}")
print(f"\n{len(rows) - bad}개 일치, {bad}개 불일치")
print(f"\n[엔진만] 매매 화면 기본값(서울 10억 8,600만·대출 4억 3,400만·5년): 순이익 {J['pNet'] / 1e4:,.0f}만, 자기자금 {J['pCash'] / 1e4:,.0f}만,"
      f" 연 수익률 {J['pIrr']:.2f}%, 예금과 같아지는 상승률 {J['pBe']:.2f}%")
print("[엔진만] 연 가격 변동 × 금리 순이익(만원): 3.88% / 4.88% / 5.88%")
for g, line in zip((-4, -2, 0, 2, 4, 6), J["heat"]):
    print(f"  연 {g:+d}%  " + " / ".join(f"{v / 1e4:,.0f}" for v in line))
print("[엔진만] 민감도 4줄(화면은 변동 폭 상위 3줄만 보인다):")
for x in J["sens"]:
    print(f"  {x['path']:12s} 올리면 {x['up'] / 1e4:+,.0f}만  내리면 {x['down'] / 1e4:+,.0f}만  폭 {x['swing'] / 1e4:,.0f}만")
