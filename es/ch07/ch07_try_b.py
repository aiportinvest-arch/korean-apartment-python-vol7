"""Complemento del capítulo 7: (1) el interés que desaparece con el interés diferido, (2) el faltante del mes de entrega
según la proporción jeonse, (3) la curva de efectivo cada 6 meses. Usa ch07_try.py de la misma carpeta."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch07_try import presale_cashflow, krw  # noqa: E402

M = 10_000
PRICE, RATE = 60000 * M, 4.88
BASE = dict(price=PRICE, dep_pct=20, int_pct=60, cnt=6, every=4, loan_pct=100, rate=RATE,
            bal_month=30, savings=20000 * M, monthly=0)

# (1) Interés diferido: el motor omite el cargo mensual y tampoco lo cobra en la entrega.
loan, interest = 0.0, 0.0
for m in range(1, 31):
    if m in (4, 8, 12, 16, 20, 24):
        loan += 6000 * M
    interest += loan * RATE / 1200
paid = presale_cashflow(bal_loan=0, interest_at_end=False, **BASE)
later = presale_cashflow(bal_loan=0, interest_at_end=True, **BASE)
print("[1] interés total del préstamo intermedio (30 meses, 4.88%):", krw(interest))
print("    faltante, interés mensual:", krw(paid["need"]), "/ diferido:", krw(later["need"]))
print(f"    diferencia: {krw(paid['need'] - later['need'])}"
      " -> diferir elimina todo el interés del resultado")

# (2) Según la proporción jeonse: si el depósito jeonse paga primero el préstamo intermedio (KRW 360M) y solo el resto
#     va al saldo, la casilla del préstamo para el saldo = depósito - préstamo intermedio. Un valor negativo se suma al saldo.
print("\n[2] faltante en la entrega según la proporción jeonse (interés diferido, precio de mercado = KRW 600M)")
print("| Proporción | Depósito jeonse | Casilla préstamo | Faltante motor | A mano |")
print("|---:|---:|---:|---:|---:|")
for ratio in (50, 55, 60, 65, 70, 80):
    jeonse = PRICE * ratio / 100
    bl = jeonse - 36000 * M
    r = presale_cashflow(bal_loan=bl, interest_at_end=True, **BASE)
    hand = max(0.0, 48000 * M - (8000 * M + jeonse))   # necesario KRW 480M - (fondos propios restantes KRW 80M + depósito)
    print(f"| {ratio}% | {krw(jeonse)} | {krw(bl)} | {krw(r['need'])} | {krw(hand)} |")

# (3) Efectivo al fin de mes como lo dibuja el gráfico, préstamo para el saldo 0, interés mensual
print("\n[3] efectivo al fin de mes (préstamo para el saldo 0, interés mensual)")
for m, cash in paid["curve"]:
    if m % 6 == 0 or m in (1, 4, 29):
        print(f"  mes {m:>2}: {krw(cash)}")
