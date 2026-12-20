"""7장: 청약 가점(presaleScore)과 분양 자금 곡선(presaleCashflow)을 파이썬으로 옮겨 돌린다.
규칙표 값은 rules_kr.json(확인일 2026-11-11)에서 상수로 옮겼다. 표준 라이브러리만 쓴다."""

# [x 이상, 점수] 오름차순 표 (주택공급에 관한 규칙 별표1)
HOMELESS = [[0, 2]] + [[y, 2 + 2 * y] for y in range(1, 16)]          # 1년 미만 2점 ... 15년 이상 32점
DEPENDENTS = [[n, 5 + 5 * n] for n in range(0, 7)]                     # 0명 5점 ... 6명 이상 35점
ACCOUNT = [[0, 1], [0.5, 2]] + [[y, y + 2] for y in range(1, 16)]      # 6개월 미만 1점 ... 15년 이상 17점
SPOUSE_MAX = 3


def steps_up(table, x):
    v = table[0][1]
    for lo, val in table:
        if x >= lo:
            v = val
    return v


def presale_score(homeless_years, dependents, account_years, spouse_years=0):
    homeless = 2 if homeless_years < 1 else steps_up(HOMELESS, int(homeless_years // 1))
    dep = steps_up(DEPENDENTS, min(dependents, 6))
    acc = steps_up(ACCOUNT, account_years)
    sp = min(SPOUSE_MAX, steps_up(ACCOUNT, spouse_years) * 0.5) if spouse_years else 0
    account = min(17, acc + sp)
    return homeless, dep, account, homeless + dep + account


def presale_cashflow(price, dep_pct, int_pct, cnt, every, loan_pct, rate, bal_month,
                     bal_loan, savings, monthly, interest_at_end=False):
    dep = price * dep_pct / 100
    interim = price * int_pct / 100
    balance = price - dep - interim
    events = [(0, "deposit1", dep / 2), (1, "deposit2", dep - dep / 2)]
    events += [(4 + k * every, "interim", interim / cnt) for k in range(cnt)]
    events.append((bal_month, "balance", balance))
    cash, loan_bal, curve = savings, 0.0, []
    min_cash, short = cash, None
    for m in range(bal_month + 1):
        out = 0.0
        for em, label, amount in events:
            if em != m:
                continue
            if label == "interim":
                part = amount * loan_pct / 100
                loan_bal += part
                out += amount - part
            elif label == "balance":
                out += amount - min(amount, bal_loan)
            else:
                out += amount
        interest = loan_bal * rate / 1200 if m > 0 else 0.0
        cash += (monthly if m > 0 else 0) - out - (0 if interest_at_end else interest)
        curve.append((m, cash))
        min_cash = min(min_cash, cash)
        if cash < 0 and short is None:
            short = m
    return {"need": max(0.0, -min_cash), "short": short, "loan": loan_bal,
            "split": (dep, interim, balance), "curve": curve,
            "interim_months": [e[0] for e in events if e[1] == "interim"]}


def krw(x):
    """사이트 krw()와 같은 표기: 만원 단위 반올림, 억·만."""
    s, a = ("-" if x < 0 else ""), abs(x)
    if a < 1e4:
        return f"{s}{round(a):,}원"
    man = round(a / 1e4)
    eok, rest = divmod(man, 10000)
    if eok:
        return s + f"{eok:,}억" + (f" {rest:,}만" if rest else "") + "원"
    return s + f"{rest:,}만원"


if __name__ == "__main__":
    M = 10_000  # 1만원
    print("[가점] 화면 기본값 8년·3명·10년:", presale_score(8, 3, 10))
    print("[가점] 예시 가구 7년·2명·9년:", presale_score(7, 2, 9))
    print("[가점] 예시 가구 + 배우자 통장 4년:", presale_score(7, 2, 9, 4))
    print("[가점] 무주택 0.5년·통장 0.4년:", presale_score(0.5, 0, 0.4))

    r = presale_cashflow(90000 * M, 10, 60, 6, 4, 60, 4.88, 30, 30000 * M, 12000 * M, 150 * M)
    print("\n[자금] 화면 기본값(9억, 10/60, 6회·4개월, 대출 60%, 4.88%, 잔금 대출 3억, 1.2억, 월 150만)")
    print("  계약금/중도금/잔금:", " / ".join(krw(v) for v in r["split"]))
    print("  가장 큰 부족액:", krw(r["need"]), "· 처음 부족한 달:", r["short"])
    print("  중도금 납부 달:", r["interim_months"])

    base = dict(price=60000 * M, dep_pct=20, int_pct=60, cnt=6, every=4, loan_pct=100, rate=4.88,
                bal_month=30, savings=20000 * M, monthly=0)
    print("\n[자금] 예시 가구(6억, 20/60, 중도금 6회 전액 대출, 자기자금 2억, 입주 30개월)")
    for label, bl, after in [("잔금 대출 3.6억 · 이자후불", 36000, True),
                             ("잔금 대출 0 · 이자후불", 0, True),
                             ("잔금 대출 0 · 이자 월납", 0, False)]:
        r = presale_cashflow(bal_loan=bl * M, interest_at_end=after, **base)
        print(f"  {label}: 부족 {krw(r['need'])}, 처음 부족한 달 {r['short']}, "
              f"남은 중도금 대출 {krw(r['loan'])}")
