# ch18_check.py — ch18_try.py·ch18_try_b.py 의 파이썬 값을 사이트와 같은 계산 엔진(kr.js·tax_kr.js)을 node 로 돌린 값과 비교한다.
# 엔진 폴더는 환경 변수 AIPORT_ENGINE 으로 받는다. AIPORT_SITE(사이트 사본 폴더)가 있으면 청약 공고 자료로 경쟁률도 대조한다.
import io, json, os, runpy, subprocess, sys, tempfile
from contextlib import redirect_stdout
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
SITE = os.environ.get("AIPORT_SITE", "")
APPLY = Path(SITE) / "assets" / "data" / "kr_apply.json" if SITE else None
HERE = Path(__file__).parent
with redirect_stdout(io.TextIOWrapper(io.BytesIO(), encoding="utf-8")):
    A = runpy.run_path(str(HERE / "ch18_try.py"))
    B = runpy.run_path(str(HERE / "ch18_try_b.py"))

JS = r"""
import { pathToFileURL } from "node:url"; import { readFileSync, existsSync } from "node:fs";
const e = process.argv[2], ap = process.argv[3], u = f => pathToFileURL(e + "/" + f).href;
const K = await import(u("kr.js")), { loadRules } = await import(u("rules.js"));
const R = loadRules(JSON.parse(readFileSync(e + "/rules_kr.json", "utf8"))), o = {};
const g = { price: 4.78e8, jeonse: 3.2e8, loan: 0, loanRatePct: 4.88, growthPct: 0, years: 4, jeonseGrowthPct: 0, houses: 2, adjusted: false, metro: true, areaM2: 84, officialRatio: 0.7, other: 3e6 };
const gi = K.gapInvest(g, R); o.gCash = gi.cashIn; o.gIrr = gi.annualIrr;
o.gWorst = [[10, 10], [20, 10], [20, 20]].map(([p, j]) => K.gapWorstCase(g, R, p, j).equityLeft);
o.gGrid = [-10, -5, 0, 3, 5, 10].map(x => [2, 4, 6].map(y => K.gapInvest({ ...g, growthPct: x, years: y }, R).flows.reduce((a, v) => a + v, 0)));
const s = { kind: "court", appraisal: 1e9, marketPrice: 1e9, rounds: 2, discountPct: 20, loanLtvPct: 0, loanRatePct: 5, evictCost: 5e6, repair: 2e7, arrears: 0, assumedDeposit: 0, holdMonths: 6, sellCostPct: 0.5, houses: 2, adjusted: false, areaM2: 84 };
const ab = K.auctionBid({ ...s, bid: 6.8e8 }, R); o.aMin = ab.minPrice; o.aAcq = ab.acq.total; o.aCgt = ab.cgt.total; o.aProfit = ab.profit; o.aRoe = ab.roePct;
o.aMax = [0, 5, 10].map(t => K.auctionMaxBid(s, R, t));
o.aTbl = [6e8, 7e8, 8e8, 9e8, 1e9].map(b => K.auctionBid({ ...s, bid: b }, R).profit);
o.onbid = [0, 1, 2, 3, 4, 5, 6, 8].map(n => K.minPriceAfter(1e9, n, "onbid", R));
o.score = K.presaleScore({ homelessYears: 8, dependents: 3, accountYears: 10, spouseAccountYears: 0 }, R).total;
const cf = K.presaleCashflow({ price: 9e8, depositPct: 10, interimPct: 60, interimCount: 6, interimEveryMonths: 4, interimLoanPct: 60, loanRatePct: 4.88, balanceMonth: 30, balanceLoan: 3e8, savings: 1.2e8, monthlySaving: 150e4, interestAtEnd: false });
o.cfNeed = cf.worstNeed; o.cfFirst = cf.shortfallMonth; o.cfCurve = cf.curve.map(c => c.cash);
const rs = { priorAppraisal: 5e8, priorTotal: 5e11, afterTotal: 9e11, totalCost: 3e11, newUnitPrice: 8e8, purchasePrice: 9e8, financeRatePct: 4, baseYears: 8, marketAfter: 1.8e9, members: 1000, avgExcessGain: 1e8 };
const rd = K.redevelopment(rs, R); o.rd = [rd.proportionalPct, rd.contribution, rd.levy, ...rd.scenarios.map(x => x.net)];
o.rdDelay = K.redevelopment({ ...rs, delayYears: 2 }, R).scenarios[0].net;
if (ap && existsSync(ap)) {
  const raw = JSON.parse(readFileSync(ap, "utf8"));
  const ns = raw.notices.map(n => ({ ...n, competition: n.competition.map(r => Object.fromEntries(raw.comp_cols.map((c, i) => [c, r[i]]))) }));
  o.ns = ns.map(n => ({ region: n.region, announced: n.announced, competition: n.competition }));
  o.comp = ["2025-11-11", "2025-12-20"].map(c => { const r = ns.filter(n => n.announced >= c && n.region === "서울"); return [r.length, K.regionCompetition(r, "서울")]; });
}
console.log(JSON.stringify(o));
"""
with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "ch18_js.mjs"; f.write_text(JS, encoding="utf-8")
    J = json.loads(subprocess.run(["node", str(f), str(Path(ENG).resolve()), str(APPLY.resolve()) if APPLY else ""],
                                  capture_output=True, text=True, check=True, encoding="utf-8").stdout)

gap, auction, cashflow, redev = A["gap"], A["auction"], B["cashflow"], B["redev"]
P, Jn = 4.78e8, 3.2e8
cash, fl = gap(P, Jn, 0, 4)
rows = [("갭 자기자금", cash, J["gCash"]), ("갭 연 수익률(%)", A["irr"](fl), J["gIrr"])]
rows += [(f"갭 최악 {i + 1} 남는 지분", P * (1 - p / 100) - Jn, J["gWorst"][i]) for i, p in enumerate((10, 20, 20))]
gd = max(abs(sum(gap(P, Jn, x, y)[1]) - J["gGrid"][i][k]) for i, x in enumerate((-10, -5, 0, 3, 5, 10)) for k, y in enumerate((2, 4, 6)))
rows += [("갭 격자 18칸 최대 차이", gd, 0.0)]
a = auction(6.8e8)
rows += [("경매 최저가", 1e9 * .8 ** 2, J["aMin"]), ("경매 취득세 등", a[0], J["aAcq"]), ("경매 양도세+지방", a[2], J["aCgt"]),
         ("경매 세후 순이익", a[3], J["aProfit"]), ("경매 자기자금 수익률(%)", a[4], J["aRoe"])]
rows += [(f"입찰가 {b / 1e8:.0f}억 세후 순이익", auction(b)[3], J["aTbl"][i]) for i, b in enumerate((6e8, 7e8, 8e8, 9e8, 1e9))]
rows += [(f"공매 {n}회 최저가", max(1e9 * (1 - .1 * n), 5e8), J["onbid"][i]) for i, n in enumerate((0, 1, 2, 3, 4, 5, 6, 8))]
c = cashflow()
rows += [("청약 가점 합계", B["score"](8, 3, 10)[3], J["score"]), ("분양 가장 큰 부족액", c[3], J["cfNeed"]),
         ("분양 처음 부족 월", c[4], J["cfFirst"]), ("분양 곡선 31점 최대 차이", max(abs(x - y) for x, y in zip(c[5], J["cfCurve"])), 0.0)]
r = redev()
rows += [("재건축 비례율(%)", r[0], J["rd"][0]), ("재건축 분담금", r[2], J["rd"][1]), ("재건축 환수금", r[3], J["rd"][2])]
rows += [(f"재건축 +{d}년 순이익", r[4][i][4], J["rd"][3 + i]) for i, d in enumerate((0, 3, 6))]
rows += [("지연 2년 입력 시 기준 순이익", redev(delay_input=2)[4][0][4], J["rdDelay"])]
bad = 0
print(f"{'항목':24s} {'파이썬':>18s} {'엔진':>18s}  결과")
for name, x, y in rows:
    ok = abs(x - y) <= max(1e-3 if "최대 입찰가" in name else 1e-6, 1e-9 * abs(y)) or (name.endswith("최대 차이") and x < 1e-6)
    bad += not ok
    print(f"{name:24s} {x:18,.4f} {y:18,.4f}  {'일치' if ok else '불일치'}")
print(f"\n{len(rows) - bad}개 일치, {bad}개 불일치")
print("[엔진만] 경매 목표 수익률별 최대 입찰가: " + ", ".join(f"{t}% {v / 1e4:,.0f}만" for t, v in zip((0, 5, 10), J["aMax"])))
if "comp" in J:
    def comp(ns, cut):                     # kr.js regionCompetition 을 파이썬으로: 1순위·해당지역 경쟁률만
        v = sorted(x["rate"] for n in ns if n["region"] == "서울" and n["announced"] >= cut for x in n["competition"]
                   if x["rank"] == 1 and x["area"] == "해당지역" and x["rate"] is not None)
        k = len(v); return k, sum(v) / k, (v[k // 2] if k % 2 else (v[k // 2 - 1] + v[k // 2]) / 2)
    for cut, (cnt, rc) in zip(("2025-11-11", "2025-12-20"), J["comp"]):
        n, mean, med = comp(J["ns"], cut)
        same = n == rc["n"] and abs(mean - rc["mean"]) < 1e-9 and med == rc["median"]
        print(f"[청약 자료] 서울 공고일 {cut} 이후: 공고 {cnt}건, 주택형 {n}개, 평균 {mean:.1f} : 1, 중앙값 {med:.1f} : 1 — 엔진과 {'일치' if same else '불일치'}")
else:
    print("[청약 자료] AIPORT_SITE 가 없어 경쟁률 대조는 건너뜀")
