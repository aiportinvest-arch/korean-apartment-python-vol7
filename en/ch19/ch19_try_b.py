# ch19_try_b.py: compares the two ways of computing that the method screen calls verification.
# The site engine (bracketTax in rules.js) slices by band and adds; the independent calculation
# (cross_check_kr.py) uses progressive deductions. Band tables from rules_kr.json (as of 2026-11-11). Won.
import sys
sys.stdout.reconfigure(encoding="utf-8")
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]   # cgtBrackets
PROP = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]                                                # propTaxBrackets

def slice_tax(tbl, x):                     # engine: (min(x, upper) - lower) x rate, band by band
    tax, lo = 0.0, 0.0
    for hi, p in tbl:
        top = float("inf") if hi is None else hi
        if x > lo: tax += (min(x, top) - lo) * p / 100
        if x <= top: break
        lo = top
    return tax
def deductions(tbl):                       # deduction = sum of band floor x (this rate - previous rate)
    out, ded, prev, lo = [], 0.0, 0.0, 0.0
    for hi, p in tbl:
        ded += lo * (p - prev) / 100; out.append((hi, p, ded)); prev = p
        lo = hi if hi is not None else lo
    return out
def deduct_tax(tbl, x):                    # independent: x times the band rate, minus the deduction
    for hi, p, d in deductions(tbl):
        if hi is None or x <= hi: return x * p / 100 - d

print("capital gains basic rates, progressive deduction (KRW million)")
rows = [f"{p}% {d / 1e6:,.2f}" for _, p, d in deductions(CGT)]
for i in (0, 4): print("  " + ", ".join(rows[i:i + 4]))
print("property tax standard rates, progressive deduction (KRW)")
print("  " + ", ".join(f"{p}% {d:,.0f}" for _, p, d in deductions(PROP)))
print("  the same table as a 'base amount per band':")
for hi, _ in PROP[:-1]:
    print(f"    tax at KRW {hi / 1e6:,.0f}M: KRW {slice_tax(PROP, hi):,.0f}")

for name, tbl, top in (("capital gains", CGT, 2e9), ("property tax", PROP, 1.5e9)):
    xs = [top * k / 4000 for k in range(4001)]
    xs += [h + e for h, _ in tbl if h for e in (-1, 0, 1)]                     # boundaries, 1 won either side
    diff = max(abs(slice_tax(tbl, x) - deduct_tax(tbl, x)) for x in xs)
    print(f"{name}: {len(xs):,} points, largest difference KRW {diff:.6f}")

# is the tax continuous at the boundaries? (only the marginal rate changes, the tax does not jump)
print("tax at each boundary, and the increase for 1 won more (KRW)")
for h, _ in CGT[:-1]:
    a, b = slice_tax(CGT, h), slice_tax(CGT, h + 1)
    print(f"  {h / 1e6:>6,.0f}M: tax {a:>12,.0f}, +{b - a:.2f}")

# does the 600M-900M acquisition rate (price x 2 / 300M - 3)% join 1% and 3% at both ends?
rate = lambda p: 1.0 if p <= 6e8 else 3.0 if p > 9e8 else round((p / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
print("acquisition tax rate at the boundaries (price in KRW million)")
for row in ((6e8, 6e8 + 1e4, 7.5e8), (9e8 - 1e4, 9e8, 9e8 + 1e4)):
    print("  " + ", ".join(f"{p / 1e6:,.2f}: {rate(p):.4f}%" for p in row))
