"""Chapter 4, exercise 1: four repayment schedules and the main book's break-even formula (made-up example values).
payment and solve of engine.js and amortizeKr of kr.js, ported to Python. Standard library only."""
import sys


def payment(L, rate_pct, n):
    i = rate_pct / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)


def solve(fn, target, lo, hi, tol=0.01):
    flo, fhi = fn(lo) - target, fn(hi) - target
    if flo * fhi > 0:
        return None
    k = 0
    while k < 200 and hi - lo > tol:
        mid = (lo + hi) / 2
        f = fn(mid) - target
        if f * flo <= 0:
            hi = mid
        else:
            lo, flo = mid, f
        k += 1
    return (lo + hi) / 2


def amortize_kr(L, rate_pct, months, kind="annuity", grace=12, step_pct=4):
    i, rows, bal = rate_pct / 1200, [], L

    def push(pay, interest, principal):
        nonlocal bal
        bal = max(bal - principal, 0)
        rows.append((pay, interest, principal, bal))

    if kind == "annuity":
        M = payment(L, rate_pct, months)
        for _ in range(months):
            it = bal * i; push(M, it, min(M - it, bal))
    elif kind == "principal":
        P = L / months
        for _ in range(months):
            it = bal * i; push(P + it, it, P)
    elif kind == "grace":
        g = min(grace, months - 1); M = payment(L, rate_pct, months - g)
        for m in range(1, months + 1):
            it = bal * i
            push(it, it, 0) if m <= g else push(M, it, min(M - it, bal))
    else:  # graduated: payments rise step_pct% a year; find the first payment that leaves a zero balance after 30 years
        step = step_pct / 100

        def sim(P0):
            b = L
            for m in range(1, months + 1):
                b = b * (1 + i) - P0 * (1 + step) ** ((m - 1) // 12)
            return b
        P0 = solve(sim, 0, 0, L, 1e-6) or L / months
        for m in range(1, months + 1):
            P = P0 * (1 + step) ** ((m - 1) // 12); it = bal * i
            push(P, it, min(P - it, bal))
    return rows


def man(x):
    a = round(x / 1e4)
    return f"KRW {a / 100:,.2f}M"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L, YEARS, HOLD = 300_000_000, 30, 5
    print("Assumptions: loan KRW 300M, 30 years, sale after 5 years, price KRW 600M")
    for rate in (3.0, 4.0, 5.0):
        rows = amortize_kr(L, rate, YEARS * 12)
        interest5 = sum(r[1] for r in rows[:HOLD * 12])
        paid5 = sum(r[0] for r in rows[:HOLD * 12])
        cost = interest5 + 5_000_000 + 12_000_000 + 2_400_000  # main-book formula: interest + holding tax 5M + buying costs 12M + selling fee 2.4M
        print(f"  {rate:.1f}%: monthly KRW {rows[0][0]:,.0f}, paid in 5 years {man(paid5)}"
              f" (interest {man(interest5)}, principal {man(paid5 - interest5)}), balance after 5 years {man(rows[HOLD * 12 - 1][3])},"
              f" main-book formula cost {man(cost)} = {cost / 600_000_000 * 100:.1f}% of price")

    print("\nSchedule (4.0%, 30 yrs)   month 1     month 13   last month  total interest")
    names = {"annuity": "Annuity", "principal": "Equal principal", "grace": "12-mo grace", "graduated": "Graduated +4%"}
    for kind, nm in names.items():
        rows = amortize_kr(L, 4.0, YEARS * 12, kind)
        print(f"  {nm:<16} {rows[0][0]:>12,.0f} {rows[12][0]:>12,.0f} {rows[-1][0]:>12,.0f}"
              f"  {man(sum(r[1] for r in rows)):>13}  balance {rows[-1][3]:,.0f}")


if __name__ == "__main__":
    main()
