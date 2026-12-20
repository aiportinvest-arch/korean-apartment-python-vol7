"""11장 b: 팔 때의 양도소득세(tax_kr.js capitalGainsTax)를 다시 쓰고, 조건별로 비교한다.
규칙 값은 rules_kr.json 에서 옮겨 적은 상수다. 예시 값은 모두 가정이다."""
import math

CGT_BR = [(14e6, 6), (50e6, 15), (88e6, 24), (150e6, 35), (300e6, 38), (500e6, 40), (1000e6, 42), (None, 45)]
LTD_GENERAL = [(y, 6 + 2 * (y - 3)) for y in range(3, 16)]          # 3년 6% … 15년 30%
LTD_ONE_HOLD = [(y, 4 * y) for y in range(3, 11)]                    # 3년 12% … 10년 40%
LTD_ONE_RES = [(2, 8)] + [(y, 4 * y) for y in range(3, 11)]          # 2년 8%, 3년 12% … 10년 40%
LIMIT, BASIC, LOCAL = 1200e6, 2.5e6, 10
SHORT = {"lt1y": 70, "lt2y": 60}
SUR = {2: 20, 3: 30}


def bracket_tax(br, x):
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = math.inf if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def step(steps, x):
    v = 0
    for mn, val in steps:
        if x >= mn:
            v = val
    return v


def cgt(sale, buy, exp=0, hold=10, resid=10, houses=1, adjusted=False, one_home=True):
    gain = sale - buy - exp
    taxable = gain
    if one_home:
        if sale <= LIMIT:
            return dict(gain=gain, taxable=0, ltd=0, base=0, tax=0, total=0, how="비과세")
        taxable = gain * (sale - LIMIT) / sale                       # 12억 초과분 안분
    if gain <= 0:
        return dict(gain=gain, taxable=0, ltd=0, base=0, tax=0, total=0, how="차익 없음")
    sur = SUR.get(min(houses, 3), 0) if adjusted else 0             # cgtSurchargeActive = true
    ltd = 0
    if not sur:
        if one_home:
            ltd = min(80, step(LTD_ONE_HOLD, hold) + (step(LTD_ONE_RES, resid) if hold >= 3 else 0))
        else:
            ltd = step(LTD_GENERAL, hold)
    base = max(0, taxable * (1 - ltd / 100) - BASIC)
    tax, how = bracket_tax(CGT_BR, base) + base * sur / 100, f"기본세율+{sur}%p" if sur else "기본세율"
    if hold < 1 and base * SHORT["lt1y"] / 100 > tax:
        tax, how = base * SHORT["lt1y"] / 100, "1년 미만 70%"
    elif 1 <= hold < 2 and base * SHORT["lt2y"] / 100 > tax:
        tax, how = base * SHORT["lt2y"] / 100, "2년 미만 60%"
    return dict(gain=gain, taxable=taxable, ltd=ltd, base=base, tax=tax, total=tax * (1 + LOCAL / 100), how=how)


def line(title, r):
    print(f"{title:<28} 차익 {r['gain'] / 1e8:5.2f}억 과세차익 {r['taxable'] / 1e4:9,.0f}만 장특 {r['ltd']:>2}%"
          f" 과표 {r['base'] / 1e4:9,.0f}만 세금+지방 {r['total'] / 1e4:9,.1f}만 ({r['how']})")


if __name__ == "__main__":
    line("15억 매도·10년 보유·거주", cgt(1500e6, 800e6))
    line("12억 매도(비과세 경계)", cgt(1200e6, 800e6))
    line("12억 1원 넘게 매도", cgt(1200e6 + 1, 800e6))
    line("15억·5년 보유·거주 0년", cgt(1500e6, 800e6, hold=5, resid=0))
    line("15억·5년 보유·거주 5년", cgt(1500e6, 800e6, hold=5, resid=5))
    line("9억·조정 2주택·5년", cgt(900e6, 600e6, hold=5, resid=0, houses=2, adjusted=True, one_home=False))
    line("9억·비조정 2주택·5년", cgt(900e6, 600e6, hold=5, resid=0, houses=2, adjusted=False, one_home=False))
    line("9억·조정 3주택·5년", cgt(900e6, 600e6, hold=5, resid=0, houses=3, adjusted=True, one_home=False))
    line("9억·일반·보유 0.5년", cgt(900e6, 600e6, hold=0.5, resid=0, one_home=False))
    line("9억·일반·보유 1.5년", cgt(900e6, 600e6, hold=1.5, resid=0, one_home=False))
    print("\n15억 매도, 보유=거주 연수별 세금+지방소득세")
    for y in (2, 3, 5, 8, 10):
        r = cgt(1500e6, 800e6, hold=y, resid=y)
        print(f"  {y:>2}년: 장특 {r['ltd']:>2}%, {r['total'] / 1e4:8,.1f}만")
