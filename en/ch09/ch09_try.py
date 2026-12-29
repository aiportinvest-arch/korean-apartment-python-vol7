"""Chapter 9: price steps of an Onbid sale of seized property after failed rounds (the onbid branch of
minPriceAfter), deposit and balance, compared with the court auction cut. Rule table values (rules_kr.json)
are copied as constants. Standard library only."""
M = 10_000
ONBID = dict(per_round=10, floor_pct=50)   # onbidDiscountPct (confirmed)
ONBID_DEPOSIT_PCT = 10                     # onbidDepositPct (confirmed)
PAY_DAYS = dict(default=7, extend_max=30)  # onbidPayDays (confirmed, not read by the screen code)
COURT_DISCOUNT = 20                        # auctionDiscountPct (unknown, input default)


def min_price_after(appraisal, rounds, kind):
    if kind == "onbid":
        return max(appraisal * (1 - ONBID["per_round"] / 100 * rounds), appraisal * ONBID["floor_pct"] / 100)
    return appraisal * (1 - COURT_DISCOUNT / 100) ** rounds


def krw(x):
    """Round to KRW 10,000, then print in millions (M)."""
    m = f"{round(x / 1e4) / 100:,.2f}".rstrip("0").rstrip(".")
    return f"KRW {m}M"


def ladder(a):
    print("| Failed | Onbid minimum | Of appraisal | Deposit | Court 20% | Court 30% |")
    print("|---:|---:|---:|---:|---:|---:|")
    for n in (0, 1, 2, 3, 4, 5, 6, 8):
        o = min_price_after(a, n, "onbid")
        c20 = min_price_after(a, n, "court")
        c30 = a * 0.7 ** n
        print(f"| {n} | {krw(o)} | {o / a * 100:.0f}% | {krw(o * ONBID_DEPOSIT_PCT / 100)} | {krw(c20)} | {krw(c30)} |")


A = 50000 * M
print("[seized property appraised at KRW 500M]")
ladder(A)
floor_round = next(n for n in range(20) if min_price_after(A, n, "onbid") <= A * ONBID["floor_pct"] / 100)
print(f"Floor (50%) first reached after {floor_round} failed rounds (about {floor_round} weeks at one round a week)")

mp = min_price_after(A, 3, "onbid")
bid = 36000 * M
dep = mp * ONBID_DEPOSIT_PCT / 100
print(f"\nAfter 3 failed rounds: minimum bid {krw(mp)}, deposit {krw(dep)}")
print(f"Winning at KRW 360M -> balance {krw(bid - dep)}, due {PAY_DAYS['default']} days from the sale decision (up to {PAY_DAYS['extend_max']})")
for b in (35000, 40000, 45000):
    print(f"  with a bid of {krw(b * M)} the deposit is still {krw(dep)} (set on the minimum bid)")

# A property whose first public sale price differs from its appraisal: the base entered changes the ladder
first = 45000 * M
print(f"\n[base amount] appraisal KRW 500M, first sale price KRW 450M, after 3 failed rounds")
print(f"  entering 500M gives {krw(min_price_after(A, 3, 'onbid'))}, entering 450M gives {krw(min_price_after(first, 3, 'onbid'))}")

print("\n[screen default: appraisal KRW 1,000M]")
ladder(100000 * M)
gap = min_price_after(A, 3, "onbid") - min_price_after(A, 3, "court")
print(f"\nKRW 500M, 3 failed rounds: Onbid minimum minus court minimum (20% input) = {krw(gap)}")
