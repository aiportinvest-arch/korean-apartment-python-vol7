"""Capítulo 8: el cálculo manual de subasta antes de impuestos de la sección 8.1 del libro principal.
Supuestos: avalúo = mercado KRW 500M, rebaja 20% (dato de entrada), solo impuesto principal de adquisición 1%,
desalojo y reparación KRW 15M, cuotas atrasadas KRW 3M, sin préstamo, comisión de venta 0.4%, sin impuesto sobre la ganancia."""

M = 10_000
APPRAISAL = MARKET = 50000 * M
DISCOUNT = 20          # rebaja judicial (estado unknown en la tabla de reglas, valor inicial de entrada)
DEPOSIT_PCT = 10       # Reglas de Ejecución Civil, art. 63: 10% del precio mínimo de venta
ACQ_PCT, SELL_PCT = 1.0, 0.4
FIXED = (1500 + 300) * M


def krw(x):
    s, a = ("-" if x < 0 else ""), abs(x)
    m = f"{round(a / 1e4) / 100:,.2f}".rstrip("0").rstrip(".")   # millones de KRW
    return f"{s}KRW {m}M"


def min_price(rounds, discount=DISCOUNT):
    return APPRAISAL * (1 - discount / 100) ** rounds


def hand(bid, market=MARKET, extra=0):
    cost = bid * (1 + ACQ_PCT / 100) + FIXED + extra      # desembolso total
    net = market * (1 - SELL_PCT / 100) - cost           # ganancia antes de impuestos
    return cost, net, net / cost * 100


for r in range(3):
    print(f"precio mínimo tras {r} rondas desiertas: {krw(min_price(r))}")
print(f"depósito de oferta ({DEPOSIT_PCT}% del mínimo tras 2 rondas): {krw(min_price(2) * DEPOSIT_PCT / 100)}")

print("\n| Oferta | Oferta/avalúo | Desembolso total | Ganancia sin impuestos | Rendimiento |")
print("|---:|---:|---:|---:|---:|")
for bid in (32000, 36000, 40000, 44000):
    cost, net, roi = hand(bid * M)
    print(f"| {krw(bid * M)} | {bid * M / APPRAISAL * 100:.0f}% | {krw(cost)} | {krw(net)} | {roi:.1f}% |")

# punto de equilibrio: 1.01 B + KRW 18M = KRW 500M x 0.996
be = (MARKET * (1 - SELL_PCT / 100) - FIXED) / (1 + ACQ_PCT / 100)
print(f"\noferta de equilibrio {krw(be)} (oferta/avalúo {be / APPRAISAL * 100:.1f}%)")

c, n, roi = hand(36000 * M, market=45000 * M)
print(f"oferta KRW 360M, mercado KRW 450M: ganancia {krw(n)} ({roi:.1f}%)")
c, n, roi = hand(36000 * M, extra=8000 * M)
print(f"oferta KRW 360M + depósito asumido KRW 80M: desembolso {krw(c)}, ganancia {krw(n)} ({roi:.1f}%)")
cost = 36000 * M * 1.01
n = MARKET * 0.996 - cost
print(f"oferta KRW 360M, desalojo/reparación/cuotas en 0: ganancia {krw(n)} ({n / cost * 100:.1f}%)")

print("\ncon rebaja del 30%:", ", ".join(f"{r}x {krw(min_price(r, 30))}" for r in range(4)))
