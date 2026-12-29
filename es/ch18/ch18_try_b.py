# ch18_try_b.py: recalcula la tabla de rondas de la venta pública (pubauction.html), los puntos y la curva de
# efectivo de la preventa (presale.html) y los valores iniciales de la reconstrucción (redev.html) con las
# fórmulas de kr.js. Solo biblioteca estándar. Las reglas (rules_kr.json, al 2026-11-11) son constantes.
import sys
sys.stdout.reconfigure(encoding="utf-8")
def man(x):  # won -> "KRW n.nnM"
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return f"{s}KRW {m / 100:,.2f}M"

# ---- venta pública: onbidDiscountPct = {perRound 10, floorPct 50}, depósito 10% ----
A = 1e9
print("venta pública: precio mínimo por rondas desiertas (minPriceAfter, onbid)")
for row in ((0, 1, 2, 3), (4, 5, 6, 8)):
    print("  " + ", ".join(f"{n}: {man(max(A * (1 - 10 / 100 * n), A * 50 / 100))}" for n in row))
# totales de la fila 2025 'todos los usos' de bienes embargados (kr_onbid_stats.json), frente a los promedios
ap, lo, won = 1790438884914, 614570872000, 675571821005
print(f"  embargados 2025, todos los usos, razones de totales:\n  adjudicación/avalúo {won / ap * 100:.1f}% · mínimo/avalúo {lo / ap * 100:.1f}% · adjudicación/mínimo {won / lo * 100:.1f}%"
      "\n  (promedio de la pantalla: 57.09% del avalúo y 111.23% del mínimo)")

# ---- puntos de sorteo: presaleScoreHomeless / Dependents / Account (cada uno [mínimo, puntos]) ----
HOMELESS = [(y, 2 + 2 * y) for y in range(16)]                  # 0 años 2 puntos ... 15 años 32
DEPEND = [(k, 5 + 5 * k) for k in range(7)]                     # 0 personas 5 puntos ... 6 personas 35
ACCOUNT = [(0, 1), (0.5, 2)] + [(y, 2 + y) for y in range(1, 16)]  # 6 meses 2, 1 año 3 ... 15 años 17
def up(tbl, x):                                                 # stepsUp de kr.js: último valor cuyo mínimo alcanza x
    v = tbl[0][1]
    for m, val in tbl:
        if x >= m: v = val
    return v
def score(h, d, a, sp=0):
    hl = 2 if h < 1 else up(HOMELESS, int(h)); dp = up(DEPEND, min(d, 6))
    acc = min(17, up(ACCOUNT, a) + (min(3, up(ACCOUNT, sp) * .5) if sp else 0))
    return hl, dp, acc, hl + dp + acc
print("\npuntos (8 años sin vivienda, 3 dependientes, cuenta de 10 años):\n  sin vivienda %d · dependientes %d · cuenta %d · total %d / 84" % score(8, 3, 10))
print("  con cuenta del cónyuge de 4 años: cuenta %d (máximo 17) · total %d" % score(8, 3, 10, 4)[2:])
# modelo de 'probabilidad de ganar' de la pantalla animada reel_b/14_apply_score.html: puntos ~ N(38, 15)
import math
def chance(s, rate, mu=38, sd=15):
    if rate <= 1: return 1.0
    above = 1 - 0.5 * (1 + math.erf((s - mu) / sd / math.sqrt(2)))    # parte de solicitantes por encima
    return 1 / (1 + math.exp(math.log(max(1e-9, rate * above)) / .35))
for s in (50, 70):
    print(f"  modelo con {s} puntos: " + ", ".join(f"{r}:1 → {chance(s, r) * 100:.1f}%" for r in (2, 5, 46.44)))

# ---- curva de efectivo: 900M, inicial 10% (2 partes), intermedios 60% en 6 partes cada 4 meses con préstamo
#      de 60%, entrega en el mes 30, préstamo para el saldo 300M ----
def cashflow(price=9e8, dep=10, itm=60, cnt=6, every=4, iloan=60, rate=4.88, bm=30, bloan=3e8, sv=1.2e8, ms=150e4, after=False):
    d, it = price * dep / 100, price * itm / 100; bal = price - d - it
    ev = [(0, "d", d / 2), (1, "d", d - d / 2)] + [(4 + k * every, "i", it / cnt) for k in range(cnt)] + [(bm, "b", bal)]
    cash, low, first, lb, curve = sv, sv, None, 0.0, []
    for m in range(bm + 1):
        out = 0.0
        for mm, kind, amt in ev:
            if mm != m: continue
            if kind == "i": lb += amt * iloan / 100; out += amt * (1 - iloan / 100)
            elif kind == "b": out += amt - min(amt, bloan)
            else: out += amt
        interest = lb * rate / 1200 if m > 0 else 0
        cash += (ms if m > 0 else 0) - out - (0 if after else interest)
        curve.append(cash); low = min(low, cash)
        if cash < 0 and first is None: first = m
    return d, it, bal, max(0, -low), first, curve, lb
d, it, bal, need, first, curve, lb = cashflow()
print(f"\npreventa: inicial {man(d)} / intermedios {man(it)} / saldo {man(bal)}\n  primer faltante en el mes {first} · faltante máximo {man(need)}")
print("  curva cada 6 meses (mes: efectivo)")
for row in ((0, 6, 12, 18), (24, 30)):
    print("  " + ", ".join(f"{m}: {man(curve[m])}" for m in row))
print(f"  préstamo intermedio a la entrega {man(lb)} (la curva no lo paga)")
print(f"  con interés diferido, faltante máximo {man(cashflow(after=True)[3])}")

# ---- reconstrucción: avalúo 500M (de 50,000M), después 90,000M, costo 30,000M, unidad 800M, compra 900M,
#      financiamiento 4%, 8 años, valor tras la entrega 1,800M, ganancia excedente media 100M ----
LEVY = [(8e7, 0), (1.3e8, 10), (1.8e8, 20), (2.3e8, 30), (2.8e8, 40), (None, 50)]
def levy(g):
    tax, lo = 0.0, 0.0
    for hi, p in LEVY:
        top = float("inf") if hi is None else hi
        if g > lo: tax += (min(g, top) - lo) * p / 100
        if g <= top: break
        lo = top
    return tax
def redev(after=9e10, delay_input=0, prior=5e8, ptot=5e10, cost=3e10, unit=8e8, buy=9e8, fr=4, base=8, mkt=1.8e9, ex=1e8):
    pr = (after - cost) / ptot * 100; rv = prior * pr / 100; ct = unit - rv; lv = levy(ex)
    rows = []
    for dly in (0, 3, 6):
        dly += delay_input * 0                                      # como la línea 264 de kr.js: el atraso escrito por 0
        yrs = base + dly; fin = buy * fr / 100 * yrs; inv = buy + max(ct, 0) + fin + lv
        net = mkt + max(-ct, 0) - inv; rows.append((dly, yrs, fin, inv, net, net / inv * 100))
    return pr, rv, ct, lv, rows
pr, rv, ct, lv, rows = redev()
print(f"\nreconstrucción: tasa de proporcionalidad {pr:.1f}% · derecho {man(rv)}\n  aporte {man(ct)} · gravamen {man(lv)}")
for dly, yrs, fin, inv, net, pct in rows:
    print(f"  atraso +{dly}: {yrs} años · financ. {man(fin)} · desembolso {man(inv)}\n    neto {man(net)} · {pct:.1f}%")
print("  cambio del valor total después: tasa, aporte, neto")
for x in (-20, -10, 0, 10, 20):
    r = redev(9e10 * (1 + x / 100))
    print(f"    {x:+d}%: {r[0]:.1f}%, {man(r[2])}, {man(r[4][0][4])}")
print(f"  con delayYears=2 el neto base sigue en {man(redev(delay_input=2)[4][0][4])} (atraso ignorado)")
