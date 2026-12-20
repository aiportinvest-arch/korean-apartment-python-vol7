# ch19_try_b.py — 방법 화면이 말하는 '검증'의 두 계산 방식을 표준 라이브러리로 비교한다.
# 사이트 엔진(rules.js bracketTax)은 구간을 잘라 더하고, 독립 계산(cross_check_kr.py)은 누진공제 방식으로 계산한다.
# 구간표 값은 규칙표(rules_kr.json, 기준일 2026-11-11)에서 옮겨 적었다. 금액은 원.
import sys
sys.stdout.reconfigure(encoding="utf-8")
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]   # cgtBrackets
PROP = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]                                                # propTaxBrackets

def slice_tax(tbl, x):                     # 엔진 방식: 구간마다 (min(x, 상한) − 하한) × 세율
    tax, lo = 0.0, 0.0
    for hi, p in tbl:
        top = float("inf") if hi is None else hi
        if x > lo: tax += (min(x, top) - lo) * p / 100
        if x <= top: break
        lo = top
    return tax
def deductions(tbl):                       # 누진공제 = Σ 구간 하한 × (이번 세율 − 이전 세율)
    out, ded, prev, lo = [], 0.0, 0.0, 0.0
    for hi, p in tbl:
        ded += lo * (p - prev) / 100; out.append((hi, p, ded)); prev = p
        lo = hi if hi is not None else lo
    return out
def deduct_tax(tbl, x):                    # 독립 방식: x × 그 구간 세율 − 누진공제
    for hi, p, d in deductions(tbl):
        if hi is None or x <= hi: return x * p / 100 - d

print("양도소득세 기본세율의 누진공제(만원): " + ", ".join(f"{p}% {d / 1e4:,.0f}" for _, p, d in deductions(CGT)))
print("재산세 표준세율의 누진공제(원): " + ", ".join(f"{p}% {d:,.0f}" for _, p, d in deductions(PROP)))
print("  같은 표를 '구간별 기본액'으로 쓰면: " + ", ".join(f"{hi / 1e4:,.0f}만 초과분부터 {slice_tax(PROP, hi):,.0f}원" for hi, _ in PROP[:-1]))

for name, tbl, top in (("양도소득세", CGT, 2e9), ("재산세", PROP, 1.5e9)):
    xs = [top * k / 4000 for k in range(4001)]
    xs += [h + e for h, _ in tbl if h for e in (-1, 0, 1)]                     # 경계 ±1원
    diff = max(abs(slice_tax(tbl, x) - deduct_tax(tbl, x)) for x in xs)
    print(f"{name}: 과세표준 {len(xs):,}점에서 두 방식의 최대 차이 {diff:.6f}원")

# 경계에서 세액이 이어지는지(한계세율만 바뀌고 세액은 뛰지 않는다)
for h, _ in CGT[:-1]:
    a, b = slice_tax(CGT, h), slice_tax(CGT, h + 1)
    print(f"  {h / 1e4:>9,.0f}만: 세액 {a:>13,.0f} → +1원이면 {b:>13,.0f} (늘어난 세금 {b - a:.2f}원)")

# 6억~9억 취득세율 식 (가액×2/3억 − 3)% 이 양쪽 경계에서 1%·3% 와 이어지는지
rate = lambda p: 1.0 if p <= 6e8 else 3.0 if p > 9e8 else round((p / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
print("취득세율 경계: " + ", ".join(f"{p / 1e8:.4f}억 {rate(p):.4f}%" for p in (6e8, 6e8 + 1e4, 7.5e8, 9e8 - 1e4, 9e8, 9e8 + 1e4)))
