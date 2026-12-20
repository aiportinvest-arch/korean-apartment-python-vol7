"""3장: kr.js 의 maxLoan()·dsr()·maxLoanByDsr()와 대출 화면의 '가장 낮은 값' 판정을 표준 라이브러리로 다시 쓴다.
규칙 값은 rules_kr.json(조사 기준 2026-11-11)의 loanLtvPct·loanMetroCap·dsrLimitPct·stressRatePct 를 옮겨 적었다."""
import math
LTV = {"regulated": 40, "nonRegulated": 70, "firstTime": 70}
METRO_CAP = [(1_500_000_000, 600_000_000), (2_500_000_000, 400_000_000), (None, 200_000_000)]   # [시가 이하, 한도]
DSR_LIMIT, STRESS = 40, {"metroRegulated": 3.0, "other": 1.5}
EOK = 100_000_000

def lookup(table, x):                                   # rules.js lookup: x <= 상한인 첫 칸
    for hi, v in table:
        if hi is None or x <= hi: return v
    return table[-1][1]

def max_loan(price, regulated, metro, first=False, houses=0, dispose=False):
    pct = (LTV["firstTime"] if first else LTV["regulated"]) if regulated else LTV["nonRegulated"]
    by_ltv, cap, reasons = price * pct / 100, math.inf, []
    if metro or regulated:
        cap = lookup(METRO_CAP, price)
        if houses >= 2 or (houses == 1 and not dispose): cap, reasons = 0, ["noAdditionalPurchase"]
    return {"pct": pct, "byLtv": by_ltv, "cap": cap, "max": max(0, min(by_ltv, cap)), "reasons": reasons}

def payment(L, r, n):
    i = r / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)

def dsr(income, L, rate, years, stress=0.0, existing=0.0):   # 원리금균등: 첫 12달 상환액이 모두 같다
    new_annual = 12 * payment(L, rate + stress, years * 12)
    return new_annual, (existing + new_annual) / income * 100

def solve(fn, target, lo, hi, tol):                     # engine.js solve: 이분법 200회 상한
    flo = fn(lo) - target
    if flo * (fn(hi) - target) > 0: return None
    for _ in range(200):
        if hi - lo <= tol: break
        mid = (lo + hi) / 2; f = fn(mid) - target
        if f * flo <= 0: hi = mid
        else: lo, flo = mid, f
    return (lo + hi) / 2

def max_loan_by_dsr(income, rate, years, stress=0.0, existing=0.0, limit=DSR_LIMIT):
    room = income * limit / 100 - existing
    if room <= 0: return 0
    return solve(lambda L: dsr(income, L, rate, years, stress, existing)[0], room, 0, 5e10, 1) or 0

def screen(price, income, loan, rate, years=30, metro=True, regulated=True, own=0, existing=0.0, dispose=False):
    ml = max_loan(price, regulated, metro, houses=own, dispose=dispose)
    st = STRESS["metroRegulated"] if metro and regulated else STRESS["other"]
    dm = max_loan_by_dsr(income, rate, years, st, existing)
    m = min(ml["max"], dm)
    which = ("DSR 40%가 가장 낮음" if m == dm and dm < ml["max"] else
             "수도권 가격 구간 한도가 가장 낮음" if ml["max"] == ml["cap"] and ml["cap"] < ml["byLtv"] else "LTV가 가장 낮음")
    return ml, st, dsr(income, loan, rate, years, st, existing)[1], dm, m, which

def won(x):
    man = round(x / 1e4); e, r = divmod(man, 10000)
    return ((f"{e}억 " if e else "") + (f"{r:,}만" if r else "")).strip() if man else "0원"

if __name__ == "__main__":
    print("[원래 책 3장 사례] 서울 9억, 연소득 8,000만, 30년, 금리 4% + 스트레스 3%p")
    ml, st, _, dm, m, which = screen(9 * EOK, 8000e4, 3.6 * EOK, 4.0)
    print(f"  LTV {ml['pct']}% → {won(ml['byLtv'])}, 가격 구간 한도 {won(ml['cap'])}, DSR 40% 최대 {won(dm)}")
    print(f"  한도 = {won(m)} ({which})")
    for L in (3.6, 4.0, 4.5):
        print(f"  대출 {won(L * EOK)}: 스트레스 DSR {dsr(8000e4, L * EOK, 4.0, 30, 3.0)[1]:.1f}%")
    print(f"  3.6억 월 상환액: 4.0% {payment(3.6 * EOK, 4.0, 360):,.0f}원 / 스트레스 7.0% {payment(3.6 * EOK, 7.0, 360):,.0f}원")
    print("\n| 시세 | LTV 40% | 가격 구간 한도 | 한도 |\n|---:|---:|---:|---:|")
    for p in (9, 15, 15.01, 20, 25, 30):
        r = max_loan(p * EOK, True, True)
        print(f"| {p:g}억 | {won(r['byLtv'])} | {won(r['cap'])} | {won(r['max'])} |")
    print("\n[대출 화면 기본값] 시세 8억, 대출 4억, 금리 4.88%, 연소득 9,000만, 수도권·규제지역, 무주택")
    cases = [("기본값", {}), ("시세 20억", {"price": 20 * EOK}), ("연소득 5,000만", {"income": 5000e4}),
             ("1주택(처분 조건 없음)", {"own": 1}), ("기존 대출 연 4,000만", {"existing": 4000e4}),
             ("수도권·규제 해제", {"metro": False, "regulated": False}), ("수도권, 규제지역 아님", {"regulated": False})]
    print("| 경우 | 최대 대출 | 판정 | LTV 카드 | DSR | DSR 40% 한도 |\n|---|---:|---|---:|---:|---:|")
    for name, kw in cases:
        a = dict(price=8 * EOK, income=9000e4, loan=4 * EOK, rate=4.88); a.update(kw)
        ml, st, d, dm, m, which = screen(**a)
        print(f"| {name} | {won(m)} | {which} | {won(ml['byLtv'])} | {d:.1f}% (+{st}%p) | {won(dm)} |")
