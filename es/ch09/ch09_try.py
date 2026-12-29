"""Capítulo 9: escalones de precio de una venta Onbid de bienes embargados tras rondas desiertas (la rama onbid de
minPriceAfter), depósito y saldo, comparados con la rebaja de la subasta judicial. Los valores de la tabla de reglas
(rules_kr.json) se copian como constantes. Solo biblioteca estándar."""
M = 10_000
ONBID = dict(per_round=10, floor_pct=50)   # onbidDiscountPct (confirmed)
ONBID_DEPOSIT_PCT = 10                     # onbidDepositPct (confirmed)
PAY_DAYS = dict(default=7, extend_max=30)  # onbidPayDays (confirmed, el código de la pantalla no lo lee)
COURT_DISCOUNT = 20                        # auctionDiscountPct (unknown, valor inicial de entrada)


def min_price_after(appraisal, rounds, kind):
    if kind == "onbid":
        return max(appraisal * (1 - ONBID["per_round"] / 100 * rounds), appraisal * ONBID["floor_pct"] / 100)
    return appraisal * (1 - COURT_DISCOUNT / 100) ** rounds


def krw(x):
    """Redondear a KRW 10,000 e imprimir en millones (M)."""
    m = f"{round(x / 1e4) / 100:,.2f}".rstrip("0").rstrip(".")
    return f"KRW {m}M"


def ladder(a):
    print("| Desiertas | Mínimo Onbid | Del avalúo | Depósito | Judicial 20% | Judicial 30% |")
    print("|---:|---:|---:|---:|---:|---:|")
    for n in (0, 1, 2, 3, 4, 5, 6, 8):
        o = min_price_after(a, n, "onbid")
        c20 = min_price_after(a, n, "court")
        c30 = a * 0.7 ** n
        print(f"| {n} | {krw(o)} | {o / a * 100:.0f}% | {krw(o * ONBID_DEPOSIT_PCT / 100)} | {krw(c20)} | {krw(c30)} |")


A = 50000 * M
print("[bien embargado con avalúo de KRW 500M]")
ladder(A)
floor_round = next(n for n in range(20) if min_price_after(A, n, "onbid") <= A * ONBID["floor_pct"] / 100)
print(f"El piso (50%) se alcanza tras {floor_round} rondas desiertas (unas {floor_round} semanas a una ronda por semana)")

mp = min_price_after(A, 3, "onbid")
bid = 36000 * M
dep = mp * ONBID_DEPOSIT_PCT / 100
print(f"\nTras 3 rondas desiertas: oferta mínima {krw(mp)}, depósito {krw(dep)}")
print(f"Si gana con KRW 360M -> saldo {krw(bid - dep)}, vence {PAY_DAYS['default']} días desde la decisión de venta (hasta {PAY_DAYS['extend_max']})")
for b in (35000, 40000, 45000):
    print(f"  con una oferta de {krw(b * M)} el depósito sigue en {krw(dep)} (se fija sobre la oferta mínima)")

# Un bien cuyo primer precio de venta difiere del avalúo: la base que se escribe cambia los escalones
first = 45000 * M
print(f"\n[monto base] avalúo KRW 500M, primer precio de venta KRW 450M, tras 3 rondas desiertas")
print(f"  con 500M resulta {krw(min_price_after(A, 3, 'onbid'))}, con 450M resulta {krw(min_price_after(first, 3, 'onbid'))}")

print("\n[valor inicial de la pantalla: avalúo KRW 1,000M]")
ladder(100000 * M)
gap = min_price_after(A, 3, "onbid") - min_price_after(A, 3, "court")
print(f"\nKRW 500M, 3 rondas desiertas: mínimo Onbid menos mínimo judicial (rebaja 20%) = {krw(gap)}")
