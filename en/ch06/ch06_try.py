"""Chapter 6 hands-on 1: gap-investment costs and worst cases (assumed example values).
Ports acquisitionTax, brokerageFee, propertyTax (multi-home path) from tax_kr.js and gapRisk,
gapWorstCase from kr.js. Standard library only."""
import sys

BROKER_SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]
PROP_GEN = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]   # standard property-tax rates; assessment ratio 60%


def bracket(table, x):
    tax, lo = 0.0, 0.0
    for hi, r in table:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * r / 100
        if x <= top:
            break
        lo = top
    return tax


def acq_tax(price, houses=2, adjusted=False, area=84):  # no first-home relief (firstHome: false)
    sur = 8.0 if (houses == 2 and adjusted) or (houses == 3 and not adjusted) else \
        12.0 if (houses >= 3 and adjusted) or houses >= 4 else None
    rate = sur if sur is not None else 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
    edu_pct = (4.0 - 2) * 0.2 if sur is not None else rate * 0.1
    nong_pct = 0 if area <= 85 else ((rate - 2) * 0.1 if sur is not None else 0.2)
    return round(price * rate / 100), round(price * edu_pct / 100), round(price * nong_pct / 100)


def broker_sale(amount):
    row = next(r for r in BROKER_SALE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return round(fee), round(fee * 1.1)  # (cap before VAT, total with VAT), both from the unrounded fee


def property_tax(official):  # not a one-home household: base = official x 60%
    base = official * 0.6
    tax = bracket(PROP_GEN, base)
    return tax, base * 0.0014, tax * 0.2


def gap_risk(price, jeonse):
    return [(d, jeonse * d / 100) for d in (0, 10, 20)], (price - jeonse) / price * 100, jeonse / price * 100


def gap_worst(price, jeonse, loan, drop_price, drop_jeonse, houses=2, adjusted=False):
    cash_in = price - jeonse - loan + sum(acq_tax(price, houses, adjusted))  # brokerage and other costs are not included
    now = price * (1 - drop_price / 100)
    return now, jeonse * drop_jeonse / 100, now - loan - jeonse, cash_in


def man(x):  # KRW in millions, to the nearest KRW 10,000
    s, a = ("-" if x < 0 else ""), round(abs(x) / 1e4)
    return f"{s}{a / 100:,.2f}M"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    P, J = 5e8, 4e8
    tax, edu, nong = acq_tax(P)
    fee, fee_vat = broker_sale(P)
    print("Price 500M, jeonse 400M, no loan, 2 homes, not designated (KRW)")
    print(f"acquisition tax {man(tax)} + education {man(edu)} + rural {man(nong)},"
          f" broker {man(fee)} (with VAT {man(fee_vat)})")
    pt, city, pedu = property_tax(3.5e8)
    hold = pt + city + pedu
    print(f"holding tax (official 350M), won a year:\n  property {pt:,.0f} + urban {city:,.0f} + education {pedu:,.0f} = {hold:,.0f}")
    cash_book = P - J + tax + edu + fee
    print(f"own cash (hand formula, no VAT) {man(cash_book)}, with VAT {man(P - J + tax + edu + fee_vat)}")
    print("\nprice/2y  sale price  sale broker  net (hand)   on own cash")
    for ch in (10, 0, -10, -20):
        sale = P * (1 + ch / 100)
        sell_fee = broker_sale(sale)[0]
        net = (sale - P) - (tax + edu + fee) - hold * 2 - sell_fee
        print(f"  {ch:+4d}%   {man(sale):>11} {man(sell_fee):>8} {man(net):>14}   {net / cash_book * 100:+7.1f}%")
    rows, brk, ratio = gap_risk(P, J)
    print(f"\ngapRisk: jeonse ratio {ratio:.1f}%, price drop to the deposit {brk:.1f}%")
    print("  " + ", ".join(f"jeonse -{d}%: repay {man(v)}" for d, v in rows))
    for adj in (False, True):
        print(f"gapWorstCase ({'designated area' if adj else 'not designated'}):")
        for p, j in ((10, 10), (20, 10), (20, 20)):
            now, need, eq, ci = gap_worst(P, J, 0, p, j, adjusted=adj)
            print(f"  sale -{p}% jeonse -{j}%: value {man(now)}, repay {man(need)}, equity {man(eq)}, cashIn {man(ci)}")
