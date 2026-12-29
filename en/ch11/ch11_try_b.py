"""Chapter 11 b: the capital gains tax on a sale (capitalGainsTax of tax_kr.js) rewritten and compared across
conditions. Rule values are constants copied from rules_kr.json. All example values are assumptions."""
import math

CGT_BR = [(14e6, 6), (50e6, 15), (88e6, 24), (150e6, 35), (300e6, 38), (500e6, 40), (1000e6, 42), (None, 45)]
LTD_GENERAL = [(y, 6 + 2 * (y - 3)) for y in range(3, 16)]          # 3 years 6% ... 15 years 30%
LTD_ONE_HOLD = [(y, 4 * y) for y in range(3, 11)]                    # 3 years 12% ... 10 years 40%
LTD_ONE_RES = [(2, 8)] + [(y, 4 * y) for y in range(3, 11)]          # 2 years 8%, 3 years 12% ... 10 years 40%
LIMIT, BASIC, LOCAL = 1200e6, 2.5e6, 10
SHORT = {"lt1y": 70, "lt2y": 60}
SUR = {2: 20, 3: 30}


def bracket_tax(br, x):
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = math.inf if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def step(steps, x):
    v = 0
    for mn, val in steps:
        if x >= mn:
            v = val
    return v


def cgt(sale, buy, exp=0, hold=10, resid=10, houses=1, adjusted=False, one_home=True):
    gain = sale - buy - exp
    taxable = gain
    if one_home:
        if sale <= LIMIT:
            return dict(gain=gain, taxable=0, ltd=0, base=0, tax=0, total=0, how="exempt")
        taxable = gain * (sale - LIMIT) / sale                       # only the share above 1,200M is taxed
    if gain <= 0:
        return dict(gain=gain, taxable=0, ltd=0, base=0, tax=0, total=0, how="no gain")
    sur = SUR.get(min(houses, 3), 0) if adjusted else 0             # cgtSurchargeActive = true
    ltd = 0
    if not sur:
        if one_home:
            ltd = min(80, step(LTD_ONE_HOLD, hold) + (step(LTD_ONE_RES, resid) if hold >= 3 else 0))
        else:
            ltd = step(LTD_GENERAL, hold)
    base = max(0, taxable * (1 - ltd / 100) - BASIC)
    tax, how = bracket_tax(CGT_BR, base) + base * sur / 100, f"basic+{sur}%p" if sur else "basic"
    if hold < 1 and base * SHORT["lt1y"] / 100 > tax:
        tax, how = base * SHORT["lt1y"] / 100, "under 1 year 70%"
    elif 1 <= hold < 2 and base * SHORT["lt2y"] / 100 > tax:
        tax, how = base * SHORT["lt2y"] / 100, "under 2 years 60%"
    return dict(gain=gain, taxable=taxable, ltd=ltd, base=base, tax=tax, total=tax * (1 + LOCAL / 100), how=how)


def line(title, r):
    print(f"{title:<30} gain {r['gain'] / 1e6:,.0f}M taxable {r['taxable'] / 1e6:6,.2f}M deduct {r['ltd']:>2}%"
          f" base {r['base'] / 1e6:6,.2f}M tax {r['total'] / 1e6:7,.3f}M ({r['how']})")


if __name__ == "__main__":
    line("sold 1,500M, held+lived 10y", cgt(1500e6, 800e6))
    line("sold 1,200M (exempt limit)", cgt(1200e6, 800e6))
    line("sold 1,200M plus KRW 1", cgt(1200e6 + 1, 800e6))
    line("1,500M, held 5y, lived 0y", cgt(1500e6, 800e6, hold=5, resid=0))
    line("1,500M, held 5y, lived 5y", cgt(1500e6, 800e6, hold=5, resid=5))
    line("900M, adjusted, 2 homes, 5y", cgt(900e6, 600e6, hold=5, resid=0, houses=2, adjusted=True, one_home=False))
    line("900M, other area, 2 homes, 5y", cgt(900e6, 600e6, hold=5, resid=0, houses=2, adjusted=False, one_home=False))
    line("900M, adjusted, 3 homes, 5y", cgt(900e6, 600e6, hold=5, resid=0, houses=3, adjusted=True, one_home=False))
    line("900M, general, held 0.5y", cgt(900e6, 600e6, hold=0.5, resid=0, one_home=False))
    line("900M, general, held 1.5y", cgt(900e6, 600e6, hold=1.5, resid=0, one_home=False))
    print("\nSale at 1,500M: tax incl. local by years held = years lived")
    for y in (2, 3, 5, 8, 10):
        r = cgt(1500e6, 800e6, hold=y, resid=y)
        print(f"  {y:>2} years: deduction {r['ltd']:>2}%, {r['total'] / 1e6:7,.3f}M")
