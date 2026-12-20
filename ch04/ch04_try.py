"""4장 직접 해 볼 것 1: 상환표 네 방식과 손익분기 식(가정으로 만든 예시 값).
engine.js 의 payment·solve 와 kr.js 의 amortizeKr 를 파이썬으로 옮겼다. 표준 라이브러리만 쓴다."""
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
    else:  # graduated: 해마다 step_pct% 늘어나는 상환액, 30년 뒤 잔액 0 이 되는 첫 달 값을 찾는다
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
    return f"{a // 10000}억 {a % 10000:,}만" if a >= 10000 else f"{a:,}만"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    L, YEARS, HOLD = 300_000_000, 30, 5
    print("가정: 대출 3억, 30년, 5년 보유 뒤 매도, 매매가 6억")
    for rate in (3.0, 4.0, 5.0):
        rows = amortize_kr(L, rate, YEARS * 12)
        interest5 = sum(r[1] for r in rows[:HOLD * 12])
        paid5 = sum(r[0] for r in rows[:HOLD * 12])
        cost = interest5 + 5_000_000 + 12_000_000 + 2_400_000  # 원래 책 식: 이자+보유세 500만+부대 1,200만+매도 중개 240만
        print(f"  {rate:.1f}%: 월 {rows[0][0]:,.0f}원, 5년 납부 {man(paid5)}"
              f"(이자 {man(interest5)}, 원금 {man(paid5 - interest5)}), 5년 뒤 잔액 {man(rows[HOLD * 12 - 1][3])},"
              f" 책 식 비용 {man(cost)} = 매매가의 {cost / 600_000_000 * 100:.1f}%")

    print("\n상환 방식(4.0%, 30년)   첫 달        13번째 달     마지막 달    총 이자")
    names = {"annuity": "원리금균등", "principal": "원금균등", "grace": "거치 12개월", "graduated": "체증 +4%/년"}
    for kind, nm in names.items():
        rows = amortize_kr(L, 4.0, YEARS * 12, kind)
        print(f"  {nm:<12} {rows[0][0]:>12,.0f} {rows[12][0]:>12,.0f} {rows[-1][0]:>12,.0f}"
              f"  {man(sum(r[1] for r in rows)):>9}  잔액 {rows[-1][3]:,.0f}")


if __name__ == "__main__":
    main()
