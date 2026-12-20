"""15장 직접 해 볼 것: 시장 지도·보드·지역 시장 화면의 작은 규칙들을 표준 라이브러리로 다시 쓴다.
region.html sidoOf(), kr_maps.js 미분양 키, map.js 색 눈금·글자색·위경도 격자, terminal.js corr(),
board.html '산 값 × 지수 변화'. 지역 값과 지수는 가정으로 만든 값이다."""
import math, sys

def sido_of(full):                         # region.html: 첫 토막, 전남광주만 가른다
    f = full.split(">")
    return ("광주" if f[1] == "광주" else "전남") if f[0] == "전남광주" else f[0]

def unsold_key(label):                     # common_kr.js unsoldOf() / kr_maps.js unsoldKey
    return "전남광주>계" if label in ("광주", "전남") else label + ">계"

SEQ = ["#f3e6d8", "#e6c3a2", "#d39a72", "#a2583a", "#7e3f24"]
NEG, POS = ["#dbe6f3", "#9cbbe0", "#3f6fae"], ["#f6dcc4", "#eba56c", "#b3510f"]

def quant(a, p):
    s = sorted(x for x in a if x is not None); i = (len(s) - 1) * p; lo = math.floor(i)
    return s[lo] + (s[math.ceil(i)] - s[lo]) * (i - lo)

def scale(vals, diverging):                # map.js scale()
    arr = [v for v in vals.values() if v is not None]
    if diverging:
        mx = max(max(abs(v) for v in arr), 1e-9)
        def f(v):
            a = abs(v) / mx; k = 2 if a > .66 else 1 if a > .33 else 0
            return NEG[k] if v < 0 else POS[k]
        return f
    qs = [quant(arr, p) for p in (.2, .4, .6, .8)]
    return lambda v: SEQ[sum(v > q for q in qs)]

def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]

def ink_on(h):                             # 검정·흰색 중 대비가 큰 쪽
    L = lum(h)
    return "#1b120c" if (L + .05) / (lum("#1b120c") + .05) >= 1.05 / (L + .05) else "#ffffff"

def grid_from_coords(items, lon0, lat0, dx, dy):   # map.js gridFromCoords()
    used, out = set(), []
    for name, lon, lat in items:
        c, r = round((lon - lon0) / dx), round((lat0 - lat) / dy)
        if (c, r) in used:
            best = None
            for d in range(1, 6):
                for i in range(-d, d + 1):
                    for j in range(-d, d + 1):
                        if (c + i, r + j) not in used and best is None: best = (c + i, r + j)
                if best: break
            c, r = best
        used.add((c, r)); out.append([name, c, r])
    mc, mr = min(o[1] for o in out), min(o[2] for o in out)
    return [(n, c - mc, r - mr) for n, c, r in out]

def corr(a, b):                            # terminal.js corr(): 짝이 6개 미만이면 None
    p = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(p) < 6: return None
    ma, mb = sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)
    sab = sum((x - ma) * (y - mb) for x, y in p); saa = sum((x - ma) ** 2 for x, _ in p); sbb = sum((y - mb) ** 2 for _, y in p)
    return sab / math.sqrt(saa * sbb) if saa and sbb else None

def mom(v): return [None if i == 0 or x is None or v[i - 1] is None else (x / v[i - 1] - 1) * 100 for i, x in enumerate(v)]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for full in ("서울>강남구", "전남광주>광주>북구", "전남광주>순천시", "경기>수원시>영통구"):
        s = sido_of(full); print(f"{full:14s} → 시도 {s}, 미분양 키 {unsold_key(s)}")
    yoy = {"서울": 11.72, "경기": 6.66, "세종": -0.59, "제주": -2.38, "광주": -1.08}
    f = scale(yoy, True)
    print("\n증감 눈금(최댓값 절대 11.72):", {k: f(v) for k, v in yoy.items()})
    ppp = {"강남": 12585, "서초": 8556, "마포": 6226, "강서": 4633, "노원": 3649, "도봉": 2531}
    g = scale(ppp, False)
    print("순차 눈금(5분위):", {k: g(v) for k, v in ppp.items()})
    print("글자색:", {c: ink_on(c) for c in ("#f3e6d8", "#a2583a", "#7e3f24", "#3f6fae")})
    items = [("서울", 126.99, 37.56), ("과천", 126.99, 37.44), ("하남", 127.21, 37.54), ("구리", 127.14, 37.60), ("광명", 126.87, 37.47), ("수정", 127.14, 37.46)]
    print("격자:", grid_from_coords(items, 126.6, 38.12, .1, .085))
    a = [100, 100.4, 100.9, 101.1, 101.0, 101.6, 102.2, 102.5]; b = [90, 90.2, 90.7, 90.8, 90.8, 91.3, 91.8, 92.0]
    print("월 변화율 상관:", round(corr(mom(a), mom(b)), 3), "| 지수 수준 상관:", round(corr(a, b), 3))
    idx = [104.0, 100.1, 97.0, 96.5, 97.8, 98.9]; buy = 50000 * 1e4
    now = buy * idx[-1] / idx[0]
    print(f"산 값 5억, 산 달 지수 {idx[0]} → 지금 {idx[-1]}: 약 {now / 1e4:,.0f}만원 ({(now / buy - 1) * 100:+.1f}%)")
