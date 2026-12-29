"""Capítulo 10: el escenario de reconstrucción y reurbanización (redevelopment de kr.js, redevLevy de tax_kr.js)
reescrito con la biblioteca estándar. Todos los valores de ejemplo son supuestos. Los montos están en wones (KRW)."""

# redevLevyBrackets de rules_kr.json: [límite superior (KRW), tasa %], último límite None = sin tope
LEVY_BRACKETS = [(80_000_000, 0), (130_000_000, 10), (180_000_000, 20),
                 (230_000_000, 30), (280_000_000, 40), (None, 50)]


def bracket_tax(brackets, x):
    """bracketTax de rules.js: impuesto progresivo por tramos"""
    tax, lo = 0.0, 0.0
    for hi, rate in brackets:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def redev_levy(avg_gain_per_member, members=1):
    return bracket_tax(LEVY_BRACKETS, avg_gain_per_member) * members


def redevelopment(s):
    prop = (s["afterTotal"] - s["totalCost"]) / s["priorTotal"] * 100
    right = s["priorAppraisal"] * prop / 100
    contrib = s["newUnitPrice"] - right          # positivo = aporte adicional, negativo = devolución
    levy = redev_levy(s.get("avgExcessGain", 0), 1)  # la pantalla usa siempre la parte de un socio
    rows = []
    for delay in (0, 3, 6):                       # el motor no usa delayYears
        years = s["baseYears"] + delay
        finance = s["purchasePrice"] * s["financeRatePct"] / 100 * years  # interés simple
        invested = s["purchasePrice"] + max(contrib, 0) + finance + levy
        net = s["marketAfter"] + max(-contrib, 0) - invested
        rows.append((delay, years, finance, invested, net, net / invested * 100))
    return prop, right, contrib, levy, rows


def mil(x):
    return f"{x / 1e6:,.2f}M"


def show(title, s):
    prop, right, contrib, levy, rows = redevelopment(s)
    print(f"[{title}]")
    print(f"  ratio {prop:.2f}%, valor del derecho {mil(right)}, "
          f"{'aporte' if contrib >= 0 else 'devolución'} {mil(abs(contrib))}, gravamen por socio {levy / 1e6:,.0f}M")
    print("  atraso años financiam.   invertido  ganancia neta  rend.")
    for d, y, f, inv, net, pct in rows:
        print(f"  +{d}    {y:>3} {mil(f):>12} {mil(inv):>12} {mil(net):>12} {pct:>7.1f}%")
    return rows


DEFAULT = dict(priorAppraisal=500e6, priorTotal=500e8, afterTotal=900e8,
               totalCost=300e8, newUnitPrice=800e6, purchasePrice=900e6,
               financeRatePct=4, baseYears=8, marketAfter=1800e6, avgExcessGain=100e6)
CASE = dict(priorAppraisal=600e6, priorTotal=700e8, afterTotal=1200e8, totalCost=400e8,
            newUnitPrice=900e6, purchasePrice=800e6, financeRatePct=4, baseYears=8,
            marketAfter=1200e6, avgExcessGain=200e6)

show("valores iniciales", DEFAULT)
rows = show("caso de ejemplo: antes 70,000M, después 120,000M, costo 40,000M", CASE)
print(f"  cambio de la ganancia neta por cada 3 años de atraso: {mil(rows[1][4] - rows[0][4])} (= 800M x 4% x 3 años)")

print("[tabla del gravamen: ganancia excedente media por socio -> gravamen por socio]")
for g in (80e6, 100e6, 130e6, 200e6, 300e6):
    print(f"  {g / 1e6:.0f}M -> {redev_levy(g) / 1e6:,.0f}M")

print("[cambio del valor total después del proyecto (caso de ejemplo)]")
for d in (-20, -10, 0, 10, 20):
    p, _, c, _, r = redevelopment({**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)})
    print(f"  {d:+d}%: ratio {p:.1f}%, aporte {mil(c)}, ganancia neta en el plazo base {mil(r[0][4])}")

p2, _, c2, _, _ = redevelopment({**CASE, "totalCost": 500e8})
print(f"[costo 50,000M] ratio {p2:.1f}%, aporte {mil(c2)}")
