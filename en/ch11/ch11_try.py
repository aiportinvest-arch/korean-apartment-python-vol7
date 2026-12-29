"""Chapter 11: taxes and costs of buying and holding (acquisitionTax, propertyTax, jongbuTax, brokerageFee,
stampTax of tax_kr.js) with the standard library. Rule values are constants copied from rules_kr.json.
All example values are assumptions."""
import math

def bracket_tax(br, x):                      # rules.js bracketTax
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = math.inf if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax

def lookup(table, x):                        # rules.js lookup
    for hi, v in table:
        if hi is None or x <= hi:
            return v
    return table[-1][1]

def step(steps, x):                          # tax_kr.js stepLookup
    v = 0
    for mn, val in steps:
        if x >= mn:
            v = val
    return v

PROP_BR = [(60e6, 0.1), (150e6, 0.15), (300e6, 0.25), (None, 0.4)]
PROP_BR_ONE = [(60e6, 0.05), (150e6, 0.1), (300e6, 0.2), (None, 0.35)]
FMV_ONE = [(300e6, 43), (600e6, 44), (None, 45)]
JB_GEN = [(3e8, 0.5), (6e8, 0.7), (12e8, 1.0), (25e8, 1.3), (50e8, 1.5), (94e8, 2.0), (None, 2.7)]
JB_3P = [(3e8, 0.5), (6e8, 0.7), (12e8, 1.0), (25e8, 2.0), (50e8, 3.0), (94e8, 4.0), (None, 5.0)]
SALE_FEE = [(50e6, 0.6, 250000), (200e6, 0.5, 800000), (900e6, 0.4, None),
            (1200e6, 0.5, None), (1500e6, 0.6, None), (None, 0.7, None)]
STAMP = [(10e6, 0), (30e6, 20000), (50e6, 40000), (100e6, 70000), (1000e6, 150000), (None, 350000)]

def acq_rate(price):
    if price <= 600e6:
        return 1.0
    if price > 900e6:
        return 3.0
    return round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4

def acquisition_tax(price, area, houses=1, adjusted=False, temporary2=False):
    sur = None
    if houses == 2 and adjusted and not temporary2:
        sur = 8.0
    elif houses >= 3 and adjusted:
        sur = 12.0
    elif houses == 3 and not adjusted:
        sur = 8.0
    elif houses >= 4:
        sur = 12.0
    rate = sur if sur is not None else acq_rate(price)
    tax = round(price * rate / 100)
    edu = round(price * ((4.0 - 2) * 0.2 if sur is not None else rate * 0.1) / 100)
    nong = round(price * (((rate - 2) * 0.1 if sur is not None else 0.2) if area > 85 else 0) / 100)
    return rate, tax, edu, nong, tax + edu + nong        # first-home relief is not used here

def property_tax(official, one_home):
    special = one_home and official <= 900e6
    fmv = lookup(FMV_ONE, official) if one_home else 60
    base = official * fmv / 100
    tax = bracket_tax(PROP_BR_ONE if special else PROP_BR, base)
    return fmv, base, tax, base * 0.14 / 100, tax * 0.2

def jongbu_tax(prices, one_home, age=0, hold=0):
    total = sum(prices)
    ded = 1200e6 if one_home else 900e6
    base = max(0, total - ded) * 60 / 100
    calc = bracket_tax(JB_3P if len(prices) >= 3 else JB_GEN, base)
    pt = sum(property_tax(p, one_home and len(prices) == 1)[2] for p in prices)
    credit_prop = pt * (max(0, total - ded) / total if total else 0)
    after = max(0, calc - credit_prop)
    pct = min(80, step([(60, 20), (65, 30), (70, 40)], age) + step([(5, 20), (10, 40), (15, 50)], hold)) if one_home else 0
    tax = after * (1 - pct / 100)
    return base, calc, credit_prop, pct, tax, tax * 0.2

def brokerage(amount):
    row = SALE_FEE[-1]
    for r in SALE_FEE:
        if r[0] is None or amount < r[0]:
            row = r
            break
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return round(fee), round(fee * 1.1)

def stamp(amount):
    if amount <= 100e6:
        return 0
    return next(t for hi, t in STAMP if hi is None or amount <= hi)

def payment(L, rate_pct, n):                 # engine.js payment
    i = rate_pct / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)

def man(x):
    return f"{x / 1e6:,.4f}M"

if __name__ == "__main__":
    rate, tax, edu, nong, total = acquisition_tax(800e6, 84, 1, True)
    fee, fee_vat = brokerage(800e6)
    st = stamp(800e6)
    print(f"[buying] 800M, 84 m2, 1 home: rate {rate}%, acquisition {man(tax)}, education {man(edu)}, rural {man(nong)}, total {man(total)}")
    print(f"  brokerage {man(fee)} (with VAT {man(fee_vat)}), stamp tax {man(st)}")
    print(f"  buying costs: without VAT {man(total + fee + st)} / with VAT {man(total + fee_vat + st)}")
    loan = min(800e6 * 0.40, 600e6)
    m = payment(loan, 4.0, 360)
    print(f"[loan] LTV 40% {loan / 1e6:.0f}M, 4%, 30 years: monthly {man(m)}, yearly {man(m * 12)}, minimum income at DSR 40% {man(m * 12 / 0.4)}")
    print(f"  own cash = 800M - 320M + buying costs (with VAT) = {(800e6 - loan + total + fee_vat + st) / 1e6:.2f}M")
    for off in (600e6, 1500e6):
        fmv, base, t, city, e = property_tax(off, True)
        jb = jongbu_tax([off], True, age=45, hold=3)
        print(f"[holding] official {off / 1e6:.0f}M, 1 home: fair ratio {fmv}%, base {base / 1e6:.0f}M, property tax {man(t)}"
              f" + city {man(city)} + education {man(e)} = {man(t + city + e)}")
        print(f"  comprehensive: base {jb[0] / 1e6:.0f}M, gross {man(jb[1])}, property tax credit {man(jb[2])}, tax {man(jb[4])}, rural {man(jb[5])}")
    r2 = acquisition_tax(800e6, 84, 2, True)
    print(f"[heavier rate] adjusted area, 2 homes, 800M: rate {r2[0]}%, acquisition {man(r2[1])}, education {man(r2[2])}, total {man(r2[4])}")
    r3 = acquisition_tax(1000e6, 120, 1, False)
    print(f"[over 85 m2] 1,000M, 120 m2: acquisition {man(r3[1])}, education {man(r3[2])}, rural {man(r3[3])}, total {man(r3[4])}")
