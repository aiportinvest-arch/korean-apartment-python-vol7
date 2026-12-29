"""Chapter 8: the pre-tax auction hand calculation of section 8.1 of the main book.
Assumptions: appraisal = market KRW 500M, price cut 20% (an input), main acquisition tax 1% only,
eviction and repair KRW 15M, unpaid fees KRW 3M, no loan, selling fee 0.4%, no capital gains tax."""

M = 10_000
APPRAISAL = MARKET = 50000 * M
DISCOUNT = 20          # court price cut (status unknown in the rule table, input default)
DEPOSIT_PCT = 10       # Civil Execution Rules art. 63: 10% of the minimum sale price
ACQ_PCT, SELL_PCT = 1.0, 0.4
FIXED = (1500 + 300) * M


def krw(x):
    s, a = ("-" if x < 0 else ""), abs(x)
    m = f"{round(a / 1e4) / 100:,.2f}".rstrip("0").rstrip(".")   # KRW millions
    return f"{s}KRW {m}M"


def min_price(rounds, discount=DISCOUNT):
    return APPRAISAL * (1 - discount / 100) ** rounds


def hand(bid, market=MARKET, extra=0):
    cost = bid * (1 + ACQ_PCT / 100) + FIXED + extra      # total outlay
    net = market * (1 - SELL_PCT / 100) - cost           # pre-tax profit
    return cost, net, net / cost * 100


for r in range(3):
    print(f"minimum price after {r} failed rounds: {krw(min_price(r))}")
print(f"bid deposit ({DEPOSIT_PCT}% of the 2-round minimum): {krw(min_price(2) * DEPOSIT_PCT / 100)}")

print("\n| Bid | Bid/appraisal | Total outlay | Pre-tax profit | Return |")
print("|---:|---:|---:|---:|---:|")
for bid in (32000, 36000, 40000, 44000):
    cost, net, roi = hand(bid * M)
    print(f"| {krw(bid * M)} | {bid * M / APPRAISAL * 100:.0f}% | {krw(cost)} | {krw(net)} | {roi:.1f}% |")

# break-even: 1.01 B + KRW 18M = KRW 500M x 0.996
be = (MARKET * (1 - SELL_PCT / 100) - FIXED) / (1 + ACQ_PCT / 100)
print(f"\nbreak-even bid {krw(be)} (bid/appraisal {be / APPRAISAL * 100:.1f}%)")

c, n, roi = hand(36000 * M, market=45000 * M)
print(f"bid KRW 360M, market KRW 450M: profit {krw(n)} ({roi:.1f}%)")
c, n, roi = hand(36000 * M, extra=8000 * M)
print(f"bid KRW 360M + assumed deposit KRW 80M: outlay {krw(c)}, profit {krw(n)} ({roi:.1f}%)")
cost = 36000 * M * 1.01
n = MARKET * 0.996 - cost
print(f"bid KRW 360M, eviction/repair/fees left at 0: profit {krw(n)} ({n / cost * 100:.1f}%)")

print("\nwith a 30% cut:", ", ".join(f"{r}x {krw(min_price(r, 30))}" for r in range(4)))
