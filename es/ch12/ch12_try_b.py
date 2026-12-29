# ch12_try_b.py - impuesto al vender en EE. UU.: exclusión §121, ganancias apiladas, recaptura, NIIT
# Mismo orden de pasos que saleTax en tax_us.js. Año fiscal 2026; los casos son supuestos.

ORDINARY = {"mfj": [(24800, 10), (100800, 12), (211400, 22), (403550, 24), (512450, 32), (768700, 35), (None, 37)],
            "single": [(12400, 10), (50400, 12), (105700, 22), (201775, 24), (256225, 32), (640600, 35), (None, 37)]}
LTCG = {"mfj": [(98900, 0), (613700, 15), (None, 20)], "single": [(49450, 0), (545500, 15), (None, 20)]}
SEC121 = {"mfj": 500000, "single": 250000}
NIIT_TH = {"mfj": 250000, "single": 200000}
NIIT_RATE, RECAP_MAX, DEP_YEARS = 3.8, 25, 27.5


def bracket_tax(brackets, x):
    tax, lo = 0.0, 0
    for hi, rate in brackets:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def stacked(brackets, base, add):
    return bracket_tax(brackets, max(0, base) + max(0, add)) - bracket_tax(brackets, max(0, base))


def sale_tax(sale, sell_cost, basis, dep=0, income=0, filing="mfj", primary=False):
    gain = sale - sell_cost - (basis - dep)
    if gain <= 0:
        return dict(gain=gain, recapture=0, excluded=0, ltcg=0, recap_tax=0, ltcg_tax=0, niit=0, total=0)
    recapture = min(dep, gain)
    other = gain - recapture
    excluded = min(other, SEC121[filing]) if primary else 0
    ltcg = other - excluded
    ob = ORDINARY[filing]
    top24 = ob[3][0]
    xcap = max(income, min(top24, income + recapture))
    recap_tax = (bracket_tax(ob, xcap) - bracket_tax(ob, income)) + (income + recapture - xcap) * RECAP_MAX / 100
    ltcg_tax = stacked(LTCG[filing], income + recapture, ltcg)
    taxable = recapture + ltcg
    niit = min(taxable, max(0, income + taxable - NIIT_TH[filing])) * NIIT_RATE / 100
    return dict(gain=gain, recapture=recapture, excluded=excluded, ltcg=ltcg,
                recap_tax=recap_tax, ltcg_tax=ltcg_tax, niit=niit, total=recap_tax + ltcg_tax + niit)


def usd(x):
    return f"${x:,.0f}"


if __name__ == "__main__":
    print("[casa habitada] compra $600,000, venta $900,000, sin costo de venta (supuesto)")
    for filing, income in (("mfj", 150000), ("single", 100000), ("single", 180000), ("single", 30000)):
        t = sale_tax(900000, 0, 600000, income=income, filing=filing, primary=True)
        print(f"  {'conjunta' if filing == 'mfj' else 'individual'}, otro ingreso {usd(income)}:\n    excluido {usd(t['excluded'])}, gravable {usd(t['ltcg'])},"
              f"\n    imp. ganancia {usd(t['ltcg_tax'])}, NIIT {usd(t['niit'])}, total {usd(t['total'])}")
    t = sale_tax(900000, 54000, 600000, income=150000, filing="mfj", primary=True)
    print(f"  con 6% de costo de venta (conjunta): ganancia {usd(t['gain'])}, total {usd(t['total'])}")

    print("\n[alquiler vendido a los 10 años] precio $600,000, terreno 20%,\n  cierre $9,000, +4.14% anual, costo de venta 6%")
    building = 600000 * 0.8 + 9000
    dep_yr = building / DEP_YEARS
    sale = 600000 * 1.0414 ** 10
    print(f"  base del edificio {usd(building)}, depreciación {usd(dep_yr)}/año,"
          f"\n  10 años {usd(dep_yr * 10)}, precio de venta {usd(sale)}")
    t = sale_tax(sale, sale * 0.06, 609000, dep=dep_yr * 10, income=150000, filing="mfj")
    for k, label in (("gain", "ganancia"), ("recapture", "recaptura"), ("ltcg", "gan. largo plazo"), ("recap_tax", "imp. recaptura"),
                     ("ltcg_tax", "imp. ganancia"), ("niit", "NIIT"), ("total", "total")):
        print(f"  {label:16} {usd(t[k])}")
    print(f"  tasa efectiva de recaptura {t['recap_tax'] / t['recapture'] * 100:.1f}% (máximo {RECAP_MAX}%)")
    bare = 480000 / DEP_YEARS
    print(f"  sin terreno ni cierre: {usd(bare)}/año, 10 años {usd(bare * 10)},"
          f"\n  techo del 25% {usd(bare * 10 * 0.25)}")
    for income in (0, 300000, 500000):
        t = sale_tax(sale, sale * 0.06, 609000, dep=dep_yr * 10, income=income, filing="mfj")
        print(f"  otro ingreso {usd(income):>8}: recaptura {usd(t['recap_tax'])},"
              f"\n         ganancia {usd(t['ltcg_tax'])}, NIIT {usd(t['niit'])}, total {usd(t['total'])}")
