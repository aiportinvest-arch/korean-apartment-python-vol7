# ch17_try_b.py — 전월세 화면(jeonse.html)과 세금·비용 화면(tax.html)의 기본 입력을 kr.js·tax_kr.js 식 그대로 다시 계산한다.
# 표준 라이브러리만 쓴다. 규칙표 값(rules_kr.json, 기준일 2026-11-11)은 상수로 옮겨 적었다. 금액은 원.
import sys
sys.stdout.reconfigure(encoding="utf-8")
def man(x):  # 원 → "N억 N만" (common.js krw 와 같은 반올림: 만원 단위, 0.5 는 올림)
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return s + (f"{m // 10000}억 {m % 10000:,}만" if m >= 10000 and m % 10000 else f"{m // 10000}억" if m >= 10000 else f"{m:,}만")

def bracket(tbl, x):  # rules.js bracketTax: [(상한, 세율%)] 구간을 잘라 더한다
    tax, lo = 0.0, 0.0
    for hi, p in tbl:
        top = float("inf") if hi is None else hi
        if x > lo: tax += (min(x, top) - lo) * p / 100
        if x <= top: break
        lo = top
    return tax
step = lambda tbl, x: max([v for m, v in tbl if x >= m] or [0])
PROP = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]; PROP1 = [(6e7, .05), (1.5e8, .1), (3e8, .2), (None, .35)]
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]
LTD_HOLD = [(3, 12), (4, 16), (5, 20), (6, 24), (7, 28), (8, 32), (9, 36), (10, 40)]
LTD_RES = [(2, 8), (3, 12), (4, 16), (5, 20), (6, 24), (7, 28), (8, 32), (9, 36), (10, 40)]
SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]
LEASE = [(5e7, .5, 2e5), (1e8, .4, 3e5), (6e8, .3, None), (1.2e9, .4, None), (1.5e9, .5, None), (None, .6, None)]
STAMP = [(1e7, 0), (3e7, 2e4), (5e7, 4e4), (1e8, 7e4), (1e9, 15e4), (None, 35e4)]

# ---- 전월세 (서울 기본값: 전세 5억 5,800만, 시세 10억 8,600만, R-ONE 전환율 5.33%, 기준금리 3.00%) ----
base = 3.00; cap = min(10.0, base + 2.0)                       # jeonseConversionCap
j, wd, cv = 5.58e8, 5e7, 5.33
wm = (j - wd) * cv / 100 / 12
print(f"월세 = (전세 − 보증금) × {cv}% ÷ 12 = {man(wm)}  · 법정 상한 {cap:.2f}%")
print("  전환율별: " + ", ".join(f"{x:.2f}% {man((j - wd) * x / 1200)}" for x in (cv - 1, cv, cv + 1)))
jl = j * 0.70                                                    # 전세 대출 70%, 금리 4.0%
jm = jl * 4.0 / 1200 + (j - jl) * base / 1200
wm2 = 130e4 + 5e7 * base / 1200
imp = 130e4 * 12 / (j - 5e7) * 100
print(f"임차인: 전세 월 {man(jm)} · 월세 월 {man(wm2)} · 차이 {man(wm2 - jm)} · 내재 전환율 {imp:.2f}%")
P, d = 10.86e8, 5.58e8
print(f"보증금 안전: 전세가율 {d / P * 100:.1f}% · 보증금과 같아지는 하락률 {(P - d) / P * 100:.1f}%")
inc = 150e4 * 12 + 1e8 * base / 100
print(f"임대인: 연 수입 {man(inc)} · 투입 {man(P - 1e8)} · 수익률 {inc / (P - 1e8) * 100:.2f}%")

# ---- 취득세: 8억 · 84㎡ · 1주택 · 비조정 ----
price = 8e8
rate = 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
tax = round(price * rate / 100); edu = round(price * rate * 0.1 / 100)
print(f"\n취득세 {rate}% = {man(tax)} · 지방교육세 {man(edu)} · 농특세 0(85㎡ 이하) · 합계 {man(tax + edu)}")

# ---- 보유세: 공시가격 9억 · 1세대 1주택 · 만 45세 · 3년 보유 ----
off = 9e8; fmv = 43 if off <= 3e8 else 44 if off <= 6e8 else 45   # propTaxFmvOneHome
pbase = off * fmv / 100
pt = bracket(PROP1 if off <= 9e8 else PROP, pbase)                  # 9억 이하면 특례세율
city, pedu = pbase * 0.14 / 100, pt * 0.2
jb_base = max(0, off - 12e8) * 0.6
print(f"재산세 과표 {man(pbase)} → 본세 {man(pt)} · 도시지역분 {man(city)} · 교육세 {man(pedu)} · 합계 {man(pt + city + pedu)}")
print(f"종부세 과표 {man(jb_base)} (공제 12억 이하라 과세 대상 아님)")

# ---- 양도세: 1세대 1주택 비과세 요건 충족, 5년 보유·5년 거주 ----
def cgt(sale, buy, exp, hold, res):
    gain = sale - buy - exp
    if sale <= 12e8: return gain, 0, 0, 0, 0
    tg = gain * (sale - 12e8) / sale                               # 12억 초과분 비율만 과세
    ltd = min(80, step(LTD_HOLD, hold) + (step(LTD_RES, res) if hold >= 3 else 0))
    b = max(0, tg * (1 - ltd / 100) - 2.5e6)
    t = bracket(CGT, b)
    return gain, tg, ltd, b, t
for sale in (12e8, 15e8):
    g, tg, ltd, b, t = cgt(sale, 8e8, 3e7, 5, 5)
    print(f"양도가 {man(sale)}: 차익 {man(g)} · 과세 차익 {man(tg)} · 장특 {ltd}% · 과표 {man(b)} · 양도세 {man(t)} + 지방 {man(t * .1)}")

# ---- 중개보수·인지세: 매매 8억, 전세 보증금 5억 ----
def fee(amount, table):
    row = next(r for r in table if r[0] is None or amount < r[0])
    raw = amount * row[1] / 100
    return round(raw if row[2] is None else min(raw, row[2])), row[1]
f, rt = fee(8e8, SALE); fl, rl = fee(5e8, LEASE)
st = next(t for hi, t in STAMP if hi is None or 8e8 <= hi)
print(f"매매 중개보수 {man(f)} (요율 {rt}%) + 부가세 {man(f * .1)} · 임대차 {man(fl)} (요율 {rl}%) · 인지세 {man(st)}")
