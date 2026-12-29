"""Chapter 7 supplement: (1) the interest that vanishes with deferred interest, (2) the move-in month
shortfall by jeonse ratio, (3) the cash curve every 6 months. Uses ch07_try.py in the same folder."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch07_try import presale_cashflow, krw  # noqa: E402

M = 10_000
PRICE, RATE = 60000 * M, 4.88
BASE = dict(price=PRICE, dep_pct=20, int_pct=60, cnt=6, every=4, loan_pct=100, rate=RATE,
            bal_month=30, savings=20000 * M, monthly=0)

# (1) Deferred interest: the engine skips the monthly charge and never charges it at move-in either.
loan, interest = 0.0, 0.0
for m in range(1, 31):
    if m in (4, 8, 12, 16, 20, 24):
        loan += 6000 * M
    interest += loan * RATE / 1200
paid = presale_cashflow(bal_loan=0, interest_at_end=False, **BASE)
later = presale_cashflow(bal_loan=0, interest_at_end=True, **BASE)
print("[1] total interest on the interim loan (30 months, 4.88%):", krw(interest))
print("    shortfall, monthly interest:", krw(paid["need"]), "/ deferred:", krw(later["need"]))
print(f"    difference: {krw(paid['need'] - later['need'])}"
      " -> deferring drops the whole interest total from the result")

# (2) By jeonse ratio: if the jeonse deposit first repays the interim loan (KRW 360M) and only the rest
#     goes to the balance, the balance loan box = deposit - interim loan. A negative value adds to the balance.
print("\n[2] move-in shortfall by jeonse ratio (deferred interest, market price = KRW 600M)")
print("| Ratio | Jeonse deposit | Loan box | Engine shortfall | By hand |")
print("|---:|---:|---:|---:|---:|")
for ratio in (50, 55, 60, 65, 70, 80):
    jeonse = PRICE * ratio / 100
    bl = jeonse - 36000 * M
    r = presale_cashflow(bal_loan=bl, interest_at_end=True, **BASE)
    hand = max(0.0, 48000 * M - (8000 * M + jeonse))   # need KRW 480M - (own funds left KRW 80M + deposit)
    print(f"| {ratio}% | {krw(jeonse)} | {krw(bl)} | {krw(r['need'])} | {krw(hand)} |")

# (3) Month-end cash as the screen chart draws it, balance loan 0, monthly interest
print("\n[3] month-end cash (balance loan 0, monthly interest)")
for m, cash in paid["curve"]:
    if m % 6 == 0 or m in (1, 4, 29):
        print(f"  month {m:>2}: {krw(cash)}")
