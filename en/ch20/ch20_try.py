"""Chapter 20 try it (1): affordability solved backwards, state page monthly cost, BRRRR.

payment, mortgageOption, solve, maxPrice, rental and brrrr of the US engine.js,
rewritten with the standard library only. Inputs are the defaults shown on screen
on 2026-12-20, all assumptions. Values from rules_us.json are copied as constants.
"""
CONFORMING = 832_750      # rules_us.json conformingLimit (2026, one unit)


def usd(v):                                       # negatives as on screen: -$318
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def payment(L, rate_pct, n):                      # engine.js payment()
    i = rate_pct / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)


def piti(price, down, rate, tax_pct, ins_yr, hoa=0.0, pmi_pct=0.0, term=30):
    """piti of mortgageOption(): P&I + property tax + insurance + HOA + PMI (under 20% down)."""
    L = price * (1 - down / 100)
    pi = payment(L, rate, term * 12)
    pmi = L * pmi_pct / 100 / 12 if down < 20 else 0.0
    return pi + price * tax_pct / 100 / 12 + ins_yr / 12 + hoa + pmi, pi, pmi, L


def solve(fn, target, lo, hi, tol=0.01):          # engine.js solve(): bisection
    flo = fn(lo) - target
    if flo * (fn(hi) - target) > 0:
        return None
    k = 0
    while k < 200 and hi - lo > tol:
        mid = (lo + hi) / 2
        f = fn(mid) - target
        if f * flo <= 0:
            hi = mid
        else:
            lo, flo = mid, f
        k += 1
    return (lo + hi) / 2


def max_price(budget, down, rate, tax, ins, hoa, pmi):   # engine.js maxPrice()
    return solve(lambda P: piti(P, down, rate, tax, ins, hoa, pmi)[0], budget, 1000, 20_000_000, 1)


def rental_cfbt(price, rent, vac, tax_yr, ins_yr, mgmt, maint, capex, down, rate, term):
    """rental() year 1: NOI and cash flow before tax (CFBT = NOI - annual debt service)."""
    gsr = rent * 12
    egi = gsr * (1 - vac / 100)
    opex = tax_yr + ins_yr + egi * mgmt / 100 + price * maint / 100 + gsr * capex / 100
    L = price * (1 - down / 100)
    ds = 12 * payment(L, rate, term * 12) if L > 0 else 0.0
    return egi - opex, ds, egi - opex - ds


def brrrr(x):                                     # engine.js brrrr()
    short = (x["price"] + x["rehab"]) * x["ltc"] / 100
    carry = x["hold"] * (short * x["short_rate"] / 1200 + x["tax_yr"] / 12
                         + x["ins_yr"] / 12 + x["util"])
    own_cash = x["price"] + x["buy_cost"] + x["rehab"] + carry - short
    recovered = x["arv"] * x["refi_ltv"] / 100 - short - x["refi_cost"]
    noi, ds, cfbt = rental_cfbt(x["arv"], x["rent"], x["vac"], x["tax_yr"], x["ins_yr"],
                                8, 1, 5, 100 - x["refi_ltv"], x["refi_rate"], 30)
    return dict(short=short, carry=carry, own_cash=own_cash, recovered=recovered,
                left=own_cash - recovered, rate=recovered / own_cash, cf=cfbt / 12)


if __name__ == "__main__":
    print("[Affordability] income $110,000, debts $600/mo, target DTI 36%, 10% down, TX tax 1.49%")
    budget = 110_000 / 12 * 36 / 100 - 600
    home = dict(tax=1.49, ins=1800, hoa=0, pmi=0.5)
    P = max_price(budget, 10, 7.11, **home)
    print(f"  housing budget ${budget:,.0f}/mo  max price ${P:,.0f}  loan at that price ${P * 0.9:,.0f}")
    for r in (6.11, 6.61, 7.11, 7.61, 8.11):
        p = max_price(budget, 10, r, **home)
        print(f"  rate {r:.2f}% → max price ${p:,.0f} (difference {p - P:+,.0f})")
    t, pi, pmi, L = piti(400_000, 10, 7.11, 1.49, 1800, 0, 0.5)
    m_inc = 110_000 / 12
    print(f"  $400,000 check: housing ${t:,.0f}/mo (PMI ${pmi:,.0f}), housing/income {t / m_inc * 100:.1f}%,"
          f" all debts/income {(t + 600) / m_inc * 100:.1f}%, loan ${L:,.0f} / limit ${CONFORMING:,}")

    print("[State page table 03] California median home $734,700, tax 0.697%, median income $99,122")
    v = 734_700
    for r in (7.11, 6.24):
        pi = payment(v * 0.8, r, 360)
        tax = v * 0.697 / 100 / 12
        print(f"  rate {r}%: P&I ${pi:,.0f} + property tax ${tax:,.0f} = ${pi + tax:,.0f}"
              f" ({(pi + tax) * 12 / 99_122 * 100:.0f}% of income)")

    print("[BRRRR] Ohio defaults, property tax = ARV x 1.31%")
    x = dict(price=150_000, buy_cost=4_500, rehab=40_000, hold=6, ltc=80, short_rate=11,
             tax_yr=240_000 * 1.31 / 100, ins_yr=1_400, util=150, arv=240_000, refi_ltv=75,
             refi_cost=5_000, refi_rate=7.11 + 0.75, rent=1_920, vac=6)
    b = brrrr(x)
    print(f"  short loan ${b['short']:,.0f}, holding ${b['carry']:,.0f}, cash in ${b['own_cash']:,.0f},\n"
          f"  cash back ${b['recovered']:,.0f}, cash left ${b['left']:,.0f},"
          f" recovery {b['rate'] * 100:.0f}%, cash flow {usd(b['cf'])}/mo")
    sc = [("Your inputs", {}), ("ARV -10%", {"arv": 216_000}), ("ARV -20%", {"arv": 192_000}),
          ("Repairs +20%", {"rehab": 48_000}), ("Repairs +40%", {"rehab": 56_000}),
          ("3 more months", {"hold": 9}), ("6 more months", {"hold": 12}),
          ("Refi 70% LTV", {"refi_ltv": 70}), ("Refi rate +1pp", {"refi_rate": 8.86})]
    rows = sorted(((k, brrrr({**x, **o})) for k, o in sc), key=lambda z: z[1]["rate"])
    for k, r in rows:
        print(f"  {k:<14} back {usd(r['recovered']):>8}  left {usd(r['left']):>8}"
              f"  recovery {r['rate'] * 100:>4.0f}%  mo {usd(r['cf']):>5}")
