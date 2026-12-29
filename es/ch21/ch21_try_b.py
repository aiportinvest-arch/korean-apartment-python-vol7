"""Capítulo 21, práctica (2): tres hipotecas, sensibilidad a la tasa (rateSens) y dos cálculos de mercado.

amortize, mortgageOption, pointsBreakeven, maxPrice y rateSens de engine.js, el panel 06 del tablero
de mercado y el indicador del mapa 'pago mensual como % del ingreso', con la biblioteca estándar.
Las entradas son los valores de pantalla del 2026-12-20 (Texas), todos supuestos.
"""
import math

PMI_AUTO, PMI_REQ = 0.78, 0.80          # rules_us.json pmiAutoLTV, pmiRequestLTV


def usd(v):
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def payment(L, rate, n):
    i = rate / 1200
    return L * i / (1 - (1 + i) ** -n)


def option(price, down, rate, years, tax=1.49, ins=1800, pmi=0.5, hold=7, points=0):
    L, n = price * (1 - down / 100), years * 12
    M, bal, cum, rows = payment(L, rate, n), L, 0.0, []
    for m in range(1, n + 1):
        it = bal * rate / 1200
        bal -= min(M - it, bal)
        cum += it
        rows.append((m, bal, cum))
    pmi_m = L * pmi / 100 / 12 if down < 20 else 0.0
    end = lambda r: next((m for m, b, _ in rows if b <= r * price), None) if pmi_m else None
    return dict(pi=M, piti=M + price * tax / 100 / 12 + ins / 12 + pmi_m, life=cum,
                hold_int=rows[hold * 12 - 1][2], hold_bal=rows[hold * 12 - 1][1],
                auto=end(PMI_AUTO), req=end(PMI_REQ), points=points * L / 100)


def solve(fn, target, lo, hi, tol=1.0):
    flo = fn(lo) - target
    for _ in range(200):
        if hi - lo <= tol:
            break
        mid = (lo + hi) / 2
        f = fn(mid) - target
        if f * flo <= 0:
            hi = mid
        else:
            lo, flo = mid, f
    return (lo + hi) / 2


if __name__ == "__main__":
    print("[Hipotecas] $400,000, inicial 10%, 7 años, impuesto 1.49%, seguro $1,800, PMI 0.5%")
    A = option(400_000, 10, 7.11, 30)
    B = option(400_000, 10, 6.45, 15)
    C = option(400_000, 10, 6.86, 30, points=1)
    for k, o in (("A 30 años 7.11%", A), ("B 15 años 6.45%", B), ("C 30a+1pto 6.86%", C)):
        print(f"  {k:<18} P&I {usd(o['pi'])}  total/mes {usd(o['piti'])}  interés total {usd(o['life'])}\n"
              f"    interés 7 años {usd(o['hold_int'])}  saldo año 7 {usd(o['hold_bal'])}"
              f"  fin del PMI {o['auto']}/{o['req']} meses")
    print(f"  costo de puntos {usd(C['points'])}, equilibrio {math.ceil(C['points'] / (A['pi'] - C['pi']))} meses")
    for k, o in (("tasa +1pp", option(400_000, 10, 8.11, 30)), ("precio +10%", option(440_000, 10, 7.11, 30)),
                 ("inicial 20%", option(400_000, 20, 7.11, 30))):
        print(f"  {k}: P&I {usd(o['pi'])} ({o['pi'] - A['pi']:+,.0f})")

    print("[Sensibilidad] presupuesto $3,200, vivienda $400,000, inicial 20%, cap rate 6%")
    for r in (5.11, 6.11, 7.11, 8.11, 9.11):
        pmax = solve(lambda P: option(P, 20, r, 30)["piti"], 3_200, 1000, 20_000_000)
        L = 320_000
        k = 12 * payment(L, r, 360) / L * 100
        print(f"  {r:.2f}%: precio máximo {usd(pmax)}, PITI con $400k {usd(option(400_000, 20, r, 30)['piti'])},\n"
              f"         constante del préstamo {k:.2f}%, diferencial {6 - k:+.2f}pp, DSCR {24_000 / (k / 100 * L):.2f}")

    print("[Tablero 06] $300,000 en 2021 Q2: índice FHFA de EE. UU. 509.50 → 719.87")
    print(f"  hoy {usd(300_000 * 719.87 / 509.50)} ({(719.87 / 509.50 - 1) * 100:+.1f}%)")
    v, tax, inc, rate = 734_700, 0.697, 99_122, 7.11
    pay = (payment(v * 0.8, rate, 360) + v * tax / 100 / 12) * 12 / inc * 100
    print(f"[Mapa] California: (P&I mensual + impuesto) ÷ ingreso = {pay:.1f}%")
