"""Práctica del capítulo 5: siete funciones de arrendamiento y la regla de señal de la pantalla (valores de ejemplo supuestos).
Pasa a Python conversionCapPct·jeonseToWolse·wolseToJeonse·impliedConversionPct·tenantCompare·depositSafety·landlordYield de kr.js,
brokerageFee (arriendo) de tax_kr.js, y la señal 80%/90% y la fórmula de caída de jeonse.html. Solo biblioteca estándar."""
import sys

CAP_SPREAD, CAP_MAX = 2.0, 10.0                     # rules_kr.json jeonseConversionCap
BROKER_LEASE = [(5e7, .5, 2e5), (1e8, .4, 3e5), (6e8, .3, None), (1.2e9, .4, None), (1.5e9, .5, None), (None, .6, None)]


def conversion_cap(base_pct):
    return min(CAP_MAX, base_pct + CAP_SPREAD)


def jeonse_to_wolse(jeonse, wolse_deposit, rate_pct):
    return (jeonse - wolse_deposit) * rate_pct / 100 / 12


def wolse_to_jeonse(wolse_deposit, monthly, rate_pct):
    return wolse_deposit + monthly * 12 / (rate_pct / 100)


def implied_pct(jeonse, wolse_deposit, monthly):
    return monthly * 12 / (jeonse - wolse_deposit) * 100 if jeonse - wolse_deposit > 0 else None


def tenant_compare(jeonse, wolse_deposit, wolse_monthly, loan_ratio, loan_rate, deposit_rate):
    j_loan = jeonse * loan_ratio / 100
    j_m = j_loan * loan_rate / 1200 + (jeonse - j_loan) * deposit_rate / 1200
    w_m = wolse_monthly + wolse_deposit * deposit_rate / 1200
    return j_m, w_m, w_m - j_m, implied_pct(jeonse, wolse_deposit, wolse_monthly)


def deposit_safety(price, deposit, senior=0):
    return deposit / price * 100, (senior + deposit) / price * 100


def signal(risk_pct):  # línea 72 de jeonse.html
    return "peligro" if risk_pct >= 90 else "precaución" if risk_pct >= 80 else "relativamente seguro"


def landlord_yield(price, deposit, monthly, deposit_rate, vacancy_months=0):
    income = monthly * max(0, 12 - vacancy_months) + deposit * deposit_rate / 100
    invested = price - deposit
    return income, invested, income / invested * 100 if invested > 0 else None


def broker_lease(deposit, monthly):  # base = depósito + renta x 100 (x 70 si es menor de KRW 50M), comisión sin IVA
    amount = deposit + monthly * 100
    if amount < 5e7:
        amount = deposit + monthly * 70
    row = next(r for r in BROKER_LEASE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return amount, round(fee), round(fee * 1.1)


def man(x, d=0):  # KRW en millones
    return f"KRW {x / 1e6:,.{d + 2}f}M".replace(".00M", "M")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cap = conversion_cap(3.00)
    print(f"[1] Tope legal de la tasa de conversión = min({CAP_MAX:.0f}%, tasa oficial 3.00% + {CAP_SPREAD:.0f} pp) = {cap:.1f}%")
    for cv in (cap - 1, cap, cap + 1):  # la tabla +/-1 pp de la pantalla
        print(f"    jeonse 300M -> depósito 50M + renta, tasa {cv:.2f}%: KRW {jeonse_to_wolse(3e8, 5e7, cv):,.0f} al mes")
    print(f"    depósito 50M + renta 0.9M -> jeonse al 5.0% {man(wolse_to_jeonse(5e7, 9e5, cap))},"
          f" tasa implícita {implied_pct(3e8, 5e7, 9e5):.2f}%")
    print("[2] jeonse 300M (préstamo 200M al 4.0%) vs depósito 50M + renta 0.9M, ahorro 2.5%")
    for ratio, label in ((200 / 300 * 100, "préstamo 66.666...% (200M exactos)"), (66.67, "préstamo 66.67% (dato en pantalla)")):
        j_m, w_m, diff, imp = tenant_compare(3e8, 5e7, 9e5, ratio, 4.0, 2.5)
        print(f"    {label}:\n      jeonse {j_m:,.0f}, renta {w_m:,.0f}, diferencia {diff:,.0f} wones al mes ({diff * 12:,.0f} al año)")
    print("[3] depósito 300M, deuda previa 80M")
    for price in (4e8, 3.6e8):
        jr, rr = deposit_safety(price, 3e8, 8e7)
        drop = max(0, (price - 3e8 - 8e7) / price * 100)
        print(f"    precio {man(price)}: ratio jeonse {jr:.1f}%, (deuda+depósito)/precio {rr:.1f}% -> {signal(rr)},"
              f" caída {drop:.1f}%")
    for senior in (0, 2e7, 6e7):
        rr = deposit_safety(4e8, 3e8, senior)[1]
        print(f"    precio 400M, deuda previa {man(senior) if senior else '0'}: {rr:.1f}% -> {signal(rr)}")
    print("[4] arrendador: precio 500M, depósito 50M, renta 1.0M, rend. del depósito 2.5%")
    for vac in (0, 1):
        inc, inv, y = landlord_yield(5e8, 5e7, 1e6, 2.5, vac)
        print(f"    vacancia {vac} m: ingreso {man(inc)}, invertido {man(inv)}, rend. {y:.2f}%"
              f" (sobre precio {inc / 5e8 * 100:.2f}%)")
    inc, inv, y = landlord_yield(4e8, 3e8, 0, 2.5)
    print(f"    casa 400M, solo jeonse 300M: ingreso {man(inc)}, invertido {man(inv)}, rend. {y:.2f}%")
    print("[tope de comisión del corredor, arriendo]")
    for dep, mon, label in ((3e8, 0, "jeonse 300M"), (5e7, 9e5, "50M + renta 0.9M"), (1e7, 5e5, "10M + renta 0.5M")):
        amount, fee, total = broker_lease(dep, mon)
        print(f"    {label}: base {man(amount)}, tope {man(fee)} (con IVA {man(total, 1)})")
