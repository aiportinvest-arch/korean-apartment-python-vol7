# ch18_try.py: recomputes the gap investment screen (gap.html, Gyeonggi defaults) and the auction screen
# (auction.html defaults) with the formulas of kr.js and tax_kr.js. Standard library only. Rule values
# (rules_kr.json, as of 2026-11-11) are constants. Amounts are in won.
import sys
sys.stdout.reconfigure(encoding="utf-8")
def man(x):  # won -> "KRW n.nnM" (rounds like krw on the screen: to 10,000 won, halves up)
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return f"{s}KRW {m / 100:,.2f}M"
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
LTD_GEN = [(y, 6 + 2 * (y - 3)) for y in range(3, 16)]            # ltdGeneral: 3 years 6% ... 15 years 30%
SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]

def acq(price, area=84):          # 2 homes, unrestricted area: no surcharge (acquisitionTax)
    rate = 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
    return round(price * rate / 100) + round(price * rate * 0.1 / 100) + (round(price * 0.2 / 100) if area > 85 else 0)
def broker(amount):               # brokerageFee(...).total: VAT included
    row = next(r for r in SALE if r[0] is None or amount < r[0]); raw = amount * row[1] / 100
    return round((raw if row[2] is None else min(raw, row[2])) * 1.1)
def cgt(sale, buy, exp, hold):    # multiple homes, unrestricted: no surcharge, general deduction, short-term test
    gain = sale - buy - exp
    if gain <= 0: return 0, "none"
    base = max(0, gain * (1 - step(LTD_GEN, hold) / 100) - 2.5e6)
    tax, why = bracket(CGT, base), "progressive"
    if hold < 1 and base * .7 > tax: tax, why = base * .7, "short1y"
    elif 1 <= hold < 2 and base * .6 > tax: tax, why = base * .6, "short2y"
    return tax * 1.1, why
def irr(flows):                   # engine.js irr: bisection over [-99%, 1000%]
    npv = lambda r: sum(c / (1 + r / 100) ** t for t, c in enumerate(flows))
    lo, hi = -99.0, 1000.0; flo = npv(lo)
    for _ in range(200):
        mid = (lo + hi) / 2; f = npv(mid)
        if abs(f) < 1e-9: return mid
        if f * flo < 0: hi = mid
        else: lo, flo = mid, f
    return (lo + hi) / 2

# ---- gap investment: Gyeonggi median price KRW 478M, jeonse KRW 320M, no loan, 2 homes, other 3M, 4 years ----
def gap(price, jeonse, g, years, other=3e6, ratio=0.7):
    a, b = acq(price), broker(price)
    cash = price - jeonse + a + b + other
    flows, value = [-cash], price
    for y in range(1, years + 1):
        off = value * ratio; base = off * 60 / 100                       # multiple homes: taxable ratio 60%
        pt = bracket(PROP, base); pt += base * .14 / 100 + pt * .2       # main tax + urban levy + education tax
        assert max(0, off - 9e8) == 0                                    # below the 900M deduction: no comprehensive tax
        flows.append(-pt); value *= 1 + g / 100
    t, _ = cgt(value, price, a + b + other, years)
    flows[years] += value - broker(value) - jeonse - t
    return cash, flows
P, J = 4.78e8, 3.2e8
cash, fl = gap(P, J, 0, 4)
print(f"gap: own cash {man(cash)} · jeonse ratio {J / P * 100:.1f}%\n  price drop to the deposit {(P - J) / P * 100:.1f}% · annual return {irr(fl):.4f}%")
print("  worst cases (price drop, new jeonse drop)")
for p, j in ((10, 10), (20, 10), (20, 20)):
    print(f"  −{p}%, −{j}%: equity {man(P * (1 - p / 100) - J)}, to repay {man(J * j / 100)}")
print("  grid: sum of flows, KRW million\n  per year      2 years    4 years    6 years")
for g in (-10, -5, 0, 3, 5, 10):
    print(f"  {g:+3d}%      " + "".join(f"{sum(gap(P, J, g, y)[1]) / 1e6:11,.2f}" for y in (2, 4, 6)))

# ---- auction: appraisal = market 1,000M, 2 failed rounds (20% each), bid 680M, eviction 5M, repair 20M,
#      6 months, selling cost 0.5% ----
A = M = 1e9
def auction(bid, hold_m=6, fixed=2.5e7):
    a = acq(bid); sell = M * .5 / 100
    t, why = cgt(M, bid, a + fixed + sell, hold_m / 12)
    pre = M - sell - (bid + a + fixed)                                  # no loan, so no interest
    eq = bid + a + fixed
    return a, pre, t, pre - t, (pre - t) / eq * 100, eq, why
mn = A * (1 - .2) ** 2
a, pre, t, pr, roe, eq, why = auction(6.8e8)
print(f"\nauction: minimum price {man(mn)} · deposit {man(mn * .1)}\n  acquisition taxes {man(a)} · pre-tax {man(pre)}\n  gains tax + local {man(t)} ({why})")
print(f"  after tax {man(pr)} · on own cash {man(eq)}: {roe:.1f}%")
for tg in (0, 5, 10):   # auctionMaxBid: the bid where ROE equals the target ([floor x 0.5, market x 1.2], 1,000 won)
    lo, hi = max(1, A * .3) * .5, M * 1.2; f = lambda b: auction(b)[4] - tg
    while hi - lo > 1000:
        mid = (lo + hi) / 2
        if f(mid) * f(lo) <= 0: hi = mid
        else: lo = mid
    print(f"  maximum bid for a {tg:2d}% target: {man((lo + hi) / 2)}")
print("  by bid: after-tax profit, return on own cash")
for b in (6e8, 7e8, 8e8, 9e8, 1e9):
    print(f"    {man(b):>14}  {man(auction(b)[3]):>13}  {auction(b)[4]:.1f}%")
