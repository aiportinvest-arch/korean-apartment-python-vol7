"""9장 엔진 대조: kr.js 의 minPriceAfter(onbid·court)를 ch09_try.py 와 비교하고,
auctionBid 에 kind 만 바꿔 넣었을 때 무엇이 달라지는지 엔진으로 직접 확인한다. 엔진 폴더는 AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import io, contextlib  # noqa: E402
with contextlib.redirect_stdout(io.StringIO()):           # ch09_try 의 표 출력은 숨긴다
    from ch09_try import min_price_after  # noqa: E402

eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라")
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
print(f"minPriceAfter {len(GRID)}개(감정가 3종 × 유찰 0~10회 × 2유형) 최대 차이 {max(diff):.6g}원,",
      "불일치", sum(d > 1 for d in diff), "건")
print("\n같은 물건(5억·3회 유찰)·같은 입찰가 3.6억에 kind 만 바꾼 엔진 결과")
print("| 항목 | 법원(저감 20%) | 온비드 |")
print("|---|---:|---:|")
for k, label in [("min", "최저가"), ("deposit", "보증금"), ("cost", "비용 합계"),
                 ("before", "세전 이익"), ("profit", "세후 이익"), ("roe", "자기자금 수익률(%)")]:
    c, o = res["court"][k], res["onbid"][k]
    fmt = (lambda v: f"{v:.2f}") if k == "roe" else (lambda v: f"{v / 1e4:,.0f}만")
    print(f"| {label} | {fmt(c)} | {fmt(o)} |")
print("\n규칙표 onbidPayDays:", res["payDays"], "(auctionBid 결과에는 일정 항목이 없다)")
