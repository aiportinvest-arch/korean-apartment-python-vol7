"""2장 대조: 같은 R-ONE 자료(kr_rone.json)에 사이트 함수(node, ch02_js.mjs)와 파이썬 재구현을 함께 걸고, 화면 값과 나란히 놓는다.
AIPORT_ENGINE = 계산 엔진 폴더(kr.js·rules.js·rules_kr.json; 화면 공용 모듈 common_kr.js 는 그 한 단계 위),
AIPORT_SITE = 사이트 폴더(assets/data/kr_rone.json 이 있는 곳; 공용 모듈이 엔진 옆에 없으면 assets/common_kr.js)."""
import json, os, subprocess, sys
from pathlib import Path
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
eng, site = os.environ.get("AIPORT_ENGINE"), os.environ.get("AIPORT_SITE")
if not eng or not site or not (Path(eng) / "kr.js").exists() or not (Path(site) / "assets" / "data" / "kr_rone.json").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
eng, data = Path(eng), Path(site) / "assets" / "data"
common = next(p for p in (eng.parent / "common_kr.js", Path(site) / "assets" / "common_kr.js") if p.exists())
args = [str(common), str(eng / "kr.js"), str(eng / "rules_kr.json"), str(data / "kr_rone.json")]
js = json.loads(subprocess.run(["node", str(Path(__file__).with_name("ch02_js.mjs")), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
rone = json.loads((data / "kr_rone.json").read_text(encoding="utf-8"))
REG = json.loads((eng / "rules_kr.json").read_text(encoding="utf-8"))["values"]["regulatedRegionNames"]["v"]

def series(t, rid):
    T = rone["tables"][t]; ks = [k for k in T["series"] if k.split("|")[0] == rid]
    return (T["months"], T["series"][ks[0]]) if ks else None
def last(s):
    m, v = s
    for i in range(len(v) - 1, -1, -1):
        if v[i] is not None: return v[i], m[i], i
def yoy(s):
    l = last(s); p = s[1][l[2] - 12] if l[2] >= 12 else None
    return (l[0] / p - 1) * 100 if p else None
def regulated(full): return any(all(t in full.split(">") for t in n.split(" ")) for n in REG)
def defaults(rid):
    med, jr = last(series("median_price", rid)), last(series("jeonse_ratio", rid)); cv = series("conversion_rate", rid)
    price = med[0] * 1000
    return {"price": price, "jeonse": round(price * jr[0] / 100), "ratio": jr[0], "conv": last(cv)[0] if cv else None,
            "asofConv": last(cv)[1] if cv else None, "regulated": regulated(rone["regions"][rid]["full"])}

SCREEN = {"500001": ("전국", "+3.77%", "3억 2,900만원"), "500008": ("서울", "+11.72%", "10억 8,600만원"),
          "500009": ("경기", "+6.66%", "4억 7,800만원"), "500011": ("부산", "+0.50%", "2억 8,250만원")}
bad = 0
print("| 지역 | 1년(node) | 1년(파이썬) | 화면 | 3년 연평균(node) | 매매 기본값 | 전세 기본값 | 규제 | 전환율(기준월) |")
print("|---|---:|---:|---:|---:|---:|---:|---|---:|")
for rid, (nm, sy, sp) in SCREEN.items():
    j = js["regions"][rid]; p = defaults(rid); py = yoy(series("sale_index", rid))
    same = abs(j["yoy"] - py) < 1e-9 and j["d"]["price"] == p["price"] and j["d"]["jeonse"] == p["jeonse"] and j["d"]["regulated"] == p["regulated"]
    bad += not same
    print(f"| {nm} | {j['yoy']:+.4f}% | {py:+.4f}% | {sy} | {j['g3']:+.2f}% | {j['d']['price'] / 1e4:,.0f}만 | {j['d']['jeonse'] / 1e4:,.0f}만 | "
          f"{j['d']['regulated']} | {j['d']['conversionPct']:.2f}%({j['d']['asofConv']}) |")
s17 = 0
for nm, j in js["sido"].items():
    py = yoy(series("sale_index", next(k for k, r in rone["regions"].items() if r["full"] == dict(광주="전남광주>광주", 전남="전남광주>전남").get(nm, nm))))
    bad += abs(j["yoy"] - py) > 1e-9; s17 += j["unsold"] or 0
nat = js["national"]
print(f"\n시도 17곳 1년 변동: node·파이썬 차이 있는 곳 {bad}곳(위 4곳 포함 전체)")
print(f"unsoldNational: {nat['v']:,}호 ({nat['ym']}, 시도 계 {nat['n']}줄) / 화면 KPI 65,941호")
print(f"unsoldOf 17곳을 그대로 더하면 {s17:,}호 (광주·전남이 같은 '전남광주>계' 값을 받음)")
print(f"사이트 함수 {len(js['regions'])}개 지역·17개 시도 실행, 떼어 낸 본문 {js['lines']}줄")
