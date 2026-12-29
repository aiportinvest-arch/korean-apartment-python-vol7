# ch12_try.py - US loan: monthly payment, itemized vs standard deduction, PMI end month
# Rule values are constants copied from rules_us.json (tax year 2026). Case numbers are assumptions.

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
        print(f"[{down}% down] loan {usd(loan)}, jumbo {loan > CONFORMING_LIMIT}")
        print(f"  monthly P&I {usd(pi)}, year-1 interest {usd(y1_int)}, principal {usd(y1_prin)}")
        print(f"  lifetime interest {usd(sum(r[1] for r in rows))},"
              f"\n  10-year interest {usd(sum(r[1] for r in rows[:120]))}, balance after 10 years {usd(rows[119][3])}")
        if down < 20:
            pmi = loan * 0.5 / 100 / 12
            print(f"  PMI (0.5%/yr) {usd(pmi)}/mo, on request month {pmi_end(rows, price, PMI_REQUEST_LTV)},"
                  f"\n  automatic month {pmi_end(rows, price, PMI_AUTO_LTV)}, midpoint of term month {years * 6}")

    print("\n[itemized vs standard] 20% down, property tax 1.2%, marginal rate 22%")
    rows = amortize(480000, rate, 360)
    prop = price * tax_pct / 100
    for label, interest in (("actual year-1 interest", sum(r[1] for r in rows[:12])),
                            ("month-1 interest x 12", rows[0][1] * 12)):
        itemized, extra, save = itemize_saving(interest, prop)
        print(f"  {label}:\n    itemized {usd(itemized)}, over standard {usd(extra)}, saving {usd(save)}")
    for yr in (1, 5, 10):
        it = sum(r[1] for r in rows[12 * (yr - 1):12 * yr])
        print(f"  year {yr}: interest {usd(it)} -> saving {usd(itemize_saving(it, prop)[2])}")
    y1 = sum(r[1] for r in rows[:12])
    print("  single filer (standard $16,100):", usd(itemize_saving(y1, prop, filing="single")[2]))
    print("  plus $15,000 state income tax:", usd(itemize_saving(y1, prop, 15000)[2]),
          "(SALT cap", usd(SALT_CAP), "binds)")
    for magi in (400000, 560000, 700000):
        print(f"  SALT cap at MAGI {usd(magi)}: {usd(salt_cap(magi))}")
