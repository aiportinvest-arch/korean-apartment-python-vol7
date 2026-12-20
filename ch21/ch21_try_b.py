"""21장 직접 해 볼 것 (2): 모기지 3안 비교, 금리 민감도(rateSens), 시장 화면의 두 계산.

engine.js 의 amortize·mortgageOption·pointsBreakeven·maxPrice·rateSens 와 시장 보드 06,
시장 지도 'Monthly payment as % of income' 지표를 표준 라이브러리만으로 다시 썼다.
입력은 2026-12-20 화면 기본값(텍사스)이며 모두 가정이다.
"""
import math

PMI_AUTO, PMI_REQ = 0.78, 0.80          # rules_us.json pmiAutoLTV, pmiRequestLTV


def usd(v):
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def payment(L, rate, n):
    i = rate / 1200
    return L * i / (1 - (1 + i) ** -n)


def option(price, down, rate, years, tax=1.49, ins=1800, pmi=0.5, hold=7, points=0):
    L, n = price * (1 - down / 100), years * 12
    M, bal, cum, rows = payment(L, rate, n), L, 0.0, []
    for m in range(1, n + 1):
        it = bal * rate / 1200
        bal -= min(M - it, bal)
        cum += it
        rows.append((m, bal, cum))
    pmi_m = L * pmi / 100 / 12 if down < 20 else 0.0
    end = lambda r: next((m for m, b, _ in rows if b <= r * price), None) if pmi_m else None
    return dict(pi=M, piti=M + price * tax / 100 / 12 + ins / 12 + pmi_m, life=cum,
                hold_int=rows[hold * 12 - 1][2], hold_bal=rows[hold * 12 - 1][1],
                auto=end(PMI_AUTO), req=end(PMI_REQ), points=points * L / 100)


def solve(fn, target, lo, hi, tol=1.0):
    flo = fn(lo) - target
    for _ in range(200):
        if hi - lo <= tol:
            break
        mid = (lo + hi) / 2
        f = fn(mid) - target
        if f * flo <= 0:
            hi = mid
        else:
            lo, flo = mid, f
    return (lo + hi) / 2


if __name__ == "__main__":
    print("[모기지 비교] $400,000, 계약금 10%, 7년 보유, 재산세 1.49%, 보험 $1,800, PMI 0.5%")
    A = option(400_000, 10, 7.11, 30)
    B = option(400_000, 10, 6.45, 15)
    C = option(400_000, 10, 6.86, 30, points=1)
    for k, o in (("A 30-yr 7.11%", A), ("B 15-yr 6.45%", B), ("C 30-yr+1pt 6.86%", C)):
        print(f"  {k:<18} 원리금 {usd(o['pi'])}  총 월 {usd(o['piti'])}  평생 이자 {usd(o['life'])}"
              f"  7년 이자 {usd(o['hold_int'])}  7년 뒤 잔액 {usd(o['hold_bal'])}"
              f"  PMI 끝 {o['auto']}·{o['req']}개월")
    print(f"  포인트 비용 {usd(C['points'])}, 손익분기 {math.ceil(C['points'] / (A['pi'] - C['pi']))}개월")
    for k, o in (("금리 +1pp", option(400_000, 10, 8.11, 30)), ("집값 +10%", option(440_000, 10, 7.11, 30)),
                 ("계약금 20%", option(400_000, 20, 7.11, 30))):
        print(f"  {k}: 원리금 {usd(o['pi'])} ({o['pi'] - A['pi']:+,.0f})")

    print("[금리 민감도] 예산 $3,200, 집 $400,000, 계약금 20%, cap rate 6%")
    for r in (5.11, 6.11, 7.11, 8.11, 9.11):
        pmax = solve(lambda P: option(P, 20, r, 30)["piti"], 3_200, 1000, 20_000_000)
        L = 320_000
        k = 12 * payment(L, r, 360) / L * 100
        print(f"  {r:.2f}%: 살 수 있는 값 {usd(pmax)}, $400k 의 PITI {usd(option(400_000, 20, r, 30)['piti'])},"
              f" 대출 상수 {k:.2f}%, 스프레드 {6 - k:+.2f}pp, DSCR {24_000 / (k / 100 * L):.2f}")

    print("[시장 보드 06] 2021 Q2 에 $300,000: 전국 FHFA 지수 509.50 → 719.87")
    print(f"  지금 환산 {usd(300_000 * 719.87 / 509.50)} ({(719.87 / 509.50 - 1) * 100:+.1f}%)")
    v, tax, inc, rate = 734_700, 0.697, 99_122, 7.11
    pay = (payment(v * 0.8, rate, 360) + v * tax / 100 / 12) * 12 / inc * 100
    print(f"[시장 지도] 캘리포니아 월 상환(원리금+재산세) ÷ 소득 = {pay:.1f}%")
