# ch18_try.py — 갭투자 화면(gap.html, 경기 기본값)과 경매 화면(auction.html 기본값)을 kr.js·tax_kr.js 식 그대로 다시 계산한다.
# 표준 라이브러리만 쓴다. 규칙표 값(rules_kr.json, 기준일 2026-11-11)은 상수로 옮겨 적었다. 금액은 원.
import sys
sys.stdout.reconfigure(encoding="utf-8")
def man(x):  # 원 → "N억 N만" (화면 krw 와 같은 반올림)
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return s + (f"{m // 10000}억 {m % 10000:,}만" if m >= 10000 and m % 10000 else f"{m // 10000}억" if m >= 10000 else f"{m:,}만")
def bracket(tbl, x):
    tax, lo = 0.0, 0.0
    for hi, p in tbl:
        top = float("inf") if hi is None else hi
        if x > lo: tax += (min(x, top) - lo) * p / 100
        if x <= top: break
        lo = top
    return tax
step = lambda tbl, x: max([v for m, v in tbl if x >= m] or [0])
PROP = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]
LTD_GEN = [(y, 6 + 2 * (y - 3)) for y in range(3, 16)]            # ltdGeneral: 3년 6% … 15년 30%
SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]

def acq(price, area=84):          # 2주택·비조정 → 중과 없음(acquisitionTax)
    rate = 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
    return round(price * rate / 100) + round(price * rate * 0.1 / 100) + (round(price * 0.2 / 100) if area > 85 else 0)
def broker(amount):               # brokerageFee(...).total: 부가세 포함
    row = next(r for r in SALE if r[0] is None or amount < r[0]); raw = amount * row[1] / 100
    return round((raw if row[2] is None else min(raw, row[2])) * 1.1)
def cgt(sale, buy, exp, hold):    # 다주택·비조정: 중과 없음, 일반 장특, 단기 세율과 비교
    gain = sale - buy - exp
    if gain <= 0: return 0, "none"
    base = max(0, gain * (1 - step(LTD_GEN, hold) / 100) - 2.5e6)
    tax, why = bracket(CGT, base), "progressive"
    if hold < 1 and base * .7 > tax: tax, why = base * .7, "short1y"
    elif 1 <= hold < 2 and base * .6 > tax: tax, why = base * .6, "short2y"
    return tax * 1.1, why
def irr(flows):                   # engine.js irr: 구간 [−99%, 1000%] 이분법
    npv = lambda r: sum(c / (1 + r / 100) ** t for t, c in enumerate(flows))
    lo, hi = -99.0, 1000.0; flo = npv(lo)
    for _ in range(200):
        mid = (lo + hi) / 2; f = npv(mid)
        if abs(f) < 1e-9: return mid
        if f * flo < 0: hi = mid
        else: lo, flo = mid, f
    return (lo + hi) / 2

# ---- 갭투자: 경기 중위 매매가 4억 7,800만, 전세 3억 2,000만, 대출 0, 2주택, 기타 300만, 4년 ----
def gap(price, jeonse, g, years, other=3e6, ratio=0.7):
    a, b = acq(price), broker(price)
    cash = price - jeonse + a + b + other
    flows, value = [-cash], price
    for y in range(1, years + 1):
        off = value * ratio; base = off * 60 / 100                       # 다주택: 공정시장가액비율 60%
        pt = bracket(PROP, base); pt += base * .14 / 100 + pt * .2       # 본세 + 도시지역분 + 교육세
        assert max(0, off - 9e8) == 0                                    # 종부세 공제 9억 이하 → 0
        flows.append(-pt); value *= 1 + g / 100
    t, _ = cgt(value, price, a + b + other, years)
    flows[years] += value - broker(value) - jeonse - t
    return cash, flows
P, J = 4.78e8, 3.2e8
cash, fl = gap(P, J, 0, 4)
print(f"갭: 자기자금 {man(cash)} · 전세가율 {J / P * 100:.1f}% · 한계 하락률 {(P - J) / P * 100:.1f}% · 연 수익률 {irr(fl):.4f}%")
print("  최악: " + " / ".join(f"−{p}%·−{j}% 지분 {man(P * (1 - p / 100) - J)} 반환 {man(J * j / 100)}" for p, j in ((10, 10), (20, 10), (20, 20))))
print("  격자(흐름 합계)    2년        4년        6년")
for g in (-10, -5, 0, 3, 5, 10):
    print(f"  연 {g:+3d}%  " + "  ".join(f"{man(sum(gap(P, J, g, y)[1])):>11}" for y in (2, 4, 6)))

# ---- 경매: 감정가·시세 10억, 유찰 2회(20%씩), 입찰 6억 8,000만, 명도 500만·수리 2,000만, 6개월, 매도비 0.5% ----
A = M = 1e9
def auction(bid, hold_m=6, fixed=2.5e7):
    a = acq(bid); sell = M * .5 / 100
    t, why = cgt(M, bid, a + fixed + sell, hold_m / 12)
    pre = M - sell - (bid + a + fixed)                                  # 대출 0 → 이자 0
    eq = bid + a + fixed
    return a, pre, t, pre - t, (pre - t) / eq * 100, eq, why
mn = A * (1 - .2) ** 2
a, pre, t, pr, roe, eq, why = auction(6.8e8)
print(f"\n경매: 최저가 {man(mn)} · 보증금 {man(mn * .1)} · 취득세 등 {man(a)} · 세전 {man(pre)} · 양도세+지방 {man(t)} ({why})")
print(f"  세후 {man(pr)} · 자기자금 {man(eq)} 대비 {roe:.1f}%")
for tg in (0, 5, 10):   # auctionMaxBid: ROE 가 목표와 같아지는 입찰가(구간 [최저가×0.5, 시세×1.2], 허용 1,000원)
    lo, hi = max(1, A * .3) * .5, M * 1.2; f = lambda b: auction(b)[4] - tg
    while hi - lo > 1000:
        mid = (lo + hi) / 2
        if f(mid) * f(lo) <= 0: hi = mid
        else: lo = mid
    print(f"  목표 {tg:2d}% 최대 입찰가 {man((lo + hi) / 2)}")
print("  입찰가별: " + ", ".join(f"{man(b)} {man(auction(b)[3])} {auction(b)[4]:.1f}%" for b in (6e8, 7e8, 8e8, 9e8, 1e9)))
