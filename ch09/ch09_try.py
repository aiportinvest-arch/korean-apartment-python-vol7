"""9장: 온비드 압류재산 공매의 유찰 체감(minPriceAfter 의 onbid 갈래)과 보증금·잔금,
법원경매 저감과의 비교. 규칙표 값(rules_kr.json)은 상수로 옮겼다. 표준 라이브러리만 쓴다."""
M = 10_000
ONBID = dict(per_round=10, floor_pct=50)   # onbidDiscountPct (confirmed)
ONBID_DEPOSIT_PCT = 10                     # onbidDepositPct (confirmed)
PAY_DAYS = dict(default=7, extend_max=30)  # onbidPayDays (confirmed, 화면 코드는 읽지 않음)
COURT_DISCOUNT = 20                        # auctionDiscountPct (unknown, 입력 기본값)


def min_price_after(appraisal, rounds, kind):
    if kind == "onbid":
        return max(appraisal * (1 - ONBID["per_round"] / 100 * rounds), appraisal * ONBID["floor_pct"] / 100)
    return appraisal * (1 - COURT_DISCOUNT / 100) ** rounds


def krw(x):
    man = round(x / 1e4)
    eok, rest = divmod(man, 10000)
    return (f"{eok:,}억" + (f" {rest:,}만" if rest else "")) if eok else f"{rest:,}만"


def ladder(a):
    print("| 유찰 | 공매 최저입찰가 | 감정가 대비 | 보증금 | 법원 20% | 법원 30% |")
    print("|---:|---:|---:|---:|---:|---:|")
    for n in (0, 1, 2, 3, 4, 5, 6, 8):
        o = min_price_after(a, n, "onbid")
        c20 = min_price_after(a, n, "court")
        c30 = a * 0.7 ** n
        print(f"| {n}회 | {krw(o)} | {o / a * 100:.0f}% | {krw(o * ONBID_DEPOSIT_PCT / 100)} | {krw(c20)} | {krw(c30)} |")


A = 50000 * M
print("[감정가 5억 압류재산]")
ladder(A)
floor_round = next(n for n in range(20) if min_price_after(A, n, "onbid") <= A * ONBID["floor_pct"] / 100)
print(f"하한(50%)에 처음 닿는 유찰 횟수: {floor_round}회 (주 1회 진행이면 약 {floor_round}주)")

mp = min_price_after(A, 3, "onbid")
bid = 36000 * M
dep = mp * ONBID_DEPOSIT_PCT / 100
print(f"\n3회 유찰 최저입찰가 {krw(mp)}, 보증금 {krw(dep)}")
print(f"3.6억 낙찰 → 잔금 {krw(bid - dep)}, 납부 기한 매각결정일부터 {PAY_DAYS['default']}일(연장 최대 {PAY_DAYS['extend_max']}일)")
for b in (35000, 40000, 45000):
    print(f"  입찰가가 {krw(b * M)}이어도 보증금은 {krw(dep)} (최저입찰가 기준)")

# 감정가와 최초 공매예정가격이 다른 물건: 기준 금액을 무엇으로 넣느냐에 따라 사다리가 달라진다
first = 45000 * M
print(f"\n[기준 금액] 감정가 5억, 최초 공매예정가격 4.5억인 물건의 3회 유찰")
print(f"  감정가 칸에 5억을 넣으면 {krw(min_price_after(A, 3, 'onbid'))}, 4.5억을 넣으면 {krw(min_price_after(first, 3, 'onbid'))}")

print("\n[화면 기본값 감정가 10억]")
ladder(100000 * M)
gap = min_price_after(A, 3, "onbid") - min_price_after(A, 3, "court")
print(f"\n5억·3회 유찰에서 공매와 법원(20% 입력)의 최저가 차이: {krw(gap)}")
