"""16장 직접 해 볼 것: 서울·경기 화면의 금액 표기, 계산기 링크, 링크 값 받기, 규제지역 판정,
월 거래 칸 색을 표준 라이브러리로 다시 쓴다. build_seoul.py·seoul_prefill.js·kr.js·ext_kr_regions.py 를
옮겨 적었고, 규제지역 목록은 rules_kr.json regulatedRegionNames 값이다. 링크의 가격·전세·면적은 가정으로 만든 값이고, 월 거래 건수는 서울 허브 패널 2의 노원구 값이다."""
import math, re, sys

def eok(m):                                         # build_seoul.py eok(): 만원 → "12억 3,000만"
    if m is None: return "–"
    m = int(round(m))
    if m < 0: return "-" + eok(-m)
    e, r = divmod(m, 10000)
    return ((f"{e}억 " if e else "") + (f"{r:,}만" if r or not e else "")).strip() if (e or r) else "0"

def calc_links(price, jeonse, area):                # 전세가 없으면 갭 링크를 뺀다
    q = f"price={int(price)}" if price else ""
    if jeonse: q += f"&jeonse={int(jeonse)}"
    if area: q += f"&area={area:g}"
    base = {"purchase": "purchase", "gap": "gap-investment", "jeonse-wolse": "jeonse-wolse", "mortgage": "mortgage", "tax-cost": "tax-cost"}
    return [f"/ko/tools/{base[k]}/?{q}" for k in base if not (k == "gap" and not jeonse)]

PREFILL = {"/ko/tools/purchase/": {"price": "P", "area": "area"}, "/ko/tools/gap-investment/": {"price": "P", "jeonse": "J", "area": "area"},
           "/ko/tools/jeonse-wolse/": {"price": "P", "jeonse": "j"}, "/ko/tools/mortgage/": {"price": "P"},
           "/ko/tools/tax-cost/": {"price": "a_price", "area": "a_area"}}

def prefill(url):                                   # seoul_prefill.js: 화면별 받을 칸, 숫자와 점만
    path, _, qs = url.partition("?")
    q = dict(p.split("=", 1) for p in qs.split("&") if "=" in p)
    m = PREFILL.get(path, {})
    return {m[k]: v for k, v in q.items() if k in m and re.fullmatch(r"[0-9.]+", v)}

REG = ["서울", "과천시", "광명시", "성남시 분당구", "성남시 수정구", "성남시 중원구", "수원시 영통구", "수원시 장안구", "수원시 팔달구",
       "안양시 동안구", "용인시 수지구", "용인시 기흥구", "의왕시", "하남시", "화성시 동탄구", "구리시"]

def is_regulated(full):                             # kr.js isRegulated(): 낱말이 모두 경로에 있으면
    toks = [s.strip() for s in full.split(">")]
    return any(all(t in toks for t in n.split(" ")) for n in REG)

def js_round(x): return math.floor(x + 0.5)         # Math.round 와 같은 반올림

def bg(x, cap, rnd=round):                          # ext_kr_regions.py _bg() 의 섞는 비율만
    if x is None: return None
    a = min(1, abs(x) / cap); return ("up" if x >= 0 else "down", rnd(4 + a * 30))

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("eok:", " | ".join(eok(m) for m in (123000, 95000, 312800, -2500, 5000, 0, None)))
    links = calc_links(152000, 88000, 84.97)
    print(f"\n전세 있음 {len(links)}개:"); [print("  " + u) for u in links]
    print("전세 없음:", len(calc_links(152000, None, 84.97)), "개")
    for u in (links[0], links[3], links[4], "/ko/tools/purchase/?price=15억&area=1e2"):
        print("받는 칸", u.split("?")[0].split("/")[3], "→", prefill(u))
    for full in ("서울>강남구", "경기>경부1권>성남시>분당구", "경기>성남시", "경기>수원시>권선구", "경기>동부1권>구리시", "경기>화성시>동탄구", "경기>화성시"):
        print(f"  {full:20s} 규제지역 {is_regulated(full)}")
    by_month = {"06": 680, "07": 735, "08": 533, "09": 415, "10": 351, "11": 8}   # 노원구 2026년 6~11월 거래 건수
    avg = sum(by_month.values()) / len(by_month)
    print(f"\n6개월 평균 {avg:.1f}건")
    for m, v in by_month.items():
        c = (v / avg - 1) * 100
        print(f"  {m}월 {v:4d}건 {c:+6.1f}% → {bg(c, 60)}")
    print("반올림 차이: x=-29% cap 60 → 파이썬", bg(-29, 60), "/ Math.round", bg(-29, 60, js_round))
