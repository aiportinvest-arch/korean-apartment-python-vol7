"""Chapter 7: presale points (presaleScore) and the presale cash curve (presaleCashflow) in Python.
Rule table values are copied as constants from rules_kr.json (checked 2026-11-11). Standard library only."""

# [x or more, points] in ascending order (Rules on Housing Supply, Appendix Table 1)
HOMELESS = [[0, 2]] + [[y, 2 + 2 * y] for y in range(1, 16)]          # under 1 year 2 ... 15 years or more 32
DEPENDENTS = [[n, 5 + 5 * n] for n in range(0, 7)]                     # 0 people 5 ... 6 or more 35
ACCOUNT = [[0, 1], [0.5, 2]] + [[y, y + 2] for y in range(1, 16)]      # under 6 months 1 ... 15 years or more 17
SPOUSE_MAX = 3


def steps_up(table, x):
    v = table[0][1]
    for lo, val in table:
        if x >= lo:
            v = val
    return v


def presale_score(homeless_years, dependents, account_years, spouse_years=0):
    homeless = 2 if homeless_years < 1 else steps_up(HOMELESS, int(homeless_years // 1))
    dep = steps_up(DEPENDENTS, min(dependents, 6))
    acc = steps_up(ACCOUNT, account_years)
    sp = min(SPOUSE_MAX, steps_up(ACCOUNT, spouse_years) * 0.5) if spouse_years else 0
    account = min(17, acc + sp)
    return homeless, dep, account, homeless + dep + account


def presale_cashflow(price, dep_pct, int_pct, cnt, every, loan_pct, rate, bal_month,
                     bal_loan, savings, monthly, interest_at_end=False):
    dep = price * dep_pct / 100
    interim = price * int_pct / 100
    balance = price - dep - interim
    events = [(0, "deposit1", dep / 2), (1, "deposit2", dep - dep / 2)]
    events += [(4 + k * every, "interim", interim / cnt) for k in range(cnt)]
    events.append((bal_month, "balance", balance))
    cash, loan_bal, curve = savings, 0.0, []
    min_cash, short = cash, None
    for m in range(bal_month + 1):
        out = 0.0
        for em, label, amount in events:
            if em != m:
                continue
            if label == "interim":
                part = amount * loan_pct / 100
                loan_bal += part
                out += amount - part
            elif label == "balance":
                out += amount - min(amount, bal_loan)
            else:
                out += amount
        interest = loan_bal * rate / 1200 if m > 0 else 0.0
        cash += (monthly if m > 0 else 0) - out - (0 if interest_at_end else interest)
        curve.append((m, cash))
        min_cash = min(min_cash, cash)
        if cash < 0 and short is None:
            short = m
    return {"need": max(0.0, -min_cash), "short": short, "loan": loan_bal,
            "split": (dep, interim, balance), "curve": curve,
            "interim_months": [e[0] for e in events if e[1] == "interim"]}


def krw(x):
    """Round to KRW 10,000 like the site's krw(), then print in millions (M)."""
    s, a = ("-" if x < 0 else ""), abs(x)
    if a < 1e4:
        return f"{s}KRW {round(a):,}"
    m = f"{round(a / 1e4) / 100:,.2f}".rstrip("0").rstrip(".")
    return f"{s}KRW {m}M"


if __name__ == "__main__":
    M = 10_000  # KRW 10,000
    print("[points] screen defaults, 8 years, 3 people, 10 years:", presale_score(8, 3, 10))
    print("[points] example household, 7 years, 2 people, 9 years:", presale_score(7, 2, 9))
    print("[points] example household + spouse account 4 years:", presale_score(7, 2, 9, 4))
    print("[points] no home 0.5 years, account 0.4 years:", presale_score(0.5, 0, 0.4))

    r = presale_cashflow(90000 * M, 10, 60, 6, 4, 60, 4.88, 30, 30000 * M, 12000 * M, 150 * M)
    print("\n[cash] screen defaults (KRW 900M, 10/60, 6 x 4 months, loan 60%, 4.88%,"
          " balance loan KRW 300M, savings KRW 120M, KRW 1.5M a month)")
    print("  deposit / interim / balance:", " / ".join(krw(v) for v in r["split"]))
    print("  largest shortfall:", krw(r["need"]), "| first short month:", r["short"])
    print("  interim payment months:", r["interim_months"])

    base = dict(price=60000 * M, dep_pct=20, int_pct=60, cnt=6, every=4, loan_pct=100, rate=4.88,
                bal_month=30, savings=20000 * M, monthly=0)
    print("\n[cash] example household (KRW 600M, 20/60, 6 interim payments all borrowed,"
          " own funds KRW 200M, move-in at month 30)")
    for label, bl, after in [("balance loan KRW 360M, deferred interest", 36000, True),
                             ("balance loan 0, deferred interest", 0, True),
                             ("balance loan 0, monthly interest", 0, False)]:
        r = presale_cashflow(bal_loan=bl * M, interest_at_end=after, **base)
        print(f"  {label}: short {krw(r['need'])}, first month {r['short']}, "
              f"interim loan left {krw(r['loan'])}")
