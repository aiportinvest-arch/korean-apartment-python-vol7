"""15장 대조: 사이트 자료(assets/data)로 (1) 시장 보드 패널 5 상관 행렬, (2) 경기 타일 지도 격자 배치를
파이썬 재구현과 사이트 모듈(terminal.js corr, map.js gridFromCoords)을 node 로 돌린 값으로 비교하고,
(3) 지역 시장 표의 거래량·분양가 줄이 쓰는 지역 번호가 맞는지 자료끼리 대조한다.
AIPORT_SITE = 사이트 폴더(assets/ 가 있는 곳). 없으면 안내만 찍고 끝낸다."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch15_try import corr, mom, grid_from_coords

site = os.environ.get("AIPORT_SITE")
if not site or not (Path(site) / "assets" / "map.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
A = Path(site) / "assets"; D = A / "data"
rone = json.loads((D / "kr_rone.json").read_text(encoding="utf-8"))
gg = json.loads((D / "kr_gg_units.json").read_text(encoding="utf-8"))
SIDO = [("서울", "서울"), ("경기", "경기"), ("인천", "인천"), ("부산", "부산"), ("대구", "대구"), ("대전", "대전"), ("울산", "울산"), ("세종", "세종"), ("강원", "강원"),
        ("충북", "충북"), ("충남", "충남"), ("전북", "전북"), ("경북", "경북"), ("경남", "경남"), ("제주", "제주"), ("광주", "전남광주>광주"), ("전남", "전남광주>전남")]
rid = lambda full: next((k for k, r in rone["regions"].items() if r["full"] == full), None)
def ser(tbl, i, item=None):
    t = rone["tables"][tbl]
    ks = [k for k in t["series"] if k.split("|")[0] == i and (item is None or t["items"][k] == item)]
    return t["series"][ks[0]] if ks else None
def last(v): return next((x for x in reversed(v or []) if x is not None), None)

# (1) 중위가 상위 8개 시도의 월 변화율 상관
sd = [(lab, rid(full)) for lab, full in SIDO]
top8 = sorted(sd, key=lambda r: -(last(ser("median_price", r[1])) or 0))[:8]
CH = {i: mom(ser("sale_index", i)) for _, i in top8}
pairs = sorted(((a[0], b[0], corr(CH[a[1]], CH[b[1]])) for k, a in enumerate(top8) for b in top8[k + 1:]), key=lambda p: -p[2])
print("상위 8개:", [l for l, _ in top8])
print("파이썬 최고 짝:", pairs[0][0], pairs[0][1], round(pairs[0][2], 4), "| 최저 짝:", pairs[-1][0], pairs[-1][1], round(pairs[-1][2], 4))

# (2) 경기 격자: kr_maps.js 의 위경도 표를 읽어 ggMap 과 같은 순서로 항목을 만든다
src = (A / "kr_maps.js").read_text(encoding="utf-8")
LL = {m[0] or m[1]: (float(m[2]), float(m[3])) for m in re.findall(r'(?:"([\w-]+)"|(\b[a-z][\w]*)): \[([\d.]+), ([\d.]+)\]', src.split("const GG_LL")[1].split("};")[0])}
items = [("__seoul", 126.99, 37.56)] + [(u["slug"], *LL[u["slug"]]) for u in gg["units"] if u["slug"] in LL]
py_grid = grid_from_coords(items, 126.6, 38.12, .1, .085)

js = """
import { readFileSync } from "node:fs";
globalThis.document = { documentElement: { lang: "ko" } };
const T = await import(process.argv[2]); const M = await import(process.argv[3]);
const a = JSON.parse(readFileSync(0, "utf8"));
const g = M.gridFromCoords(a.items.map(([id, lon, lat]) => ({ id, lon, lat })), { lon0: 126.6, lat0: 38.12, dx: .1, dy: .085 });
console.log(JSON.stringify({ c: a.pairs.map(([x, y]) => T.corr(x, y)), g: g.map(o => [o.id, o.col, o.row]) }));
"""
arg = json.dumps({"items": items, "pairs": [[CH[a[1]], CH[b[1]]] for k, a in enumerate(top8) for b in top8[k + 1:]]})
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "c15.mjs"; f.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(f), (A / "terminal.js").as_uri(), (A / "map.js").as_uri()], input=arg, capture_output=True, text=True, encoding="utf-8")
if r.returncode: print("node 실행 실패:", r.stderr.strip()[:300]); sys.exit(0)
J = json.loads(r.stdout)
py_c = [corr(CH[a[1]], CH[b[1]]) for k, a in enumerate(top8) for b in top8[k + 1:]]
print(f"상관 {len(py_c)}쌍 최대 차이 {max(abs(x - y) for x, y in zip(py_c, J['c'])):.1e}")
same = sum(tuple(p) == tuple(q) for p, q in zip(py_grid, J["g"]))
print(f"경기 격자 {len(py_grid)}칸 중 {same}칸 같은 자리 → {'일치' if same == len(py_grid) else '불일치'}")

# (3) 거래량·분양가 줄의 지역 번호
tr = {lab: last(ser("trades_sale", rid(full), "동(호)수")) for lab, full in [("수도권", "수도권"), ("서울", "서울"), ("경기", "경기"), ("인천", "인천")]}
molit = {k: sum((u.get("trades_by_month") or {}).get("202609", 0) for u in gg["units"]) for k in ["경기"]}
print("R-ONE 매매 거래량 2026년 9월(화면 표가 읽는 값):", tr)
print("국토교통부 실거래 경기 47곳 합 2026년 9월:", molit["경기"])
pp = {k.split("|")[0] for k in rone["tables"]["presale_price_region"]["series"]}
print("분양가 표 지역 번호와 시도 번호가 겹치는 수:", len(pp & {i for _, i in sd}), "/ 시도", len(sd))
