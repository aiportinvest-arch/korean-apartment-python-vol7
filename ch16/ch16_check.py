"""16장 대조: (1) kr.js isRegulated() 를 node 로 R-ONE 의 서울·경기 지역 경로 전부에 돌려 ch16_try.py 의 파이썬 판정과 비교하고,
(2) 만들어진 서울·경기 쪽 화면의 단지 표에서 '표본 적음' 줄의 전세가율이 언제 비는지 세고,
(3) seoul_prefill.js 대응표의 입력칸이 계산기 화면에 실제로 있는지 확인한다.
AIPORT_ENGINE = 엔진 폴더(kr.js·rules.js·rules_kr.json), AIPORT_SITE = 사이트 폴더(assets/·ko/ 가 있는 곳)."""
import json, os, re, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch16_try import is_regulated, PREFILL

eng, site = os.environ.get("AIPORT_ENGINE"), os.environ.get("AIPORT_SITE")
if not eng or not site or not (Path(eng) / "kr.js").exists() or not (Path(site) / "ko").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
E, S = Path(eng), Path(site)
rone = json.loads((S / "assets" / "data" / "kr_rone.json").read_text(encoding="utf-8"))
fulls = sorted({r["full"] for r in rone["regions"].values() if r["full"].split(">")[0] in ("서울", "경기")})

js = """
import { readFileSync } from "node:fs";
const K = await import(process.argv[2]); const { loadRules } = await import(process.argv[3]);
const R = loadRules(JSON.parse(readFileSync(process.argv[4], "utf8")));
const f = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify({ reg: f.map(x => K.isRegulated(x, R)), names: R.regulatedRegionNames ?? null }));
"""
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "c16.mjs"; p.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(p), (E / "kr.js").as_uri(), (E / "rules.js").as_uri(), str(E / "rules_kr.json")],
                       input=json.dumps(fulls), capture_output=True, text=True, encoding="utf-8")
if r.returncode: print("node 실행 실패:", r.stderr.strip()[:300]); sys.exit(0)
J = json.loads(r.stdout)
py = [is_regulated(f) for f in fulls]
diff = [f for f, a, b in zip(fulls, py, J["reg"]) if a != b]
print(f"서울·경기 지역 경로 {len(fulls)}개: kr.js 참 {sum(J['reg'])}개, 파이썬 참 {sum(py)}개, 다른 것 {len(diff)}개")
gg_true = sorted({f.split(">")[-1] if f.count(">") == 1 else ">".join(f.split(">")[-2:]) for f, b in zip(fulls, J["reg"]) if b and f.startswith("경기")})
print("경기에서 참인 끝 이름:", ", ".join(gg_true))

# (2) 단지 표 '표본 적음' 줄
ROW = re.compile(r'<td>[\d.]+㎡<br><span class="src">(\d+)건([^<]*)</span></td><td>[^<]*</td><td>([^<]*)<br><span class="src">(\d+)건</span></td><td>([^<]*)</td><td>([^<]*)</td>')
cnt = Counter()
for area in ("seoul", "gyeonggi"):
    for h in (S / "ko" / area).glob("*/index.html"):
        for nb, tag, jeon, nj, ratio, gap in ROW.findall(h.read_text(encoding="utf-8")):
            cnt[(int(nb) < 3, min(int(nj), 2), ratio.strip() in ("–", ""))] += 1
print(f"\n단지 줄 {sum(cnt.values())}개 (서울·경기 구·시 쪽 전체)")
print("매매 표본  전세 건수  전세가율   줄 수")
for (lo, nj, blank), n in sorted(cnt.items()):
    print(f"{'3건 미만' if lo else '3건 이상':8s}  {('0건', '1건', '2건 이상')[nj]:8s}  {'빈칸' if blank else '표시':6s}  {n:5d}")

# (3) prefill 대응표의 입력칸
for path, m in PREFILL.items():
    h = (S / path.strip("/") / "index.html").read_text(encoding="utf-8")
    ok = {i: (f'id="{i}"' in h) for i in m.values()}
    print(f"{path:28s} 칸 {ok}  seoul_prefill.js 포함 {'seoul_prefill.js' in h}")
