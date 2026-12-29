# ch12_try.py - préstamo en EE. UU.: cuota, deducción detallada o estándar, mes en que termina el PMI
# Reglas copiadas de rules_us.json (año fiscal 2026). Las cifras del caso son supuestos.

STD_DEDUCTION = {"mfj": 32200, "single": 16100, "hoh": 24150}
SALT_CAP, SALT_MAGI, SALT_RATE, SALT_FLOOR = 40400, 505000, 30, 10000
PMI_REQUEST_LTV, PMI_AUTO_LTV = 0.80, 0.78
CONFORMING_LIMIT = 832750


def payment(loan, rate_pct, n):
    i = rate_pct / 1200
    return loan / n if i == 0 else loan * i / (1 - (1 + i) ** -n)


def amortize(loan, rate_pct, n):
    rows, bal, pay = [], loan, payment(loan, rate_pct, n)
    for m in range(1, n + 1):
        it = bal * rate_pct / 1200
        prin = min(pay - it, bal)
        bal -= prin
        rows.append((m, it, prin, max(bal, 0.0)))
    return rows


def salt_cap(magi=None):
    if magi is None:
        return SALT_CAP
    over = max(0, magi - SALT_MAGI)
    return max(SALT_FLOOR, SALT_CAP - over * SALT_RATE / 100)


def itemize_saving(interest, prop_tax, state_tax=0, filing="mfj", magi=None, marginal=22):
    salt = min(prop_tax + state_tax, salt_cap(magi))
    itemized = interest + salt
    extra = max(0, itemized - STD_DEDUCTION[filing])
    return itemized, extra, extra * marginal / 100


def pmi_end(rows, price, ratio):
    for m, _, _, bal in rows:
        if bal <= ratio * price:
            return m
    return None


def usd(x):
    return f"${x:,.0f}"


if __name__ == "__main__":
    price, rate, years, tax_pct = 600000, 6.5, 30, 1.2
    for down in (20, 5):
        loan = price * (1 - down / 100)
        rows = amortize(loan, rate, years * 12)
        pi = rows[0][1] + rows[0][2]
        y1_int = sum(r[1] for r in rows[:12])
        y1_prin = sum(r[2] for r in rows[:12])
        print(f"[enganche {down}%] préstamo {usd(loan)}, jumbo {'sí' if loan > CONFORMING_LIMIT else 'no'}")
        print(f"  cuota P&I {usd(pi)}, interés año 1 {usd(y1_int)}, capital {usd(y1_prin)}")
        print(f"  interés total {usd(sum(r[1] for r in rows))},"
              f"\n  interés a 10 años {usd(sum(r[1] for r in rows[:120]))}, saldo a 10 años {usd(rows[119][3])}")
        if down < 20:
            pmi = loan * 0.5 / 100 / 12
            print(f"  PMI (0.5% anual) {usd(pmi)}/mes, a solicitud mes {pmi_end(rows, price, PMI_REQUEST_LTV)},"
                  f"\n  automático mes {pmi_end(rows, price, PMI_AUTO_LTV)}, mitad del plazo mes {years * 6}")

    print("\n[detallada o estándar] enganche 20%, predial 1.2%, tasa marginal 22%")
    rows = amortize(480000, rate, 360)
    prop = price * tax_pct / 100
    for label, interest in (("interés real del año 1", sum(r[1] for r in rows[:12])),
                            ("interés del mes 1 x 12", rows[0][1] * 12)):
        itemized, extra, save = itemize_saving(interest, prop)
        print(f"  {label}:\n    detallada {usd(itemized)}, sobre la estándar {usd(extra)}, ahorro {usd(save)}")
    for yr in (1, 5, 10):
        it = sum(r[1] for r in rows[12 * (yr - 1):12 * yr])
        print(f"  año {yr}: interés {usd(it)} -> ahorro {usd(itemize_saving(it, prop)[2])}")
    y1 = sum(r[1] for r in rows[:12])
    print("  declaración individual (estándar $16,100):", usd(itemize_saving(y1, prop, filing="single")[2]))
    print("  más $15,000 de impuesto estatal:", usd(itemize_saving(y1, prop, 15000)[2]),
          "(actúa el tope SALT", usd(SALT_CAP) + ")")
    for magi in (400000, 560000, 700000):
        print(f"  tope SALT con MAGI {usd(magi)}: {usd(salt_cap(magi))}")
