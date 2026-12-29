# ch17_try.py: recomputes the loan screen (mortgage.html) with the standard library only: repayment types,
# DSR limit, rate ladder, rate x loan grid and rate fan. Inputs are the screen defaults (loan KRW 400M,
# 30 years, rate 4.88%, income KRW 90M, price KRW 800M). Rule values (rules_kr.json, as of 2026-11-11) are constants.
import sys
sys.stdout.reconfigure(encoding="utf-8")
LTV = {"regulated": 40, "nonRegulated": 70, "firstTime": 70}
METRO_CAP = [(1.5e9, 6e8), (2.5e9, 4e8), (None, 2e8)]        # loanMetroCap
STRESS = {"metroRegulated": 3.0, "other": 1.5}                 # stressRatePct
DSR_BANK = 40                                                   # dsrLimitPct.bank

def man(x):  # won -> "KRW n.nnM" (rounds like krw in common.js: to 10,000 won, halves up)
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return f"{s}KRW {m / 100:,.2f}M"

def payment(L, r, n):
    i = r / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)

def solve(fn, target, lo, hi, tol):  # engine.js solve: bisection, 200 steps
    flo = fn(lo) - target
    if flo * (fn(hi) - target) > 0: return None
    for _ in range(200):
        if hi - lo <= tol: break
        mid = (lo + hi) / 2; f = fn(mid) - target
        if f * flo <= 0: hi = mid
        else: lo, flo = mid, f
    return (lo + hi) / 2

def amortize(L, r, months, kind="annuity", grace=12, step=4):  # kr.js amortizeKr -> [(pay, interest)]
    i, bal, rows = r / 1200, L, []
    def push(pay, it, pr):
        nonlocal bal
        bal = max(bal - pr, 0); rows.append((pay, it))
    if kind == "annuity":
        M = payment(L, r, months)
        for m in range(months): it = bal * i; push(M, it, min(M - it, bal))
    elif kind == "principal":
        P = L / months
        for m in range(months): it = bal * i; push(P + it, it, P)
    elif kind == "grace":
        g = min(grace, months - 1); M = payment(L, r, months - g)
        for m in range(1, months + 1):
            it = bal * i
            push(it, it, 0) if m <= g else push(M, it, min(M - it, bal))
    else:  # graduated: payment rises step% a year; bisect the first payment P0 to a zero balance
        g = 1 + step / 100
        def sim(P0):
            b = L
            for m in range(1, months + 1): b = b * (1 + i) - P0 * g ** ((m - 1) // 12)
            return b
        P0 = solve(sim, 0, 0, L, 1e-6)
        for m in range(1, months + 1):
            P = P0 * g ** ((m - 1) // 12); it = bal * i; push(P, it, min(P - it, bal))
    return rows

L, r, n, income, price = 4e8, 4.88, 30, 9e7, 8e8
print("Repayment types (loan KRW 400M, 30 years, 4.88%)")
for kind, name in [("annuity", "annuity"), ("principal", "equal principal"), ("grace", "grace (12 mo)"), ("graduated", "graduated +4%/yr")]:
    rows = amortize(L, r, n * 12, kind)
    print(f"  {name:17s} first {man(rows[0][0])}  last {man(rows[-1][0])}  interest {man(sum(x[1] for x in rows))}")

# limit: lowest of LTV, capital-region price band, DSR (stress +3.0 points, first 12 payments of the new loan)
by_ltv = price * LTV["regulated"] / 100
cap = next(v for hi, v in METRO_CAP if hi is None or price <= hi)
stress = STRESS["metroRegulated"]
first_year = lambda amt: sum(p for p, _ in amortize(amt, r + stress, n * 12)[:12])
dsr = first_year(L) / income * 100
dsr_max = solve(first_year, income * DSR_BANK / 100, 0, 5e10, 1)
print(f"\nLTV limit {man(by_ltv)} · region cap {man(cap)}\nDSR {dsr:.1f}% · DSR 40% limit {man(dsr_max)}")
print(f"maximum loan = {man(min(by_ltv, cap, dsr_max))} (the KRW 400M input exceeds it: loan_over_limit)")

pay = lambda amt, rr: payment(amt, rr, n * 12)
p0 = pay(L, r)
print(f"\nRate ladder: base {man(p0)}, one 0.25-point step {man(pay(L, r + .25) - p0)}")
steps = [f"{r + k * .25:.2f}% {'+' if k > 0 else ''}{man(pay(L, r + k * .25) - p0)}" for k in range(6, -7, -1) if k]
for i in range(0, len(steps), 4): print("  " + ", ".join(steps[i:i + 4]))
amts = [round(L * f / 1e6) * 1e6 for f in (.7, .85, 1, 1.15, 1.3)]
print("\nFirst monthly payment, rate x loan (KRW million)\n  rate  | " + " | ".join(f"{a / 1e6:7.0f}" for a in amts))
for d in (-1, -.5, 0, .5, 1):
    print(f"  {r + d:.2f}% | " + " | ".join(f"{int(pay(a, r + d) / 1e4 + 0.5) / 100:7.2f}" for a in amts))

# rate fan: 500 paths of 12 months, resampling monthly changes of the new-loan rate (2021-01 to 2026-09, 69 months)
# with a fixed seed
HIST = [2.63, 2.66, 2.73, 2.73, 2.69, 2.74, 2.81, 2.88, 3.01, 3.26, 3.51, 3.63, 3.85, 3.88, 3.84, 3.9, 3.9, 4.04,
        4.16, 4.35, 4.79, 4.82, 4.74, 4.63, 4.58, 4.56, 4.4, 4.24, 4.21, 4.26, 4.28, 4.31, 4.35, 4.56, 4.48, 4.16,
        3.99, 3.96, 3.94, 3.93, 3.91, 3.71, 3.5, 3.51, 3.74, 4.05, 4.3, 4.25, 4.27, 4.23, 4.17, 3.98, 3.87, 3.93,
        3.96, 3.96, 3.96, 3.98, 4.17, 4.23, 4.29, 4.32, 4.34, 4.31, 4.32, 4.36, 4.48, 4.66, 4.88]
def rng(seed):  # terminal.js rng (32-bit integer arithmetic)
    M = 0xFFFFFFFF; imul = lambda a, b: (a * b) & M
    def nxt():
        nonlocal seed
        seed = (seed + 0x6D2B79F5) & M
        x = imul(seed ^ (seed >> 15), 1 | seed)
        x = ((x + imul(x ^ (x >> 7), 61 | x)) & M) ^ x
        return (x ^ (x >> 14)) / 4294967296
    return nxt
def quant(a, p):
    s = sorted(a); k = (len(s) - 1) * p; lo = int(k); hi = -(-k // 1)
    return s[lo] + (s[int(hi)] - s[lo]) * (k - lo)
ch = [HIST[k] - HIST[k - 1] for k in range(1, len(HIST))]
rnd, ends = rng(9), []
for _ in range(500):
    v = HIST[-1]
    for _ in range(12): v += ch[int(rnd() * len(ch))]
    ends.append(v)
refi = round(r - 1, 2)
print(f"\nRate fan: mean monthly change {sum(ch) / len(ch):+.4f} points\n  5/50/95% after 12 months = "
      + " / ".join(f"{quant(ends, q):.2f}%" for q in (.05, .5, .95)))
print(f"paths ending at or below the {refi:.2f}% refinance line: {sum(e <= refi for e in ends)} of 500 = {sum(e <= refi for e in ends) / 5:.0f}%")
