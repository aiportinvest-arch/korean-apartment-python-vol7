"""Práctica 2 del capítulo 6: gapInvest (impuesto anual de tenencia, renovación del jeonse cada 2 años, ganancia al vender)
y la cuadrícula de la pantalla (valores de ejemplo supuestos).
Pasa a Python gapInvest de kr.js, jongbuTax y capitalGainsTax (sin exención) de tax_kr.js.
Solo biblioteca estándar."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch06_try import acq_tax, bracket, broker_sale, property_tax, man  # noqa: E402

JB_GEN = [(3e8, .5), (6e8, .7), (1.2e9, 1.0), (2.5e9, 1.3), (5e9, 1.5), (9.4e9, 2.0), (None, 2.7)]
JB_3P = [(3e8, .5), (6e8, .7), (1.2e9, 1.0), (2.5e9, 2.0), (5e9, 3.0), (9.4e9, 4.0), (None, 5.0)]
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]
LTD_GENERAL = [(y, 2 * y) for y in range(3, 16)]  # 6% a los 3 años ... 30% a los 15


def jongbu(official, houses):  # deducción 900M, crédito del predial, sobretasa rural 20%
    if official <= 9e8:
        return 0.0
    calc = bracket(JB_3P if houses >= 3 else JB_GEN, (official - 9e8) * 0.6)
    credit = property_tax(official)[0] * (official - 9e8) / official
    return max(0, calc - credit) * 1.2


def cgt(sale, buy, expenses, hold_years, houses, adjusted):
    gain = sale - buy - expenses
    if gain <= 0:
        return 0.0
    sur = (30 if houses >= 3 else 20 if houses == 2 else 0) if adjusted else 0  # cgtSurchargeActive = true
    ltd = 0 if sur else max([v for y, v in LTD_GENERAL if hold_years >= y], default=0)
    base = max(0, gain * (1 - ltd / 100) - 2.5e6)
    tax = bracket(CGT, base) + base * sur / 100
    if hold_years < 1:
        tax = max(tax, base * 0.70)
    elif hold_years < 2:
        tax = max(tax, base * 0.60)
    return tax * 1.1  # impuesto local sobre la renta 10%


def npv(r_pct, flows):
    return sum(c / (1 + r_pct / 100) ** t for t, c in enumerate(flows))


def irr(flows):  # irr() de engine.js: % por periodo (un año), bisección en [-99, 1000]
    lo, hi = -99.0, 1000.0
    flo = npv(lo, flows)
    if flo * npv(hi, flows) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2; f = npv(mid, flows)
        if abs(f) < 1e-9:
            return mid
        if f * flo < 0:
            hi = mid
        else:
            lo, flo = mid, f
    return (lo + hi) / 2


def pct(x):  # como en la pantalla: "—" si no hay TIR
    return "—" if x is None else f"{x:+.2f}%"


def gap_invest(price, jeonse, years, growth, jeonse_growth=0.0, loan=0.0, rate=0.0, houses=2, adjusted=False, other=0.0, ratio=0.7):
    acq = sum(acq_tax(price, houses, adjusted)); buy_b = broker_sale(price)[1]
    cash_in = price - jeonse - loan + acq + buy_b + other
    flows, value, deposit = [-cash_in], price, jeonse
    for y in range(1, years + 1):
        off = value * ratio                     # impuesto sobre el valor al inicio del año
        flows.append(-(sum(property_tax(off)) + jongbu(off, houses) + loan * rate / 100))
        value *= 1 + growth / 100
        if y % 2 == 0:                          # el depósito cambia solo al renovar (sin flujo de caja)
            deposit *= (1 + jeonse_growth / 100) ** 2
    sell_b = broker_sale(value)[1]
    tax = cgt(value, price, acq + buy_b + other, years, houses, adjusted)
    proceeds = value - sell_b - loan - deposit - tax
    flows[years] += proceeds
    return dict(cash_in=cash_in, flows=flows, end=value, deposit=deposit, cgt=tax, proceeds=proceeds, irr=irr(flows))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    base = dict(price=5e8, jeonse=4e8, years=2, growth=0.0)
    r = gap_invest(**base)
    print(f"500M, jeonse 400M, 2 años, 0%/año (dinero en KRW): cashIn {man(r['cash_in'])}, TIR {pct(r['irr'])}")
    print(f"  flujos en unidades de KRW 10,000: {[round(f / 1e4) for f in r['flows']]}")
    print("\nCambio del precio en 2 años como tasa anual (motor: IVA del corredor, ganancia)")
    for ch in (10, 0, -10, -20):
        g = ((1 + ch / 100) ** 0.5 - 1) * 100
        r = gap_invest(**{**base, "growth": g})
        s = sum(r["flows"])
        print(f" {ch:+4d}% ({g:+.2f}%/año): suma {man(s):>8}, imp. {man(r['cgt']):>5}, s/ dinero {s / r['cash_in'] * 100:+6.1f}%,"
              f" TIR {pct(r['irr'])}")
    print("\nCuadrícula (suma de flujos): cambio anual del precio x tenencia 2, 2, 4 años")
    for g in (-10, -5, 0, 3, 5, 10):
        print(f"  {g:+3d}% " + "  ".join(f"{man(sum(gap_invest(**{**base, 'growth': g, 'years': y})['flows'])):>14}" for y in (2, 2, 4)))
    print("\nCambio anual del depósito al renovar (precio 0%)")
    for yrs, jg in ((2, -5), (2, 0), (4, -5), (4, 0), (4, 5)):
        r = gap_invest(**{**base, "years": yrs, "jeonse_growth": jg})
        print(f"  {yrs} a {jg:+d}%: depósito a devolver {man(r['deposit'])}, cobro neto {man(r['proceeds'])}, TIR {pct(r['irr'])}")
    for h, g in ((2, 0.0), (2, 5.0), (3, 5.0)):
        r = gap_invest(**{**base, "growth": g, "adjusted": True, "houses": h})
        print(f"Designada, {h} viv., 2 a, {g:+.0f}%/año: cashIn {man(r['cash_in'])}, imp. ganancia {man(r['cgt'])}, TIR {pct(r['irr'])}")
