"""11장: 살 때·가질 때의 세금과 비용(tax_kr.js acquisitionTax·propertyTax·jongbuTax·brokerageFee·stampTax)을
표준 라이브러리로 다시 쓴다. 규칙 값은 rules_kr.json 에서 옮겨 적은 상수다. 예시 값은 모두 가정이다."""
import math

def bracket_tax(br, x):                      # rules.js bracketTax
    tax, lo = 0.0, 0.0
    for hi, rate in br:
        top = math.inf if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax

def lookup(table, x):                        # rules.js lookup
    for hi, v in table:
        if hi is None or x <= hi:
            return v
    return table[-1][1]

def step(steps, x):                          # tax_kr.js stepLookup
    v = 0
    for mn, val in steps:
        if x >= mn:
            v = val
    return v

PROP_BR = [(60e6, 0.1), (150e6, 0.15), (300e6, 0.25), (None, 0.4)]
PROP_BR_ONE = [(60e6, 0.05), (150e6, 0.1), (300e6, 0.2), (None, 0.35)]
FMV_ONE = [(300e6, 43), (600e6, 44), (None, 45)]
JB_GEN = [(3e8, 0.5), (6e8, 0.7), (12e8, 1.0), (25e8, 1.3), (50e8, 1.5), (94e8, 2.0), (None, 2.7)]
JB_3P = [(3e8, 0.5), (6e8, 0.7), (12e8, 1.0), (25e8, 2.0), (50e8, 3.0), (94e8, 4.0), (None, 5.0)]
SALE_FEE = [(50e6, 0.6, 250000), (200e6, 0.5, 800000), (900e6, 0.4, None),
            (1200e6, 0.5, None), (1500e6, 0.6, None), (None, 0.7, None)]
STAMP = [(10e6, 0), (30e6, 20000), (50e6, 40000), (100e6, 70000), (1000e6, 150000), (None, 350000)]

def acq_rate(price):
    if price <= 600e6:
        return 1.0
    if price > 900e6:
        return 3.0
    return round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4

def acquisition_tax(price, area, houses=1, adjusted=False, temporary2=False):
    sur = None
    if houses == 2 and adjusted and not temporary2:
        sur = 8.0
    elif houses >= 3 and adjusted:
        sur = 12.0
    elif houses == 3 and not adjusted:
        sur = 8.0
    elif houses >= 4:
        sur = 12.0
    rate = sur if sur is not None else acq_rate(price)
    tax = round(price * rate / 100)
    edu = round(price * ((4.0 - 2) * 0.2 if sur is not None else rate * 0.1) / 100)
    nong = round(price * (((rate - 2) * 0.1 if sur is not None else 0.2) if area > 85 else 0) / 100)
    return rate, tax, edu, nong, tax + edu + nong        # 생애최초 감면은 이 예시에서 쓰지 않는다

def property_tax(official, one_home):
    special = one_home and official <= 900e6
    fmv = lookup(FMV_ONE, official) if one_home else 60
    base = official * fmv / 100
    tax = bracket_tax(PROP_BR_ONE if special else PROP_BR, base)
    return fmv, base, tax, base * 0.14 / 100, tax * 0.2

def jongbu_tax(prices, one_home, age=0, hold=0):
    total = sum(prices)
    ded = 1200e6 if one_home else 900e6
    base = max(0, total - ded) * 60 / 100
    calc = bracket_tax(JB_3P if len(prices) >= 3 else JB_GEN, base)
    pt = sum(property_tax(p, one_home and len(prices) == 1)[2] for p in prices)
    credit_prop = pt * (max(0, total - ded) / total if total else 0)
    after = max(0, calc - credit_prop)
    pct = min(80, step([(60, 20), (65, 30), (70, 40)], age) + step([(5, 20), (10, 40), (15, 50)], hold)) if one_home else 0
    tax = after * (1 - pct / 100)
    return base, calc, credit_prop, pct, tax, tax * 0.2

def brokerage(amount):
    row = SALE_FEE[-1]
    for r in SALE_FEE:
        if r[0] is None or amount < r[0]:
            row = r
            break
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return round(fee), round(fee * 1.1)

def stamp(amount):
    if amount <= 100e6:
        return 0
    return next(t for hi, t in STAMP if hi is None or amount <= hi)

def payment(L, rate_pct, n):                 # engine.js payment
    i = rate_pct / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)

def man(x):
    return f"{x / 1e4:,.2f}만"

if __name__ == "__main__":
    rate, tax, edu, nong, total = acquisition_tax(800e6, 84, 1, True)
    fee, fee_vat = brokerage(800e6)
    st = stamp(800e6)
    print(f"[살 때] 8억·84㎡·1주택: 세율 {rate}%, 취득세 {man(tax)}, 교육세 {man(edu)}, 농특세 {man(nong)}, 합계 {man(total)}")
    print(f"  중개보수 {man(fee)} (부가세 포함 {man(fee_vat)}), 인지세 {man(st)}")
    print(f"  살 때 합계: 부가세 제외 {man(total + fee + st)} / 부가세 포함 {man(total + fee_vat + st)}")
    loan = min(800e6 * 0.40, 600e6)
    m = payment(loan, 4.0, 360)
    print(f"[대출] LTV 40% {loan / 1e8:.1f}억, 4%·30년 월 {man(m)}, 연 {man(m * 12)}, DSR 40% 최소 소득 {man(m * 12 / 0.4)}")
    print(f"  자기자금 = 8억 - 3.2억 + 취득 비용(부가세 포함) = {(800e6 - loan + total + fee_vat + st) / 1e8:.4f}억")
    for off in (600e6, 1500e6):
        fmv, base, t, city, e = property_tax(off, True)
        jb = jongbu_tax([off], True, age=45, hold=3)
        print(f"[가질 때] 공시 {off / 1e8:.0f}억 1주택: 공정시장가액 {fmv}%, 과표 {base / 1e8:.2f}억, 재산세 {man(t)}"
              f" + 도시 {man(city)} + 교육 {man(e)} = {man(t + city + e)}")
        print(f"  종부세 과표 {jb[0] / 1e8:.2f}억, 산출 {man(jb[1])}, 재산세 공제 {man(jb[2])}, 종부세 {man(jb[4])}, 농특 {man(jb[5])}")
    r2 = acquisition_tax(800e6, 84, 2, True)
    print(f"[중과] 조정지역 2주택 8억: 세율 {r2[0]}%, 취득세 {man(r2[1])}, 교육세 {man(r2[2])}, 합계 {man(r2[4])}")
    r3 = acquisition_tax(1000e6, 120, 1, False)
    print(f"[85㎡ 초과] 10억·120㎡: 취득세 {man(r3[1])}, 교육세 {man(r3[2])}, 농특세 {man(r3[3])}, 합계 {man(r3[4])}")
