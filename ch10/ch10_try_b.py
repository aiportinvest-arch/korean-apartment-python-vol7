"""10장 b: 재건축 계산의 손익분기와 엔진의 두 가지 버릇(delayYears 무시, 조합원 수 미사용)을 확인한다.
값은 모두 가정이다. 금액 단위는 원."""

LEVY = [(80_000_000, 0), (130_000_000, 10), (180_000_000, 20),
        (230_000_000, 30), (280_000_000, 40), (None, 50)]


def bracket_tax(br, x):
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def net_at(s, delay):
    """kr.js run(delay) 의 순이익 한 줄"""
    prop = (s["afterTotal"] - s["totalCost"]) / s["priorTotal"] * 100
    contrib = s["newUnitPrice"] - s["priorAppraisal"] * prop / 100
    levy = bracket_tax(LEVY, s.get("avgExcessGain", 0))
    years = s["baseYears"] + delay + s.get("delayYears", 0) * 0   # kr.js:264 와 같은 '* 0'
    invested = s["purchasePrice"] + max(contrib, 0) + s["purchasePrice"] * s["financeRatePct"] / 100 * years + levy
    return s["marketAfter"] + max(-contrib, 0) - invested, years, contrib


def bisect(f, lo, hi, n=100):
    flo = f(lo)
    for _ in range(n):
        mid = (lo + hi) / 2
        if (f(mid) > 0) == (flo > 0):
            lo, flo = mid, f(mid)
        else:
            hi = mid
    return (lo + hi) / 2


CASE = dict(priorAppraisal=600e6, priorTotal=700e8, afterTotal=1200e8, totalCost=400e8,
            newUnitPrice=900e6, purchasePrice=800e6, financeRatePct=4, baseYears=8,
            marketAfter=1200e6, avgExcessGain=200e6)

# 1) 기준 기간 순이익이 0이 되는 종후자산 변동률
d0 = bisect(lambda d: net_at({**CASE, "afterTotal": CASE["afterTotal"] * (1 + d / 100)}, 0)[0], -50, 50)
print(f"손익분기 종후자산 변동: {d0:+.2f}%  (종후자산 {CASE['afterTotal'] * (1 + d0 / 100) / 1e8:,.1f}억)")

# 2) 손익분기 입주 후 시세
m0 = bisect(lambda m: net_at({**CASE, "marketAfter": m}, 0)[0], 5e8, 30e8)
print(f"손익분기 입주 후 시세: {m0 / 1e8:.4f}억 (가정 12억보다 {(m0 - CASE['marketAfter']) / 1e4:,.0f}만 높아야)")

# 3) 손익분기 기간: 화면 기본값은 몇 년까지 버티나
DEFAULT = dict(priorAppraisal=500e6, priorTotal=500e8, afterTotal=900e8, totalCost=300e8,
               newUnitPrice=800e6, purchasePrice=900e6, financeRatePct=4, baseYears=8,
               marketAfter=1800e6, avgExcessGain=100e6)
y0 = bisect(lambda y: net_at({**DEFAULT, "baseYears": y}, 0)[0], 1, 60)
print(f"화면 기본값의 손익분기 총 기간: {y0:.2f}년 (기준 8년, 지연 여유 {y0 - 8:.2f}년)")

# 4) 환급 쪽 분기: 권리가액이 분양가보다 크면
net, _, c = net_at({**CASE, "newUnitPrice": 600e6}, 0)
print(f"분양가 6억이면 분담금 {c / 1e8:.4f}억(음수=환급), 기준 순이익 {net / 1e8:.4f}억")

# 5) delayYears 를 넣어도 기간은 그대로
print("delayYears=3 넣은 첫 줄 기간:", net_at({**CASE, "delayYears": 3}, 0)[1], "년")

# 6) 조합원 수: 엔진은 1인 몫만 쓴다. 조합 전체 환수금은 화면에 없다
one = bracket_tax(LEVY, CASE["avgExcessGain"])
print(f"환수금 1인 {one / 1e4:,.0f}만, 조합원 1,000명이면 조합 전체 {one * 1000 / 1e8:,.0f}억 (화면 미표시)")
