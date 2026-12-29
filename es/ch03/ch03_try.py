"""Capítulo 3: maxLoan(), dsr(), maxLoanByDsr() de kr.js y la prueba del 'límite más bajo' de la pantalla de préstamo, reescritos con la biblioteca estándar.
Los valores se copian de loanLtvPct, loanMetroCap, dsrLimitPct y stressRatePct de rules_kr.json (revisado el 2026-11-11)."""
import math
LTV = {"regulated": 40, "nonRegulated": 70, "firstTime": 70}
METRO_CAP = [(1_500_000_000, 600_000_000), (2_500_000_000, 400_000_000), (None, 200_000_000)]   # [precio hasta, tope]
DSR_LIMIT, STRESS = 40, {"metroRegulated": 3.0, "other": 1.5}
EOK = 100_000_000

def lookup(table, x):                                   # lookup de rules.js: primera fila con x <= límite superior
    for hi, v in table:
        if hi is None or x <= hi: return v
    return table[-1][1]

def max_loan(price, regulated, metro, first=False, houses=0, dispose=False):
    pct = (LTV["firstTime"] if first else LTV["regulated"]) if regulated else LTV["nonRegulated"]
    by_ltv, cap, reasons = price * pct / 100, math.inf, []
    if metro or regulated:
        cap = lookup(METRO_CAP, price)
        if houses >= 2 or (houses == 1 and not dispose): cap, reasons = 0, ["noAdditionalPurchase"]
    return {"pct": pct, "byLtv": by_ltv, "cap": cap, "max": max(0, min(by_ltv, cap)), "reasons": reasons}

def payment(L, r, n):
    i = r / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)

def dsr(income, L, rate, years, stress=0.0, existing=0.0):   # anualidad: las primeras 12 cuotas son iguales
    new_annual = 12 * payment(L, rate + stress, years * 12)
    return new_annual, (existing + new_annual) / income * 100

def solve(fn, target, lo, hi, tol):                     # solve de engine.js: bisección, 200 pasos como máximo
    flo = fn(lo) - target
    if flo * (fn(hi) - target) > 0: return None
    for _ in range(200):
        if hi - lo <= tol: break
        mid = (lo + hi) / 2; f = fn(mid) - target
        if f * flo <= 0: hi = mid
        else: lo, flo = mid, f
    return (lo + hi) / 2

def max_loan_by_dsr(income, rate, years, stress=0.0, existing=0.0, limit=DSR_LIMIT):
    room = income * limit / 100 - existing
    if room <= 0: return 0
    return solve(lambda L: dsr(income, L, rate, years, stress, existing)[0], room, 0, 5e10, 1) or 0

def screen(price, income, loan, rate, years=30, metro=True, regulated=True, own=0, existing=0.0, dispose=False):
    ml = max_loan(price, regulated, metro, houses=own, dispose=dispose)
    st = STRESS["metroRegulated"] if metro and regulated else STRESS["other"]
    dm = max_loan_by_dsr(income, rate, years, st, existing)
    m = min(ml["max"], dm)
    which = ("DSR 40% es el menor" if m == dm and dm < ml["max"] else
             "el tope por precio es el menor" if ml["max"] == ml["cap"] and ml["cap"] < ml["byLtv"] else "LTV es el menor")
    return ml, st, dsr(income, loan, rate, years, st, existing)[1], dm, m, which

def won(x):
    man = round(x / 1e4); e, r = divmod(man, 10000)
    return ("KRW " + f"{man / 100:,.2f}".rstrip("0").rstrip(".") + "M") if man else "KRW 0"

if __name__ == "__main__":
    print("[Caso del capítulo 3 del libro principal] Seúl KRW 900M, ingreso KRW 80M, 30 años, tasa 4% + recargo de estrés 3 pp")
    ml, st, _, dm, m, which = screen(9 * EOK, 8000e4, 3.6 * EOK, 4.0)
    print(f"  LTV {ml['pct']}% -> {won(ml['byLtv'])}, tope por precio {won(ml['cap'])}, máximo por DSR 40% {won(dm)}")
    print(f"  límite = {won(m)} ({which})")
    for L in (3.6, 4.0, 4.5):
        print(f"  préstamo {won(L * EOK)}: DSR con estrés {dsr(8000e4, L * EOK, 4.0, 30, 3.0)[1]:.1f}%")
    print(f"  cuota mensual de KRW 360M: al 4.0% KRW {payment(3.6 * EOK, 4.0, 360):,.0f} / al 7.0% con estrés KRW {payment(3.6 * EOK, 7.0, 360):,.0f}")
    print("\n| Precio | LTV 40% | Tope por precio | Límite |\n|---:|---:|---:|---:|")
    for p in (9, 15, 15.01, 20, 25, 30):
        r = max_loan(p * EOK, True, True)
        print(f"| {won(p * EOK)} | {won(r['byLtv'])} | {won(r['cap'])} | {won(r['max'])} |")
    print("\n[Valores iniciales de préstamo] precio KRW 800M, préstamo KRW 400M, tasa 4.88%, ingreso KRW 90M, zona restringida de la capital, sin vivienda")
    cases = [("Valores iniciales", {}), ("Precio KRW 2,000M", {"price": 20 * EOK}), ("Ingreso KRW 50M", {"income": 5000e4}),
             ("Una vivienda, sin compromiso", {"own": 1}), ("Deuda previa KRW 40M al año", {"existing": 4000e4}),
             ("Ni capital ni restringida", {"metro": False, "regulated": False}), ("Capital, no restringida", {"regulated": False})]
    print("| Caso | Préstamo máximo | Veredicto | Tarjeta LTV | DSR | Límite DSR 40% |\n|---|---:|---|---:|---:|---:|")
    for name, kw in cases:
        a = dict(price=8 * EOK, income=9000e4, loan=4 * EOK, rate=4.88); a.update(kw)
        ml, st, d, dm, m, which = screen(**a)
        print(f"| {name} | {won(m)} | {which} | {won(ml['byLtv'])} | {d:.1f}% (+{st} pp) | {won(dm)} |")
