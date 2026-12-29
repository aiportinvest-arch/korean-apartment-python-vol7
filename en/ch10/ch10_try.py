"""Chapter 10: the reconstruction and redevelopment scenario (kr.js redevelopment, tax_kr.js redevLevy)
rewritten with the standard library. All example values are assumptions. Amounts are in won (KRW)."""

# redevLevyBrackets of rules_kr.json: [upper bound (KRW), rate %], last bound None = no limit
LEVY_BRACKETS = [(80_000_000, 0), (130_000_000, 10), (180_000_000, 20),
                 (230_000_000, 30), (280_000_000, 40), (None, 50)]


def bracket_tax(brackets, x):
    """rules.js bracketTax: progressive tax over brackets"""
    tax, lo = 0.0, 0.0
    for hi, rate in brackets:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def redev_levy(avg_gain_per_member, members=1):
    return bracket_tax(LEVY_BRACKETS, avg_gain_per_member) * members


def redevelopment(s):
    prop = (s["afterTotal"] - s["totalCost"]) / s["priorTotal"] * 100
    right = s["priorAppraisal"] * prop / 100
    contrib = s["newUnitPrice"] - right          # positive = extra contribution, negative = refund
    levy = redev_levy(s.get("avgExcessGain", 0), 1)  # the screen always uses one member's share
    rows = []
    for delay in (0, 3, 6):                       # the engine does not use delayYears
        years = s["baseYears"] + delay
        finance = s["purchasePrice"] * s["financeRatePct"] / 100 * years  # simple interest
        invested = s["purchasePrice"] + max(contrib, 0) + finance + levy
        net = s["marketAfter"] + max(-contrib, 0) - invested
        rows.append((delay, years, finance, invested, net, net / invested * 100))
    return prop, right, contrib, levy, rows


def mil(x):
    return f"{x / 1e6:,.2f}M"


def show(title, s):
    prop, right, contrib, levy, rows = redevelopment(s)
    print(f"[{title}]")
    print(f"  ratio {prop:.2f}%, right value {mil(right)}, "
          f"{'contribution' if contrib >= 0 else 'refund'} {mil(abs(contrib))}, levy per member {levy / 1e6:,.0f}M")
    print("  delay years    finance      invested    net profit   return")
    for d, y, f, inv, net, pct in rows:
        print(f"  +{d}    {y:>3} {mil(f):>12} {mil(inv):>12} {mil(net):>12} {pct:>7.1f}%")
    return rows


DEFAULT = dict(priorAppraisal=500e6, priorTotal=500e8, afterTotal=900e8,
               totalCost=300e8, newUnitPrice=800e6, purchasePrice=900e6,
               financeRatePct=4, baseYears=8, marketAfter=1800e6, avgExcessGain=100e6)
CASE = dict(priorAppraisal=600e6, priorTotal=700e8, afterTotal=1200e8, totalCost=400e8,
            newUnitPrice=900e6, purchasePrice=800e6, financeRatePct=4, baseYears=8,
            marketAfter=1200e6, avgExcessGain=200e6)

show("screen defaults", DEFAULT)
rows = show("example case: before 70,000M, after 120,000M, cost 40,000M", CASE)
print(f"  change in net profit per 3 years of delay: {mil(rows[1][4] - rows[0][4])} (= 800M x 4% x 3 years)")

print("[levy table: average excess gain per member -> levy per member]")
for g in (80e6, 100e6, 130e6, 200e6, 300e6):
    print(f"  {g / 1e6:.0f}M -> {redev_levy(g) / 1e6:,.0f}M")

print("[change in the total value after the project (example case)]")
for d in (-20, -10, 0, 10, 20):
    p, _, c, _, r = redevelopment({**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)})
    print(f"  {d:+d}%: ratio {p:.1f}%, contribution {mil(c)}, base-period net {mil(r[0][4])}")

p2, _, c2, _, _ = redevelopment({**CASE, "totalCost": 500e8})
print(f"[cost 50,000M] ratio {p2:.1f}%, contribution {mil(c2)}")
