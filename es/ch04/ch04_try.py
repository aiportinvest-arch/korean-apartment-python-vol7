"""Capítulo 4, ejercicio 1: cuatro calendarios de pago y la fórmula de equilibrio del libro principal (valores de ejemplo inventados).
payment y solve de engine.js y amortizeKr de kr.js, pasados a Python. Solo biblioteca estándar."""
import sys


def payment(L, rate_pct, n):
    i = rate_pct / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)


def solve(fn, target, lo, hi, tol=0.01):
    flo, fhi = fn(lo) - target, fn(hi) - target
    if flo * fhi > 0:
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


def amortize_kr(L, rate_pct, months, kind="annuity", grace=12, step_pct=4):
    i, rows, bal = rate_pct / 1200, [], L

    def push(pay, interest, principal):
        nonlocal bal
        bal = max(bal - principal, 0)
        rows.append((pay, interest, principal, bal))

    if kind == "annuity":
        M = payment(L, rate_pct, months)
        for _ in range(months):
            it = bal * i; push(M, it, min(M - it, bal))
    elif kind == "principal":
        P = L / months
        for _ in range(months):
            it = bal * i; push(P + it, it, P)
    elif kind == "grace":
        g = min(grace, months - 1); M = payment(L, rate_pct, months - g)
        for m in range(1, months + 1):
            it = bal * i
            push(it, it, 0) if m <= g else push(M, it, min(M - it, bal))
    else:  # graduated: la cuota sube step_pct% al año; buscar la primera cuota que deja saldo cero a los 30 años
        step = step_pct / 100

        def sim(P0):
            b = L
            for m in range(1, months + 1):
                b = b * (1 + i) - P0 * (1 + step) ** ((m - 1) // 12)
            return b
        P0 = solve(sim, 0, 0, L, 1e-6) or L / months
        for m in range(1, months + 1):
            P = P0 * (1 + step) ** ((m - 1) // 12); it = bal * i
            push(P, it, min(P - it, bal))
    return rows


def man(x):
    a = round(x / 1e4)
    return f"KRW {a / 100:,.2f}M"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L, YEARS, HOLD = 300_000_000, 30, 5
    print("Supuestos: préstamo KRW 300M, 30 años, venta a los 5 años, precio KRW 600M")
    for rate in (3.0, 4.0, 5.0):
        rows = amortize_kr(L, rate, YEARS * 12)
        interest5 = sum(r[1] for r in rows[:HOLD * 12])
        paid5 = sum(r[0] for r in rows[:HOLD * 12])
        cost = interest5 + 5_000_000 + 12_000_000 + 2_400_000  # fórmula del libro principal: interés + impuesto de tenencia 5M + costos de compra 12M + comisión de venta 2.4M
        print(f"  {rate:.1f}%: cuota KRW {rows[0][0]:,.0f}, pagado en 5 años {man(paid5)}"
              f" (interés {man(interest5)}, capital {man(paid5 - interest5)}), saldo a los 5 años {man(rows[HOLD * 12 - 1][3])},"
              f" costo (libro principal) {man(cost)} = {cost / 600_000_000 * 100:.1f}% del precio")

    print("\nPlan (4.0%, 30 años)        mes 1       mes 13   último mes  interés total")
    names = {"annuity": "Cuota fija", "principal": "Capital fijo", "grace": "12 de gracia", "graduated": "Creciente +4%"}
    for kind, nm in names.items():
        rows = amortize_kr(L, 4.0, YEARS * 12, kind)
        print(f"  {nm:<16} {rows[0][0]:>12,.0f} {rows[12][0]:>12,.0f} {rows[-1][0]:>12,.0f}"
              f"  {man(sum(r[1] for r in rows)):>13}  saldo {rows[-1][3]:,.0f}")


if __name__ == "__main__":
    main()
