"""Capítulo 10 b: puntos de equilibrio del cálculo de reconstrucción y dos hábitos del motor
(ignora delayYears y no usa el número de socios). Todos los valores son supuestos. Montos en wones (KRW)."""

LEVY = [(80_000_000, 0), (130_000_000, 10), (180_000_000, 20),
        (230_000_000, 30), (280_000_000, 40), (None, 50)]


def bracket_tax(br, x):
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def net_at(s, delay):
    """una línea de ganancia neta de run(delay) en kr.js"""
    prop = (s["afterTotal"] - s["totalCost"]) / s["priorTotal"] * 100
    contrib = s["newUnitPrice"] - s["priorAppraisal"] * prop / 100
    levy = bracket_tax(LEVY, s.get("avgExcessGain", 0))
    years = s["baseYears"] + delay + s.get("delayYears", 0) * 0   # el mismo '* 0' de kr.js:264
    invested = s["purchasePrice"] + max(contrib, 0) + s["purchasePrice"] * s["financeRatePct"] / 100 * years + levy
    return s["marketAfter"] + max(-contrib, 0) - invested, years, contrib


def bisect(f, lo, hi, n=100):
    flo = f(lo)
    for _ in range(n):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return (lo + hi) / 2


CASE = dict(priorAppraisal=600e6, priorTotal=700e8, afterTotal=1200e8, totalCost=400e8,
            newUnitPrice=900e6, purchasePrice=800e6, financeRatePct=4, baseYears=8,
            marketAfter=1200e6, avgExcessGain=200e6)

# 1) cambio del total posterior que deja en cero la ganancia neta del plazo base
d0 = bisect(lambda d: net_at({**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)}, 0)[0], -50, 50)
print(f"Cambio de equilibrio del total posterior: {d0:+.2f}%  (total {CASE['afterTotal'] * (1 + d0 / 100) / 1e6:,.0f}M)")

# 2) precio de mercado de equilibrio tras la entrega
m0 = bisect(lambda m: net_at({**CASE, "marketAfter": m}, 0)[0], 5e8, 30e8)
print(f"Precio de equilibrio tras la entrega: {m0 / 1e6:,.2f}M ({(m0 - CASE['marketAfter']) / 1e6:,.2f}M sobre los 1,200M supuestos)")

# 3) duración de equilibrio: cuánto tiempo siguen con ganancia los valores iniciales
DEFAULT = dict(priorAppraisal=500e6, priorTotal=500e8, afterTotal=900e8, totalCost=300e8,
               newUnitPrice=800e6, purchasePrice=900e6, financeRatePct=4, baseYears=8,
               marketAfter=1800e6, avgExcessGain=100e6)
y0 = bisect(lambda y: net_at({**DEFAULT, "baseYears": y}, 0)[0], 1, 60)
print(f"Los valores iniciales llegan al equilibrio a los {y0:.2f} años en total (base 8, margen de atraso {y0 - 8:.2f} años)")

# 4) rama de devolución: el valor del derecho supera el precio de la vivienda nueva
net, _, c = net_at({**CASE, "newUnitPrice": 600e6}, 0)
print(f"Precio de la vivienda nueva 600M: aporte {c / 1e6:,.2f}M (negativo = devolución), ganancia neta base {net / 1e6:,.2f}M")

# 5) pasar delayYears no cambia el plazo
print("Plazo de la primera fila con delayYears=3:", net_at({**CASE, "delayYears": 3}, 0)[1], "años")

# 6) número de socios: el motor usa una sola parte; el gravamen de toda la asociación no está en la pantalla
one = bracket_tax(LEVY, CASE["avgExcessGain"])
print(f"Gravamen por socio {one / 1e6:,.0f}M; con 1,000 socios {one * 1000 / 1e6:,.0f}M en total (no se muestra en pantalla)")
