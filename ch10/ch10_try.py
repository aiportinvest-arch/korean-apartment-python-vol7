"""10장: 재건축·재개발 시나리오(kr.js redevelopment, tax_kr.js redevLevy)를 표준 라이브러리로 다시 쓴다.
예시 값은 모두 가정이다. 금액 단위는 원."""

# rules_kr.json 의 redevLevyBrackets: [구간 상한(원), 세율 %], 마지막 상한 None = 무한대
LEVY_BRACKETS = [(80_000_000, 0), (130_000_000, 10), (180_000_000, 20),
                 (230_000_000, 30), (280_000_000, 40), (None, 50)]


def bracket_tax(brackets, x):
    """rules.js bracketTax: 누진 구간 세액"""
    tax, lo = 0.0, 0.0
    for hi, rate in brackets:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def redev_levy(avg_gain_per_member, members=1):
    return bracket_tax(LEVY_BRACKETS, avg_gain_per_member) * members


def redevelopment(s):
    prop = (s["afterTotal"] - s["totalCost"]) / s["priorTotal"] * 100
    right = s["priorAppraisal"] * prop / 100
    contrib = s["newUnitPrice"] - right          # 양수 = 추가 분담금, 음수 = 환급
    levy = redev_levy(s.get("avgExcessGain", 0), 1)  # 화면은 언제나 1인 몫
    rows = []
    for delay in (0, 3, 6):                       # 엔진은 delayYears 를 쓰지 않는다
        years = s["baseYears"] + delay
        finance = s["purchasePrice"] * s["financeRatePct"] / 100 * years  # 단리
        invested = s["purchasePrice"] + max(contrib, 0) + finance + levy
        net = s["marketAfter"] + max(-contrib, 0) - invested
        rows.append((delay, years, finance, invested, net, net / invested * 100))
    return prop, right, contrib, levy, rows


def eok(x):
    return f"{x / 1e8:,.4f}억"


def show(title, s):
    prop, right, contrib, levy, rows = redevelopment(s)
    print(f"[{title}]")
    print(f"  비례율 {prop:.2f}%, 권리가액 {eok(right)}, "
          f"{'추가 분담금' if contrib >= 0 else '환급금'} {eok(abs(contrib))}, 환수금(1인) {levy / 1e4:,.0f}만")
    print("  지연  기간   금융 비용       총 투입        순이익     수익률")
    for d, y, f, inv, net, pct in rows:
        print(f"  +{d}년 {y:>3}년 {eok(f):>12} {eok(inv):>12} {eok(net):>12} {pct:>7.1f}%")
    return rows


DEFAULT = dict(priorAppraisal=500e6, priorTotal=500e8, afterTotal=900e8,
               totalCost=300e8, newUnitPrice=800e6, purchasePrice=900e6,
               financeRatePct=4, baseYears=8, marketAfter=1800e6, avgExcessGain=100e6)
CASE = dict(priorAppraisal=600e6, priorTotal=700e8, afterTotal=1200e8, totalCost=400e8,
            newUnitPrice=900e6, purchasePrice=800e6, financeRatePct=4, baseYears=8,
            marketAfter=1200e6, avgExcessGain=200e6)

show("화면 기본값", DEFAULT)
rows = show("가정 사례: 종전 700억·종후 1,200억·사업비 400억", CASE)
print(f"  지연 3년마다 순이익 변화: {eok(rows[1][4] - rows[0][4])} (= 8억 x 4% x 3년)")

print("[환수금 구간표: 1인당 평균 초과이익 -> 1인 환수금]")
for g in (80e6, 100e6, 130e6, 200e6, 300e6):
    print(f"  {g / 1e8:.1f}억 -> {redev_levy(g) / 1e4:,.0f}만")

print("[종후자산 총액 변동(가정 사례)]")
for d in (-20, -10, 0, 10, 20):
    p, _, c, _, r = redevelopment({**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)})
    print(f"  {d:+d}%: 비례율 {p:.1f}%, 분담금 {eok(c)}, 기준 기간 순이익 {eok(r[0][4])}")

p2, _, c2, _, _ = redevelopment({**CASE, "totalCost": 500e8})
print(f"[사업비 500억] 비례율 {p2:.1f}%, 분담금 {eok(c2)}")
