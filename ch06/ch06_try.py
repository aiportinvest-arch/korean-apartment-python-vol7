"""6장 직접 해 볼 것 1: 갭투자의 비용 계산과 최악 시나리오(가정으로 만든 예시 값).
tax_kr.js 의 acquisitionTax·brokerageFee·propertyTax(다주택 쪽), kr.js 의 gapRisk·gapWorstCase 를 옮겼다. 표준 라이브러리만 쓴다."""
import sys

BROKER_SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]
PROP_GEN = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]   # 재산세 표준세율, 공정시장가액비율 60%


def bracket(table, x):
    tax, lo = 0.0, 0.0
    for hi, r in table:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * r / 100
        if x <= top:
            break
        lo = top
    return tax


def acq_tax(price, houses=2, adjusted=False, area=84):  # 생애최초 감면 없음(갭투자는 firstHome: false)
    sur = 8.0 if (houses == 2 and adjusted) or (houses == 3 and not adjusted) else \
        12.0 if (houses >= 3 and adjusted) or houses >= 4 else None
    rate = sur if sur is not None else 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
    edu_pct = (4.0 - 2) * 0.2 if sur is not None else rate * 0.1
    nong_pct = 0 if area <= 85 else ((rate - 2) * 0.1 if sur is not None else 0.2)
    return round(price * rate / 100), round(price * edu_pct / 100), round(price * nong_pct / 100)


def broker_sale(amount):
    row = next(r for r in BROKER_SALE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return round(fee), round(fee * 1.1)  # (부가세 별도 상한, 부가세 포함 total) 둘 다 반올림 전 값에서


def property_tax(official):  # 1세대1주택이 아닌 경우: 과표 = 공시 × 60%
    base = official * 0.6
    tax = bracket(PROP_GEN, base)
    return tax, base * 0.0014, tax * 0.2


def gap_risk(price, jeonse):
    return [(d, jeonse * d / 100) for d in (0, 10, 20)], (price - jeonse) / price * 100, jeonse / price * 100


def gap_worst(price, jeonse, loan, drop_price, drop_jeonse, houses=2, adjusted=False):
    cash_in = price - jeonse - loan + sum(acq_tax(price, houses, adjusted))  # 중개보수·기타 비용은 빠져 있다
    now = price * (1 - drop_price / 100)
    return now, jeonse * drop_jeonse / 100, now - loan - jeonse, cash_in


def man(x):
    s, a = ("−" if x < 0 else ""), round(abs(x) / 1e4)
    return s + ((f"{a // 10000}억" + (f" {a % 10000:,}만" if a % 10000 else "")) if a >= 10000 else f"{a:,}만") + "원"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    P, J = 5e8, 4e8
    tax, edu, nong = acq_tax(P)
    fee, fee_vat = broker_sale(P)
    print(f"매매가 5억·전세 4억·대출 없음·2주택(비조정): 취득세 {man(tax)} + 교육세 {man(edu)} + 농특세 {man(nong)},"
          f" 매수 중개 {man(fee)}(부가세 포함 {man(fee_vat)})")
    pt, city, pedu = property_tax(3.5e8)
    hold = pt + city + pedu
    print(f"보유세(공시 3억 5,000만): 재산세 {pt:,.0f} + 도시지역분 {city:,.0f} + 교육세 {pedu:,.0f} = {hold:,.0f}원/년")
    cash_book = P - J + tax + edu + fee
    print(f"자기자금(책 식, 부가세 제외) {man(cash_book)}, 부가세 포함 {man(P - J + tax + edu + fee_vat)}")
    print("\n2년 뒤 가격  매도가     매도 중개   순손익(책 식)   자기자금 대비")
    for ch in (10, 0, -10, -20):
        sale = P * (1 + ch / 100)
        sell_fee = broker_sale(sale)[0]
        net = (sale - P) - (tax + edu + fee) - hold * 2 - sell_fee
        print(f"  {ch:+4d}%   {man(sale):>11} {man(sell_fee):>8} {man(net):>14}   {net / cash_book * 100:+7.1f}%")
    rows, brk, ratio = gap_risk(P, J)
    print(f"\ngapRisk: 전세가율 {ratio:.1f}%, 매매가가 전세금과 같아지는 하락률 {brk:.1f}%")
    print("  " + ", ".join(f"전세 −{d}% → 반환 필요 {man(v)}" for d, v in rows))
    for adj in (False, True):
        print(f"gapWorstCase({'조정대상지역' if adj else '비조정'}):")
        for p, j in ((10, 10), (20, 10), (20, 20)):
            now, need, eq, ci = gap_worst(P, J, 0, p, j, adjusted=adj)
            print(f"  매매 −{p}%·새 전세 −{j}%: 시세 {man(now)}, 반환 부담 {man(need)}, 남는 지분 {man(eq)}, cashIn {man(ci)}")
