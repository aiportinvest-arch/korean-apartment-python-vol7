"""5장 직접 해 볼 것: 전월세 함수 일곱 개와 화면의 신호 판정(가정으로 만든 예시 값).
kr.js 의 conversionCapPct·jeonseToWolse·wolseToJeonse·impliedConversionPct·tenantCompare·depositSafety·landlordYield,
tax_kr.js 의 brokerageFee(임대차), jeonse.html 의 신호(80%·90%)와 하락률 식을 옮겼다. 표준 라이브러리만 쓴다."""
import sys

CAP_SPREAD, CAP_MAX = 2.0, 10.0                     # rules_kr.json jeonseConversionCap
BROKER_LEASE = [(5e7, .5, 2e5), (1e8, .4, 3e5), (6e8, .3, None), (1.2e9, .4, None), (1.5e9, .5, None), (None, .6, None)]


def conversion_cap(base_pct):
    return min(CAP_MAX, base_pct + CAP_SPREAD)


def jeonse_to_wolse(jeonse, wolse_deposit, rate_pct):
    return (jeonse - wolse_deposit) * rate_pct / 100 / 12


def wolse_to_jeonse(wolse_deposit, monthly, rate_pct):
    return wolse_deposit + monthly * 12 / (rate_pct / 100)


def implied_pct(jeonse, wolse_deposit, monthly):
    return monthly * 12 / (jeonse - wolse_deposit) * 100 if jeonse - wolse_deposit > 0 else None


def tenant_compare(jeonse, wolse_deposit, wolse_monthly, loan_ratio, loan_rate, deposit_rate):
    j_loan = jeonse * loan_ratio / 100
    j_m = j_loan * loan_rate / 1200 + (jeonse - j_loan) * deposit_rate / 1200
    w_m = wolse_monthly + wolse_deposit * deposit_rate / 1200
    return j_m, w_m, w_m - j_m, implied_pct(jeonse, wolse_deposit, wolse_monthly)


def deposit_safety(price, deposit, senior=0):
    return deposit / price * 100, (senior + deposit) / price * 100


def signal(risk_pct):  # jeonse.html 72행
    return "위험" if risk_pct >= 90 else "주의" if risk_pct >= 80 else "비교적 안전"


def landlord_yield(price, deposit, monthly, deposit_rate, vacancy_months=0):
    income = monthly * max(0, 12 - vacancy_months) + deposit * deposit_rate / 100
    invested = price - deposit
    return income, invested, income / invested * 100 if invested > 0 else None


def broker_lease(deposit, monthly):  # 환산액 = 보증금 + 월세×100 (5천만 미만이면 ×70), 부가세 별도
    amount = deposit + monthly * 100
    if amount < 5e7:
        amount = deposit + monthly * 70
    row = next(r for r in BROKER_LEASE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return amount, round(fee), round(fee * 1.1)


def man(x, d=0):
    a = x / 1e4
    return (f"{int(a // 10000)}억 {a % 10000:,.{d}f}만" if a >= 10000 else f"{a:,.{d}f}만").replace(" 0만", "")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    cap = conversion_cap(3.00)
    print(f"[①] 법정 전환율 상한 = min({CAP_MAX:.0f}%, 기준금리 3.00% + {CAP_SPREAD:.0f}%p) = {cap:.1f}%")
    for cv in (cap - 1, cap, cap + 1):  # 화면의 전환율 ±1%p 표
        print(f"     전세 3억 → 보증금 5,000만 월세, 전환율 {cv:.2f}%: 월 {jeonse_to_wolse(3e8, 5e7, cv):,.0f}원")
    print(f"     보증금 5,000만 + 월세 90만 → 전세 환산(5.0%) {man(wolse_to_jeonse(5e7, 9e5, cap))},"
          f" 내재 전환율 {implied_pct(3e8, 5e7, 9e5):.2f}%")
    print("[②] 전세 3억(대출 2억 4.0%) vs 보증금 5,000만 + 월세 90만, 예금 2.5%")
    for ratio, label in ((200 / 300 * 100, "대출 비율 66.666…%(정확히 2억)"), (66.67, "대출 비율 66.67%(화면 입력)")):
        j_m, w_m, diff, imp = tenant_compare(3e8, 5e7, 9e5, ratio, 4.0, 2.5)
        print(f"     {label}: 전세 월 {j_m:,.0f}원, 월세 월 {w_m:,.0f}원, 차이 {diff:,.0f}원(연 {diff * 12:,.0f}원)")
    print("[③] 보증금 3억, 선순위 8,000만")
    for price in (4e8, 3.6e8):
        jr, rr = deposit_safety(price, 3e8, 8e7)
        drop = max(0, (price - 3e8 - 8e7) / price * 100)
        print(f"     시세 {man(price)}: 전세가율 {jr:.1f}%, (선순위+보증금)÷시세 {rr:.1f}% → {signal(rr)},"
              f" 보증금과 같아지는 하락률 {drop:.1f}%")
    for senior in (0, 2e7, 6e7):
        rr = deposit_safety(4e8, 3e8, senior)[1]
        print(f"     시세 4억·선순위 {man(senior) if senior else '0'}: {rr:.1f}% → {signal(rr)}")
    print("[④] 임대인: 매매가 5억, 보증금 5,000만, 월세 100만, 보증금 운용 2.5%")
    for vac in (0, 1):
        inc, inv, y = landlord_yield(5e8, 5e7, 1e6, 2.5, vac)
        print(f"     공실 {vac}개월: 연 수입 {man(inc)}, 투입 자금 {man(inv)}, 수익률 {y:.2f}%"
              f" (매매가로 나누면 {inc / 5e8 * 100:.2f}%)")
    inc, inv, y = landlord_yield(4e8, 3e8, 0, 2.5)
    print(f"     전세만 3억 받은 4억 집: 연 수입 {man(inc)}, 투입 {man(inv)}, 수익률 {y:.2f}%")
    print("[중개보수 상한(임대차)]")
    for dep, mon, label in ((3e8, 0, "전세 3억"), (5e7, 9e5, "보증금 5,000만 + 월세 90만"), (1e7, 5e5, "보증금 1,000만 + 월세 50만")):
        amount, fee, total = broker_lease(dep, mon)
        print(f"     {label}: 환산액 {man(amount)}, 상한 {man(fee)}(부가세 포함 {man(total, 1)})")
