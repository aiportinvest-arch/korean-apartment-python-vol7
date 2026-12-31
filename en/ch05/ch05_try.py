"""Chapter 5 hands-on: seven lease functions and the screen's signal rule (assumed example values).
Ports conversionCapPct·jeonseToWolse·wolseToJeonse·impliedConversionPct·tenantCompare·depositSafety·landlordYield from kr.js,
brokerageFee (lease) from tax_kr.js, and the 80%/90% signal and price-drop formula from jeonse.html. Standard library only."""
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


def signal(risk_pct):  # jeonse.html line 72
    return "danger" if risk_pct >= 90 else "caution" if risk_pct >= 80 else "relatively safe"


def landlord_yield(price, deposit, monthly, deposit_rate, vacancy_months=0):
    income = monthly * max(0, 12 - vacancy_months) + deposit * deposit_rate / 100
    invested = price - deposit
    return income, invested, income / invested * 100 if invested > 0 else None


def broker_lease(deposit, monthly):  # base = deposit + rent x 100 (x 70 if under KRW 50M), fee before VAT
    amount = deposit + monthly * 100
    if amount < 5e7:
        amount = deposit + monthly * 70
    row = next(r for r in BROKER_LEASE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return amount, round(fee), round(fee * 1.1)


def man(x, d=0):  # KRW in millions
    return f"KRW {x / 1e6:,.{d + 2}f}M".replace(".00M", "M")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cap = conversion_cap(3.00)
    print(f"[1] Legal conversion-rate cap = min({CAP_MAX:.0f}%, policy rate 3.00% + {CAP_SPREAD:.0f}%p) = {cap:.1f}%")
    for cv in (cap - 1, cap, cap + 1):  # the screen's +/-1%p table
        print(f"    jeonse 300M -> 50M deposit + rent, rate {cv:.2f}%: KRW {jeonse_to_wolse(3e8, 5e7, cv):,.0f} a month")
    print(f"    50M deposit + 0.9M rent -> jeonse at 5.0% {man(wolse_to_jeonse(5e7, 9e5, cap))},"
          f" implied rate {implied_pct(3e8, 5e7, 9e5):.2f}%")
    print("[2] jeonse 300M (loan 200M at 4.0%) vs 50M deposit + 0.9M rent, savings 2.5%")
    for ratio, label in ((200 / 300 * 100, "loan ratio 66.666...% (exactly 200M)"), (66.67, "loan ratio 66.67% (screen input)")):
        j_m, w_m, diff, imp = tenant_compare(3e8, 5e7, 9e5, ratio, 4.0, 2.5)
        print(f"    {label}:\n      jeonse {j_m:,.0f}, rent {w_m:,.0f}, gap {diff:,.0f} won a month ({diff * 12:,.0f} a year)")
    print("[3] deposit 300M, senior debt 80M")
    for price in (4e8, 3.6e8):
        jr, rr = deposit_safety(price, 3e8, 8e7)
        drop = max(0, (price - 3e8 - 8e7) / price * 100)
        print(f"    price {man(price)}: jeonse ratio {jr:.1f}%, (senior+deposit)/price {rr:.1f}% -> {signal(rr)},"
              f" drop {drop:.1f}%")
    for senior in (0, 2e7, 6e7):
        rr = deposit_safety(4e8, 3e8, senior)[1]
        print(f"    price 400M, senior {man(senior) if senior else '0'}: {rr:.1f}% -> {signal(rr)}")
    print("[4] landlord: price 500M, deposit 50M, rent 1.0M, deposit return 2.5%")
    for vac in (0, 1):
        inc, inv, y = landlord_yield(5e8, 5e7, 1e6, 2.5, vac)
        print(f"    vacancy {vac} mo: income {man(inc)}, invested {man(inv)}, yield {y:.2f}%"
              f" (on price {inc / 5e8 * 100:.2f}%)")
    inc, inv, y = landlord_yield(4e8, 3e8, 0, 2.5)
    print(f"    400M home, jeonse 300M only: income {man(inc)}, invested {man(inv)}, yield {y:.2f}%")
    print("[brokerage fee cap, lease]")
    for dep, mon, label in ((3e8, 0, "jeonse 300M"), (5e7, 9e5, "50M + 0.9M rent"), (1e7, 5e5, "10M + 0.5M rent")):
        amount, fee, total = broker_lease(dep, mon)
        print(f"    {label}: base {man(amount)}, cap {man(fee)} (with VAT {man(total, 1)})")
