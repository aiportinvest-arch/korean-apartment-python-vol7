"""Práctica 1 del capítulo 6: costos y peores casos de la inversión gap (valores de ejemplo supuestos).
Pasa a Python acquisitionTax, brokerageFee, propertyTax (varias viviendas) de tax_kr.js y gapRisk,
gapWorstCase de kr.js. Solo biblioteca estándar."""
import sys

BROKER_SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]
PROP_GEN = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]   # tasas estándar del predial; base imponible 60%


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


def acq_tax(price, houses=2, adjusted=False, area=84):  # sin alivio de primera vivienda (firstHome: false)
    sur = 8.0 if (houses == 2 and adjusted) or (houses == 3 and not adjusted) else \
        12.0 if (houses >= 3 and adjusted) or houses >= 4 else None
    rate = sur if sur is not None else 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
    edu_pct = (4.0 - 2) * 0.2 if sur is not None else rate * 0.1
    nong_pct = 0 if area <= 85 else ((rate - 2) * 0.1 if sur is not None else 0.2)
    return round(price * rate / 100), round(price * edu_pct / 100), round(price * nong_pct / 100)


def broker_sale(amount):
    row = next(r for r in BROKER_SALE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return round(fee), round(fee * 1.1)  # (tope sin IVA, total con IVA), ambos desde la comisión sin redondear


def property_tax(official):  # hogar con más de una vivienda: base = oficial x 60%
    base = official * 0.6
    tax = bracket(PROP_GEN, base)
    return tax, base * 0.0014, tax * 0.2


def gap_risk(price, jeonse):
    return [(d, jeonse * d / 100) for d in (0, 10, 20)], (price - jeonse) / price * 100, jeonse / price * 100


def gap_worst(price, jeonse, loan, drop_price, drop_jeonse, houses=2, adjusted=False):
    cash_in = price - jeonse - loan + sum(acq_tax(price, houses, adjusted))  # sin corredor ni otros costos
    now = price * (1 - drop_price / 100)
    return now, jeonse * drop_jeonse / 100, now - loan - jeonse, cash_in


def man(x):  # KRW en millones, redondeado a KRW 10,000
    s, a = ("-" if x < 0 else ""), round(abs(x) / 1e4)
    return f"{s}{a / 100:,.2f}M"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    P, J = 5e8, 4e8
    tax, edu, nong = acq_tax(P)
    fee, fee_vat = broker_sale(P)
    print("Precio 500M, jeonse 400M, sin préstamo, 2 viviendas, zona no designada (KRW)")
    print(f"adquisición {man(tax)} + educación {man(edu)} + rural {man(nong)},"
          f" corredor {man(fee)} (con IVA {man(fee_vat)})")
    pt, city, pedu = property_tax(3.5e8)
    hold = pt + city + pedu
    print(f"impuesto de tenencia (oficial 350M), wones al año:\n  predial {pt:,.0f} + urbano {city:,.0f} + educación {pedu:,.0f} = {hold:,.0f}")
    cash_book = P - J + tax + edu + fee
    print(f"dinero propio (a mano, sin IVA) {man(cash_book)}, con IVA {man(P - J + tax + edu + fee_vat)}")
    print("\nprec/2 a  prec. venta  corr. venta  neto (mano)  s/ dinero")
    for ch in (10, 0, -10, -20):
        sale = P * (1 + ch / 100)
        sell_fee = broker_sale(sale)[0]
        net = (sale - P) - (tax + edu + fee) - hold * 2 - sell_fee
        print(f"  {ch:+4d}%   {man(sale):>11} {man(sell_fee):>8} {man(net):>14}   {net / cash_book * 100:+7.1f}%")
    rows, brk, ratio = gap_risk(P, J)
    print(f"\ngapRisk: ratio jeonse {ratio:.1f}%, caída del precio hasta el depósito {brk:.1f}%")
    print("  " + ", ".join(f"jeonse -{d}%: devolver {man(v)}" for d, v in rows))
    for adj in (False, True):
        print(f"gapWorstCase ({'zona designada' if adj else 'zona no designada'}):")
        for p, j in ((10, 10), (20, 10), (20, 20)):
            now, need, eq, ci = gap_worst(P, J, 0, p, j, adjusted=adj)
            print(f"  venta -{p}% jeonse -{j}%: valor {man(now)}, devolver {man(need)}, capital {man(eq)}, cashIn {man(ci)}")
