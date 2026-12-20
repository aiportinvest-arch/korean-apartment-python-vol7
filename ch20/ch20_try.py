"""20장 직접 해 볼 것 (1): 구매력 역산, 주 쪽 월 비용 예시, BRRRR.

미국판 엔진 engine.js 의 payment·mortgageOption·solve·maxPrice·rental·brrrr 를
표준 라이브러리만으로 다시 쓴 것이다. 입력은 2026-12-20 화면에 처음 떠 있는
기본값이며 모두 가정이다. 규칙표(rules_us.json) 값은 상수로 옮겨 적었다.
"""
CONFORMING = 832_750      # rules_us.json conformingLimit (2026, 한 채 기준)


def usd(v):                                       # 화면처럼 음수는 -$318
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def payment(L, rate_pct, n):                      # engine.js payment()
    i = rate_pct / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)


def piti(price, down, rate, tax_pct, ins_yr, hoa=0.0, pmi_pct=0.0, term=30):
    """mortgageOption() 의 piti: 원리금 + 재산세 + 보험 + HOA + PMI(계약금 20% 미만)."""
    L = price * (1 - down / 100)
    pi = payment(L, rate, term * 12)
    pmi = L * pmi_pct / 100 / 12 if down < 20 else 0.0
    return pi + price * tax_pct / 100 / 12 + ins_yr / 12 + hoa + pmi, pi, pmi, L


def solve(fn, target, lo, hi, tol=0.01):          # engine.js solve(): 이분법
    flo = fn(lo) - target
    if flo * (fn(hi) - target) > 0:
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


def max_price(budget, down, rate, tax, ins, hoa, pmi):   # engine.js maxPrice()
    return solve(lambda P: piti(P, down, rate, tax, ins, hoa, pmi)[0], budget, 1000, 20_000_000, 1)


def rental_cfbt(price, rent, vac, tax_yr, ins_yr, mgmt, maint, capex, down, rate, term):
    """rental() 1년차: NOI 와 세전 현금흐름(CFBT = NOI - 연 원리금)."""
    gsr = rent * 12
    egi = gsr * (1 - vac / 100)
    opex = tax_yr + ins_yr + egi * mgmt / 100 + price * maint / 100 + gsr * capex / 100
    L = price * (1 - down / 100)
    ds = 12 * payment(L, rate, term * 12) if L > 0 else 0.0
    return egi - opex, ds, egi - opex - ds


def brrrr(x):                                     # engine.js brrrr()
    short = (x["price"] + x["rehab"]) * x["ltc"] / 100
    carry = x["hold"] * (short * x["short_rate"] / 1200 + x["tax_yr"] / 12
                         + x["ins_yr"] / 12 + x["util"])
    own_cash = x["price"] + x["buy_cost"] + x["rehab"] + carry - short
    recovered = x["arv"] * x["refi_ltv"] / 100 - short - x["refi_cost"]
    noi, ds, cfbt = rental_cfbt(x["arv"], x["rent"], x["vac"], x["tax_yr"], x["ins_yr"],
                                8, 1, 5, 100 - x["refi_ltv"], x["refi_rate"], 30)
    return dict(short=short, carry=carry, own_cash=own_cash, recovered=recovered,
                left=own_cash - recovered, rate=recovered / own_cash, cf=cfbt / 12)


if __name__ == "__main__":
    print("[구매력] 소득 $110,000, 다른 부채 $600/월, 목표 DTI 36%, 계약금 10%, 텍사스 재산세 1.49%")
    budget = 110_000 / 12 * 36 / 100 - 600
    home = dict(tax=1.49, ins=1800, hoa=0, pmi=0.5)
    P = max_price(budget, 10, 7.11, **home)
    print(f"  월 주거 예산 ${budget:,.0f}  최고가 ${P:,.0f}  그 값의 대출 ${P * 0.9:,.0f}")
    for r in (6.11, 6.61, 7.11, 7.61, 8.11):
        p = max_price(budget, 10, r, **home)
        print(f"  금리 {r:.2f}% → 최고가 ${p:,.0f} (차이 {p - P:+,.0f})")
    t, pi, pmi, L = piti(400_000, 10, 7.11, 1.49, 1800, 0, 0.5)
    m_inc = 110_000 / 12
    print(f"  $400,000 점검: 월 주거비 ${t:,.0f}(PMI ${pmi:,.0f}), 주거비/소득 {t / m_inc * 100:.1f}%,"
          f" 모든 부채/소득 {(t + 600) / m_inc * 100:.1f}%, 대출 ${L:,.0f} / 한도 ${CONFORMING:,}")

    print("[주 쪽 03 표] 캘리포니아 중위 주택 $734,700, 실효 재산세율 0.697%, 중위 소득 $99,122")
    v = 734_700
    for r in (7.11, 6.24):
        pi = payment(v * 0.8, r, 360)
        tax = v * 0.697 / 100 / 12
        print(f"  금리 {r}%: 원리금 ${pi:,.0f} + 재산세 ${tax:,.0f} = ${pi + tax:,.0f}"
              f" (소득의 {(pi + tax) * 12 / 99_122 * 100:.0f}%)")

    print("[BRRRR] 오하이오 기본값, 재산세는 ARV x 1.31%")
    x = dict(price=150_000, buy_cost=4_500, rehab=40_000, hold=6, ltc=80, short_rate=11,
             tax_yr=240_000 * 1.31 / 100, ins_yr=1_400, util=150, arv=240_000, refi_ltv=75,
             refi_cost=5_000, refi_rate=7.11 + 0.75, rent=1_920, vac=6)
    b = brrrr(x)
    print(f"  단기 대출 ${b['short']:,.0f}, 보유비 ${b['carry']:,.0f}, 내 돈 ${b['own_cash']:,.0f},"
          f" 돌아오는 돈 ${b['recovered']:,.0f}, 남는 돈 ${b['left']:,.0f},"
          f" 회수율 {b['rate'] * 100:.0f}%, 월 현금흐름 {usd(b['cf'])}")
    sc = [("Your inputs", {}), ("ARV -10%", {"arv": 216_000}), ("ARV -20%", {"arv": 192_000}),
          ("Repairs +20%", {"rehab": 48_000}), ("Repairs +40%", {"rehab": 56_000}),
          ("3 more months", {"hold": 9}), ("6 more months", {"hold": 12}),
          ("Refi 70% LTV", {"refi_ltv": 70}), ("Refi rate +1pp", {"refi_rate": 8.86})]
    rows = sorted(((k, brrrr({**x, **o})) for k, o in sc), key=lambda z: z[1]["rate"])
    for k, r in rows:
        print(f"  {k:<14} 회수 {usd(r['recovered']):>8}  남음 {usd(r['left']):>8}"
              f"  회수율 {r['rate'] * 100:>4.0f}%  월 {usd(r['cf']):>5}")
