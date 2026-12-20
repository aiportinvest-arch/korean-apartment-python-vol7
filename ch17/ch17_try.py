# ch17_try.py — 대출 화면(mortgage.html)의 상환 방식 비교·DSR 한도·금리 사다리·금리×대출액 격자·금리 범위 팬을
# 표준 라이브러리만으로 다시 계산한다. 입력은 화면 기본값(대출 4억, 30년, 금리 4.88%, 연소득 9,000만, 시세 8억).
# 규칙표 값(rules_kr.json, 기준일 2026-11-11)은 상수로 옮겨 적었다.
import sys
sys.stdout.reconfigure(encoding="utf-8")
LTV = {"regulated": 40, "nonRegulated": 70, "firstTime": 70}
METRO_CAP = [(1.5e9, 6e8), (2.5e9, 4e8), (None, 2e8)]        # loanMetroCap
STRESS = {"metroRegulated": 3.0, "other": 1.5}                 # stressRatePct
DSR_BANK = 40                                                   # dsrLimitPct.bank

def man(x):  # 원 → "N억 N만" (common.js krw 와 같은 반올림: 만원 단위, 0.5 는 올림)
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return s + (f"{m // 10000}억 {m % 10000:,}만" if m >= 10000 and m % 10000 else f"{m // 10000}억" if m >= 10000 else f"{m:,}만")

def payment(L, r, n):
    i = r / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)

def solve(fn, target, lo, hi, tol):  # engine.js solve: 이분법 200회
    flo = fn(lo) - target
    if flo * (fn(hi) - target) > 0: return None
    for _ in range(200):
        if hi - lo <= tol: break
        mid = (lo + hi) / 2; f = fn(mid) - target
        if f * flo <= 0: hi = mid
        else: lo, flo = mid, f
    return (lo + hi) / 2

def amortize(L, r, months, kind="annuity", grace=12, step=4):  # kr.js amortizeKr → [(pay, interest)]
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
    else:  # graduated: 매년 step% 증가, 첫 달 상환액 P0 는 잔액이 0 이 되도록 이분법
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
print("상환 방식 비교 (대출 4억 · 30년 · 4.88%)")
for kind, name in [("annuity", "원리금균등"), ("principal", "원금균등"), ("grace", "거치식(12개월)"), ("graduated", "체증식(+4%/년)")]:
    rows = amortize(L, r, n * 12, kind)
    print(f"  {name:10s} 첫 달 {man(rows[0][0])}  마지막 달 {man(rows[-1][0])}  총 이자 {man(sum(x[1] for x in rows))}")

# 한도: LTV·수도권 가격 구간·DSR(스트레스 +3.0%p, 신규 대출 첫 12개월 원리금) 중 가장 낮은 값
by_ltv = price * LTV["regulated"] / 100
cap = next(v for hi, v in METRO_CAP if hi is None or price <= hi)
stress = STRESS["metroRegulated"]
first_year = lambda amt: sum(p for p, _ in amortize(amt, r + stress, n * 12)[:12])
dsr = first_year(L) / income * 100
dsr_max = solve(first_year, income * DSR_BANK / 100, 0, 5e10, 1)
print(f"\nLTV 한도 {man(by_ltv)} · 수도권 한도 {man(cap)} · DSR {dsr:.1f}% · DSR 40% 한도 {man(dsr_max)}")
print(f"최대 대출 = {man(min(by_ltv, cap, dsr_max))} (입력 4억이 넘으면 loan_over_limit 경고)")

pay = lambda amt, rr: payment(amt, rr, n * 12)
p0 = pay(L, r)
print(f"\n금리 사다리: 기준 {man(p0)}, 0.25%p 한 칸 {man(pay(L, r + .25) - p0)}")
print("  " + ", ".join(f"{r + k * .25:.2f}% {'+' if k > 0 else ''}{man(pay(L, r + k * .25) - p0)}" for k in range(6, -7, -1) if k))
amts = [round(L * f / 1e6) * 1e6 for f in (.7, .85, 1, 1.15, 1.3)]
print("\n금리×대출액 첫 달 상환액\n  금리  | " + " | ".join(man(a) for a in amts))
for d in (-1, -.5, 0, .5, 1):
    print(f"  {r + d:.2f}% | " + " | ".join(man(pay(a, r + d)) for a in amts))

# 금리 범위 팬: 신규취급 금리(2021.01~2026.09, 69개월) 월 차분을 고정 시드로 다시 뽑은 12개월 경로 500개
HIST = [2.63, 2.66, 2.73, 2.73, 2.69, 2.74, 2.81, 2.88, 3.01, 3.26, 3.51, 3.63, 3.85, 3.88, 3.84, 3.9, 3.9, 4.04,
        4.16, 4.35, 4.79, 4.82, 4.74, 4.63, 4.58, 4.56, 4.4, 4.24, 4.21, 4.26, 4.28, 4.31, 4.35, 4.56, 4.48, 4.16,
        3.99, 3.96, 3.94, 3.93, 3.91, 3.71, 3.5, 3.51, 3.74, 4.05, 4.3, 4.25, 4.27, 4.23, 4.17, 3.98, 3.87, 3.93,
        3.96, 3.96, 3.96, 3.98, 4.17, 4.23, 4.29, 4.32, 4.34, 4.31, 4.32, 4.36, 4.48, 4.66, 4.88]
def rng(seed):  # terminal.js rng (32비트 정수 연산)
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
print(f"\n금리 범위 팬: 월 차분 평균 {sum(ch) / len(ch):+.4f}%p, 12개월 뒤 5·50·95% = "
      + " / ".join(f"{quant(ends, q):.2f}%" for q in (.05, .5, .95)))
print(f"갈아타기 선 {refi:.2f}% 이하로 끝난 경로 {sum(e <= refi for e in ends)}개 / 500 = {sum(e <= refi for e in ends) / 5:.0f}%")
