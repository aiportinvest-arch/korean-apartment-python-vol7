# ch17_try_b.py: recalcula los valores iniciales de la pantalla de alquiler (jeonse.html) y la de impuestos
# (tax.html) con las fórmulas de kr.js y tax_kr.js. Solo biblioteca estándar. Reglas (rules_kr.json, 2026-11-11):
# constantes. Montos en wones.
import sys
sys.stdout.reconfigure(encoding="utf-8")
def man(x):  # won -> "KRW n.nnM" (redondea como krw de common.js: a 10,000 won, medios hacia arriba)
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return f"{s}KRW {m / 100:,.2f}M"

def bracket(tbl, x):  # bracketTax de rules.js: [(límite superior, tasa %)], por tramos
    tax, lo = 0.0, 0.0
    for hi, p in tbl:
        top = float("inf") if hi is None else hi
        if x > lo: tax += (min(x, top) - lo) * p / 100
        if x <= top: break
        lo = top
    return tax
step = lambda tbl, x: max([v for m, v in tbl if x >= m] or [0])
PROP = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]; PROP1 = [(6e7, .05), (1.5e8, .1), (3e8, .2), (None, .35)]
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]
LTD_HOLD = [(3, 12), (4, 16), (5, 20), (6, 24), (7, 28), (8, 32), (9, 36), (10, 40)]
LTD_RES = [(2, 8), (3, 12), (4, 16), (5, 20), (6, 24), (7, 28), (8, 32), (9, 36), (10, 40)]
SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]
LEASE = [(5e7, .5, 2e5), (1e8, .4, 3e5), (6e8, .3, None), (1.2e9, .4, None), (1.5e9, .5, None), (None, .6, None)]
STAMP = [(1e7, 0), (3e7, 2e4), (5e7, 4e4), (1e8, 7e4), (1e9, 15e4), (None, 35e4)]

# ---- alquiler (Seúl: jeonse KRW 558M, precio KRW 1,086M, conversión R-ONE 5.33%, tasa base 3.00%) ----
base = 3.00; cap = min(10.0, base + 2.0)                       # tope de conversión de jeonse
j, wd, cv = 5.58e8, 5e7, 5.33
wm = (j - wd) * cv / 100 / 12
print(f"alquiler = (jeonse - depósito) x {cv}% / 12 = {man(wm)}  · tope legal {cap:.2f}%")
print("  por tasa: " + ", ".join(f"{x:.2f}% {man((j - wd) * x / 1200)}" for x in (cv - 1, cv, cv + 1)))
jl = j * 0.70                                                    # préstamo de jeonse: 70% al 4.0%
jm = jl * 4.0 / 1200 + (j - jl) * base / 1200
wm2 = 130e4 + 5e7 * base / 1200
imp = 130e4 * 12 / (j - 5e7) * 100
print(f"inquilino: jeonse/mes {man(jm)} · alquiler/mes {man(wm2)} · diferencia {man(wm2 - jm)}\n  conversión implícita {imp:.2f}%")
P, d = 10.86e8, 5.58e8
print(f"seguridad del depósito: razón de jeonse {d / P * 100:.1f}% · caída hasta el depósito {(P - d) / P * 100:.1f}%")
inc = 150e4 * 12 + 1e8 * base / 100
print(f"arrendador: ingreso/año {man(inc)} · invertido {man(P - 1e8)} · rendimiento {inc / (P - 1e8) * 100:.2f}%")

# ---- impuesto de adquisición: KRW 800M, 84 m2, una vivienda, zona no ajustada ----
price = 8e8
rate = 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
tax = round(price * rate / 100); edu = round(price * rate * 0.1 / 100)
print(f"\nadquisición {rate}% = {man(tax)} · educación {man(edu)}\n  rural 0 (85 m2 o menos) · total {man(tax + edu)}")

# ---- tenencia: precio oficial KRW 900M, una vivienda, 45 años de edad, tenida 3 años ----
off = 9e8; fmv = 43 if off <= 3e8 else 44 if off <= 6e8 else 45   # propTaxFmvOneHome
pbase = off * fmv / 100
pt = bracket(PROP1 if off <= 9e8 else PROP, pbase)                  # tasas especiales hasta KRW 900M
city, pedu = pbase * 0.14 / 100, pt * 0.2
jb_base = max(0, off - 12e8) * 0.6
print(f"predial: base {man(pbase)} -> impuesto {man(pt)} · urbano {man(city)}\n  educación {man(pedu)} · total {man(pt + city + pedu)}")
print(f"impuesto global: base {man(jb_base)} (bajo la deducción de KRW 1,200M: no tributa)")

# ---- ganancia: exención de una vivienda cumplida, tenida 5 años, habitada 5 ----
def cgt(sale, buy, exp, hold, res):
    gain = sale - buy - exp
    if sale <= 12e8: return gain, 0, 0, 0, 0
    tg = gain * (sale - 12e8) / sale                               # solo tributa la parte sobre KRW 1,200M
    ltd = min(80, step(LTD_HOLD, hold) + (step(LTD_RES, res) if hold >= 3 else 0))
    b = max(0, tg * (1 - ltd / 100) - 2.5e6)
    t = bracket(CGT, b)
    return gain, tg, ltd, b, t
for sale in (12e8, 15e8):
    g, tg, ltd, b, t = cgt(sale, 8e8, 3e7, 5, 5)
    print(f"venta {man(sale)}: ganancia {man(g)} · gravable {man(tg)}\n  deducción {ltd}% · base {man(b)} · impuesto {man(t)} + local {man(t * .1)}")

# ---- corretaje y timbre: venta KRW 800M, depósito de jeonse KRW 500M ----
def fee(amount, table):
    row = next(r for r in table if r[0] is None or amount < r[0])
    raw = amount * row[1] / 100
    return round(raw if row[2] is None else min(raw, row[2])), row[1]
f, rt = fee(8e8, SALE); fl, rl = fee(5e8, LEASE)
st = next(t for hi, t in STAMP if hi is None or 8e8 <= hi)
print(f"corretaje de venta {man(f)} (tasa {rt}%) + IVA {man(f * .1)}\n  corretaje de alquiler {man(fl)} (tasa {rl}%) · timbre {man(st)}")
