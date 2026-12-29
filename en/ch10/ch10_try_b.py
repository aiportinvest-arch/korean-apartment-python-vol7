"""Chapter 10 b: break-even points of the reconstruction calculation and two habits of the engine
(delayYears ignored, member count unused). All values are assumptions. Amounts are in won (KRW)."""

LEVY = [(80_000_000, 0), (130_000_000, 10), (180_000_000, 20),
        (230_000_000, 30), (280_000_000, 40), (None, 50)]


def bracket_tax(br, x):
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def net_at(s, delay):
    """one net-profit line of run(delay) in kr.js"""
    prop = (s["afterTotal"] - s["totalCost"]) / s["priorTotal"] * 100
    contrib = s["newUnitPrice"] - s["priorAppraisal"] * prop / 100
    levy = bracket_tax(LEVY, s.get("avgExcessGain", 0))
    years = s["baseYears"] + delay + s.get("delayYears", 0) * 0   # the same '* 0' as kr.js:264
    invested = s["purchasePrice"] + max(contrib, 0) + s["purchasePrice"] * s["financeRatePct"] / 100 * years + levy
    return s["marketAfter"] + max(-contrib, 0) - invested, years, contrib


def bisect(f, lo, hi, n=100):
    flo = f(lo)
    for _ in range(n):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return (lo + hi) / 2


CASE = dict(priorAppraisal=600e6, priorTotal=700e8, afterTotal=1200e8, totalCost=400e8,
            newUnitPrice=900e6, purchasePrice=800e6, financeRatePct=4, baseYears=8,
            marketAfter=1200e6, avgExcessGain=200e6)

# 1) change in the after-project total that makes base-period net profit zero
d0 = bisect(lambda d: net_at({**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)}, 0)[0], -50, 50)
print(f"Break-even change in after-project total: {d0:+.2f}%  (total {CASE['afterTotal'] * (1 + d0 / 100) / 1e6:,.0f}M)")

# 2) break-even market price after move-in
m0 = bisect(lambda m: net_at({**CASE, "marketAfter": m}, 0)[0], 5e8, 30e8)
print(f"Break-even price after move-in: {m0 / 1e6:,.2f}M ({(m0 - CASE['marketAfter']) / 1e6:,.2f}M above the assumed 1,200M)")

# 3) break-even duration: how long the screen defaults stay in profit
DEFAULT = dict(priorAppraisal=500e6, priorTotal=500e8, afterTotal=900e8, totalCost=300e8,
               newUnitPrice=800e6, purchasePrice=900e6, financeRatePct=4, baseYears=8,
               marketAfter=1800e6, avgExcessGain=100e6)
y0 = bisect(lambda y: net_at({**DEFAULT, "baseYears": y}, 0)[0], 1, 60)
print(f"Screen defaults break even at {y0:.2f} years in total (base 8, room for delay {y0 - 8:.2f} years)")

# 4) refund branch: right value above the new-unit price
net, _, c = net_at({**CASE, "newUnitPrice": 600e6}, 0)
print(f"New-unit price 600M: contribution {c / 1e6:,.2f}M (negative = refund), base net profit {net / 1e6:,.2f}M")

# 5) passing delayYears leaves the period unchanged
print("First-row period with delayYears=3:", net_at({**CASE, "delayYears": 3}, 0)[1], "years")

# 6) member count: the engine uses one share only; the levy of the whole association is not on the screen
one = bracket_tax(LEVY, CASE["avgExcessGain"])
print(f"Levy per member {one / 1e6:,.0f}M; with 1,000 members {one * 1000 / 1e6:,.0f}M in all (not shown on screen)")
