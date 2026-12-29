# ch18_try_b.py: recomputes the round table of the public sale screen (pubauction.html), the score and cash
# curve of the new-home sales screen (presale.html) and the defaults of the reconstruction screen (redev.html)
# with the formulas of kr.js. Standard library only. Rule values (rules_kr.json, as of 2026-11-11) are constants.
import sys
sys.stdout.reconfigure(encoding="utf-8")
def man(x):  # won -> "KRW n.nnM"
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return f"{s}KRW {m / 100:,.2f}M"

# ---- public sale: onbidDiscountPct = {perRound 10, floorPct 50}, deposit 10% ----
A = 1e9
print("public sale minimum price by failed rounds (minPriceAfter, onbid)")
for row in ((0, 1, 2, 3), (4, 5, 6, 8)):
    print("  " + ", ".join(f"{n}: {man(max(A * (1 - 10 / 100 * n), A * 50 / 100))}" for n in row))
# totals of the 2025 'all uses' row for seized property (kr_onbid_stats.json), compared with the averages
ap, lo, won = 1790438884914, 614570872000, 675571821005
print(f"  2025 seized property, all uses, ratios of totals:\n  winning/appraisal {won / ap * 100:.1f}% · minimum/appraisal {lo / ap * 100:.1f}% · winning/minimum {won / lo * 100:.1f}%"
      "\n  (the screen's average winning ratio is 57.09%, and 111.23% of the minimum bid)")

# ---- subscription score: presaleScoreHomeless / Dependents / Account (each [minimum, points]) ----
HOMELESS = [(y, 2 + 2 * y) for y in range(16)]                  # 0 years 2 points ... 15 years 32
DEPEND = [(k, 5 + 5 * k) for k in range(7)]                     # 0 people 5 points ... 6 people 35
ACCOUNT = [(0, 1), (0.5, 2)] + [(y, 2 + y) for y in range(1, 16)]  # 6 months 2, 1 year 3 ... 15 years 17
def up(tbl, x):                                                 # kr.js stepsUp: last value whose minimum x reaches
    v = tbl[0][1]
    for m, val in tbl:
        if x >= m: v = val
    return v
def score(h, d, a, sp=0):
    hl = 2 if h < 1 else up(HOMELESS, int(h)); dp = up(DEPEND, min(d, 6))
    acc = min(17, up(ACCOUNT, a) + (min(3, up(ACCOUNT, sp) * .5) if sp else 0))
    return hl, dp, acc, hl + dp + acc
print("\nscore (8 years without a home, 3 dependents, 10-year account):\n  homeless %d · dependents %d · account %d · total %d / 84" % score(8, 3, 10))
print("  with a 4-year spouse account: account %d (maximum 17) · total %d" % score(8, 3, 10, 4)[2:])
# the 'chance of winning' model of the animated screen reel_b/14_apply_score.html: applicant scores ~ N(38, 15)
import math
def chance(s, rate, mu=38, sd=15):
    if rate <= 1: return 1.0
    above = 1 - 0.5 * (1 + math.erf((s - mu) / sd / math.sqrt(2)))    # share of applicants above me
    return 1 / (1 + math.exp(math.log(max(1e-9, rate * above)) / .35))
for s in (50, 70):
    print(f"  model chance at {s} points: " + ", ".join(f"{r}:1 → {chance(s, r) * 100:.1f}%" for r in (2, 5, 46.44)))

# ---- new-home cash curve: 900M, down payment 10% (2 parts), interim 60% in 6 parts every 4 months with a 60% loan,
#      move-in at month 30, balance loan 300M ----
def cashflow(price=9e8, dep=10, itm=60, cnt=6, every=4, iloan=60, rate=4.88, bm=30, bloan=3e8, sv=1.2e8, ms=150e4, after=False):
    d, it = price * dep / 100, price * itm / 100; bal = price - d - it
    ev = [(0, "d", d / 2), (1, "d", d - d / 2)] + [(4 + k * every, "i", it / cnt) for k in range(cnt)] + [(bm, "b", bal)]
    cash, low, first, lb, curve = sv, sv, None, 0.0, []
    for m in range(bm + 1):
        out = 0.0
        for mm, kind, amt in ev:
            if mm != m: continue
            if kind == "i": lb += amt * iloan / 100; out += amt * (1 - iloan / 100)
            elif kind == "b": out += amt - min(amt, bloan)
            else: out += amt
        interest = lb * rate / 1200 if m > 0 else 0
        cash += (ms if m > 0 else 0) - out - (0 if after else interest)
        curve.append(cash); low = min(low, cash)
        if cash < 0 and first is None: first = m
    return d, it, bal, max(0, -low), first, curve, lb
d, it, bal, need, first, curve, lb = cashflow()
print(f"\nnew home: down {man(d)} / interim {man(it)} / balance {man(bal)}\n  first short in month {first} · largest shortfall {man(need)}")
print("  curve every 6 months (month: cash)")
for row in ((0, 6, 12, 18), (24, 30)):
    print("  " + ", ".join(f"{m}: {man(curve[m])}" for m in row))
print(f"  interim loan left at move-in {man(lb)} (the curve never repays it)")
print(f"  with interest deferred, largest shortfall {man(cashflow(after=True)[3])}")

# ---- reconstruction: prior 500M (of 50,000M), after 90,000M, cost 30,000M, unit 800M, bought 900M,
#      finance 4%, 8 years, value after move-in 1,800M, average excess gain 100M ----
LEVY = [(8e7, 0), (1.3e8, 10), (1.8e8, 20), (2.3e8, 30), (2.8e8, 40), (None, 50)]
def levy(g):
    tax, lo = 0.0, 0.0
    for hi, p in LEVY:
        top = float("inf") if hi is None else hi
        if g > lo: tax += (min(g, top) - lo) * p / 100
        if g <= top: break
        lo = top
    return tax
def redev(after=9e10, delay_input=0, prior=5e8, ptot=5e10, cost=3e10, unit=8e8, buy=9e8, fr=4, base=8, mkt=1.8e9, ex=1e8):
    pr = (after - cost) / ptot * 100; rv = prior * pr / 100; ct = unit - rv; lv = levy(ex)
    rows = []
    for dly in (0, 3, 6):
        dly += delay_input * 0                                      # as kr.js line 264: the entered delay times 0
        yrs = base + dly; fin = buy * fr / 100 * yrs; inv = buy + max(ct, 0) + fin + lv
        net = mkt + max(-ct, 0) - inv; rows.append((dly, yrs, fin, inv, net, net / inv * 100))
    return pr, rv, ct, lv, rows
pr, rv, ct, lv, rows = redev()
print(f"\nreconstruction: proportional rate {pr:.1f}% · rights value {man(rv)}\n  contribution {man(ct)} · levy {man(lv)}")
for dly, yrs, fin, inv, net, pct in rows:
    print(f"  delay +{dly}: {yrs} years · finance {man(fin)} · invested {man(inv)}\n    net {man(net)} · {pct:.1f}%")
print("  change in the after-project total: rate, contribution, net")
for x in (-20, -10, 0, 10, 20):
    r = redev(9e10 * (1 + x / 100))
    print(f"    {x:+d}%: {r[0]:.1f}%, {man(r[2])}, {man(r[4][0][4])}")
print(f"  with delayYears=2 the base net is still {man(redev(delay_input=2)[4][0][4])} (input delay ignored)")
