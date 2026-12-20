# ch12_try.py - 미국판 대출: 월 상환, 항목별 공제와 표준공제, PMI가 끝나는 달
# 규칙 값은 rules_us.json(2026 세무연도)에서 옮겨 적은 상수다. 사례 숫자는 가정이다.

STD_DEDUCTION = {"mfj": 32200, "single": 16100, "hoh": 24150}
SALT_CAP, SALT_MAGI, SALT_RATE, SALT_FLOOR = 40400, 505000, 30, 10000
PMI_REQUEST_LTV, PMI_AUTO_LTV = 0.80, 0.78
CONFORMING_LIMIT = 832750


def payment(loan, rate_pct, n):
    i = rate_pct / 1200
    return loan / n if i == 0 else loan * i / (1 - (1 + i) ** -n)


def amortize(loan, rate_pct, n):
    rows, bal, pay = [], loan, payment(loan, rate_pct, n)
    for m in range(1, n + 1):
        it = bal * rate_pct / 1200
        prin = min(pay - it, bal)
        bal -= prin
        rows.append((m, it, prin, max(bal, 0.0)))
    return rows


def salt_cap(magi=None):
    if magi is None:
        return SALT_CAP
    over = max(0, magi - SALT_MAGI)
    return max(SALT_FLOOR, SALT_CAP - over * SALT_RATE / 100)


def itemize_saving(interest, prop_tax, state_tax=0, filing="mfj", magi=None, marginal=22):
    salt = min(prop_tax + state_tax, salt_cap(magi))
    itemized = interest + salt
    extra = max(0, itemized - STD_DEDUCTION[filing])
    return itemized, extra, extra * marginal / 100


def pmi_end(rows, price, ratio):
    for m, _, _, bal in rows:
        if bal <= ratio * price:
            return m
    return None


def usd(x):
    return f"${x:,.0f}"


if __name__ == "__main__":
    price, rate, years, tax_pct = 600000, 6.5, 30, 1.2
    for down in (20, 5):
        loan = price * (1 - down / 100)
        rows = amortize(loan, rate, years * 12)
        pi = rows[0][1] + rows[0][2]
        y1_int = sum(r[1] for r in rows[:12])
        y1_prin = sum(r[2] for r in rows[:12])
        print(f"[계약금 {down}%] 대출 {usd(loan)}, 점보 여부 {loan > CONFORMING_LIMIT}")
        print(f"  월 원리금 {usd(pi)}, 첫해 이자 {usd(y1_int)}, 첫해 원금 {usd(y1_prin)}")
        print(f"  평생 이자 {usd(sum(r[1] for r in rows))},"
              f" 10년 이자 {usd(sum(r[1] for r in rows[:120]))}, 10년 뒤 잔액 {usd(rows[119][3])}")
        if down < 20:
            pmi = loan * 0.5 / 100 / 12
            print(f"  PMI(연 0.5%) 월 {usd(pmi)}, 요청 해지 {pmi_end(rows, price, PMI_REQUEST_LTV)}개월,"
                  f" 자동 해지 {pmi_end(rows, price, PMI_AUTO_LTV)}개월, 상환 기간 중간점 {years * 6}개월")

    print("\n[항목별 공제와 표준공제] 계약금 20%, 재산세 1.2%, 한계세율 22%")
    rows = amortize(480000, rate, 360)
    prop = price * tax_pct / 100
    for label, interest in (("첫해 실제 이자 합", sum(r[1] for r in rows[:12])),
                            ("첫 달 이자 x 12", rows[0][1] * 12)):
        itemized, extra, save = itemize_saving(interest, prop)
        print(f"  {label}: 항목별 {usd(itemized)}, 표준공제 초과 {usd(extra)}, 절세 {usd(save)}")
    for yr in (1, 5, 10):
        it = sum(r[1] for r in rows[12 * (yr - 1):12 * yr])
        print(f"  {yr}년차 이자 {usd(it)} -> 절세 {usd(itemize_saving(it, prop)[2])}")
    y1 = sum(r[1] for r in rows[:12])
    print("  단독 신고(표준공제 $16,100)면:", usd(itemize_saving(y1, prop, filing="single")[2]))
    print("  주 소득세 $15,000을 더하면:", usd(itemize_saving(y1, prop, 15000)[2]),
          "(SALT 상한", usd(SALT_CAP), "적용)")
    for magi in (400000, 560000, 700000):
        print(f"  MAGI {usd(magi)}의 SALT 상한 {usd(salt_cap(magi))}")
