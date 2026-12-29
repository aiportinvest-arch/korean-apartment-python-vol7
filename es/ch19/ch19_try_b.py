# ch19_try_b.py: compara las dos formas de calcular que la pantalla de método llama verificación.
# El motor del sitio (bracketTax en rules.js) corta por tramos y suma; el cálculo independiente
# (cross_check_kr.py) usa deducciones progresivas. Tablas de rules_kr.json (al 2026-11-11). En wones.
import sys
sys.stdout.reconfigure(encoding="utf-8")
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]   # cgtBrackets
PROP = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]                                                # propTaxBrackets

def slice_tax(tbl, x):                     # motor: (min(x, tope) - piso) x tasa, tramo a tramo
    tax, lo = 0.0, 0.0
    for hi, p in tbl:
        top = float("inf") if hi is None else hi
        if x > lo: tax += (min(x, top) - lo) * p / 100
        if x <= top: break
        lo = top
    return tax
def deductions(tbl):                       # deducción = suma de piso x (tasa - tasa anterior)
    out, ded, prev, lo = [], 0.0, 0.0, 0.0
    for hi, p in tbl:
        ded += lo * (p - prev) / 100; out.append((hi, p, ded)); prev = p
        lo = hi if hi is not None else lo
    return out
def deduct_tax(tbl, x):                    # independiente: x por la tasa del tramo, menos la deducción
    for hi, p, d in deductions(tbl):
        if hi is None or x <= hi: return x * p / 100 - d

print("tasas básicas de ganancia de capital, deducción progresiva (millones de KRW)")
rows = [f"{p}% {d / 1e6:,.2f}" for _, p, d in deductions(CGT)]
for i in (0, 4): print("  " + ", ".join(rows[i:i + 4]))
print("tasas estándar del impuesto predial, deducción progresiva (KRW)")
print("  " + ", ".join(f"{p}% {d:,.0f}" for _, p, d in deductions(PROP)))
print("  la misma tabla como 'monto base por tramo':")
for hi, _ in PROP[:-1]:
    print(f"    impuesto en KRW {hi / 1e6:,.0f}M: KRW {slice_tax(PROP, hi):,.0f}")

for name, tbl, top in (("ganancia de capital", CGT, 2e9), ("impuesto predial", PROP, 1.5e9)):
    xs = [top * k / 4000 for k in range(4001)]
    xs += [h + e for h, _ in tbl if h for e in (-1, 0, 1)]                     # límites, 1 won a cada lado
    diff = max(abs(slice_tax(tbl, x) - deduct_tax(tbl, x)) for x in xs)
    print(f"{name}: {len(xs):,} puntos, mayor diferencia KRW {diff:.6f}")

# ¿es continuo el impuesto en los límites? (solo cambia la tasa marginal, el impuesto no salta)
print("impuesto en cada límite y aumento por 1 won más (KRW)")
for h, _ in CGT[:-1]:
    a, b = slice_tax(CGT, h), slice_tax(CGT, h + 1)
    print(f"  {h / 1e6:>6,.0f}M: impuesto {a:>12,.0f}, +{b - a:.2f}")

# ¿une la tasa de 600M-900M (precio x 2 / 300M - 3)% el 1% y el 3% en los dos extremos?
rate = lambda p: 1.0 if p <= 6e8 else 3.0 if p > 9e8 else round((p / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
print("tasa de adquisición en los límites (precio en millones de KRW)")
for row in ((6e8, 6e8 + 1e4, 7.5e8), (9e8 - 1e4, 9e8, 9e8 + 1e4)):
    print("  " + ", ".join(f"{p / 1e6:,.2f}: {rate(p):.4f}%" for p in row))
