"""Chapter 4, exercise 2: purchaseScenario, breakevenGrowth and the P&L split (one-home household, made-up example values).
Ports the needed parts of kr.js and tax_kr.js; rules_kr.json values are written as constants. Standard library only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # uses ch04_try.py in the same folder
from ch04_try import amortize_kr, solve  # noqa: E402

BROKER_SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]
STAMP = [(1e7, 0), (3e7, 2e4), (5e7, 4e4), (1e8, 7e4), (1e9, 15e4), (None, 35e4)]
PROP_ONE = [(6e7, .05), (1.5e8, .1), (3e8, .2), (None, .35)]      # one-home special rates (official price up to 900M)
PROP_GEN = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]
JONGBU = [(3e8, .5), (6e8, .7), (1.2e9, 1.0), (2.5e9, 1.3), (5e9, 1.5), (9.4e9, 2.0), (None, 2.7)]
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]

def bracket(table, x):
    tax, lo = 0.0, 0.0
    for hi, r in table:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * r / 100
        if x <= top:
            break
        lo = top
    return tax

def lookup(table, x):
    return next(v for hi, v in table if hi is None or x <= hi)

def acq_tax(price):  # one home, no surcharge, 85 m2 or less, no relief: acquisition tax + education tax (10% of rate)
    rate = 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
    return round(price * rate / 100) + round(price * rate * 0.1 / 100)

def broker_sale(amount):  # broker fee ceiling + 10% VAT (brokerageFee().total)
    row = next(r for r in BROKER_SALE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return round(fee * 1.1)

def stamp_tax(amount):
    return 0 if amount <= 1e8 else next(t for hi, t in STAMP if hi is None or amount <= hi)

def hold_tax(official):  # one home: property tax (+0.14% urban levy, 20% education tax) + comprehensive tax (1.2B deduction, 20% surtax)
    base = official * lookup([(3e8, 43), (6e8, 44), (None, 45)], official) / 100
    pt = bracket(PROP_ONE if official <= 9e8 else PROP_GEN, base)
    jb_base = max(0, official - 1.2e9) * 0.6
    jb = max(0, bracket(JONGBU, jb_base) - pt * max(0, official - 1.2e9) / official)
    return pt + base * 0.0014 + pt * 0.2 + jb * 1.2  # age and holding credits left at 0

def cgt_one_home(sale, buy, expenses, hold):  # one-home exemption (held 2+ years) + share above 1.2B; held = lived in
    gain = sale - buy - expenses
    if sale <= 1.2e9 or gain <= 0:
        return 0.0
    step = lambda tbl, x: max([v for lo, v in tbl if x >= lo], default=0)  # noqa: E731
    ltd = min(80, step([(k, 4 * k) for k in range(3, 11)], hold) + (step([(k, 4 * k) for k in range(2, 11)], hold) if hold >= 3 else 0))
    base = max(0, gain * (sale - 1.2e9) / sale * (1 - ltd / 100) - 2.5e6)
    return bracket(CGT, base) * 1.1  # plus 10% local income tax

def npv(r_pct, flows):
    return sum(c / (1 + r_pct / 100) ** t for t, c in enumerate(flows))

def irr(flows):  # engine.js irr(): bisection on [-99%, 1000%], percent per period
    lo, hi = -99.0, 1000.0
    flo = npv(lo, flows)
    if flo * npv(hi, flows) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2; f = npv(mid, flows)
        if abs(f) < 1e-9:
            return mid
        if f * flo < 0:
            hi = mid
        else:
            lo, flo = mid, f
    return (lo + hi) / 2

def purchase(price, loan, rate, years, growth, hold, move=0.0, official_ratio=0.7):
    acq, buy_b, stamp = acq_tax(price), broker_sale(price), stamp_tax(price)
    upfront = acq + buy_b + stamp + move
    L = min(loan, price); cash = price - L + upfront; months = hold * 12
    rows = amortize_kr(L, rate, years * 12)
    g_m = (1 + growth / 100) ** (1 / 12)
    flows, value, hold_sum, pay_t, int_t, out_t = [-cash], price, 0.0, 0.0, 0.0, 0.0
    for m in range(1, months + 1):
        value *= g_m
        if (m - 1) % 12 == 0:
            hold_sum = hold_tax(value * official_ratio)
        pay, it = rows[m - 1][0], rows[m - 1][1]
        pay_t += pay; int_t += it; out_t += pay + hold_sum / 12
        flows.append(-(pay + hold_sum / 12))
    bal = rows[months - 1][3]
    sell_b = broker_sale(value)
    cgt = cgt_one_home(value, price, acq + buy_b, hold)  # moving/repair (moveCost) is not a deductible expense
    proceeds = value - sell_b - bal - cgt
    flows[months] += proceeds
    im = irr(flows)
    return dict(upfront=upfront, acq=acq, buy_b=buy_b, stamp=stamp, cash=cash, pay1=rows[0][0], hold1=hold_tax(price * g_m * official_ratio),
                end=value, sell_b=sell_b, bal=bal, cgt=cgt, proceeds=proceeds, out=out_t, pay_t=pay_t, int_t=int_t,
                net=proceeds - cash - out_t, irr=-100 if im is None else ((1 + im / 100) ** 12 - 1) * 100)

def krw(x):
    s, a = ("−" if x < 0 else ""), round(abs(x) / 1e4)
    return s + f"KRW {a / 100:,.2f}M"

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    case = dict(price=6e8, loan=3e8, rate=4.0, years=30, growth=0.0, hold=5, move=3e6)
    r = purchase(**case)
    print("Assumptions: price 600M, loan 300M at 4.0% for 30 years (annuity), held 5 years, price change 0%/yr, deposit 2.5%, moving and repair 3M")
    print(f"Buying costs {krw(r['upfront'])} = acquisition+education tax {krw(r['acq'])} + broker (with VAT) {krw(r['buy_b'])}"
          f" + stamp duty {krw(r['stamp'])} + moving and repair KRW 3.00M")
    print(f"Own cash {krw(r['cash'])}, first payment KRW {r['pay1']:,.0f}, year-1 holding tax KRW {r['hold1']:,.0f}")
    parts = [("Price change", r["end"] - case["price"]), ("Buying costs", -r["upfront"]), ("Loan interest", -r["int_t"]),
             ("Holding tax", -(r["out"] - r["pay_t"])), ("Selling broker fee", -r["sell_b"]), ("Capital gains tax", -r["cgt"])]
    for k, v in parts:
        print(f"  {k:<20} {krw(v)}")
    print(f"  sum {krw(sum(v for _, v in parts))}, netGain {krw(r['net'])}, difference KRW {sum(v for _, v in parts) - r['net']:.6f}")
    print(f"Annualized return {r['irr']:.2f}%, against deposit {r['irr'] - 2.5:+.2f}%p")
    be = solve(lambda g: purchase(**{**case, "growth": g})["irr"], 2.5, -20, 30, 1e-4)
    print(f"Yearly price growth that matches a 2.5% deposit (breakevenGrowth) {be:.2f}%, over 5 years {((1 + be / 100) ** 5 - 1) * 100:.1f}%")
