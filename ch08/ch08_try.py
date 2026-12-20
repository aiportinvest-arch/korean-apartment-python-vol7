"""8장: 원래 책 8.1절의 경매 손계산(세전)을 그대로 따라 한다.
가정: 감정가 = 시세 5억, 저감률 20%(입력값), 취득세 본세 1%만, 명도·수리 1,500만,
체납관리비 300만, 대출 없음, 매도 중개보수 0.4%, 양도세 제외. 표준 라이브러리만 쓴다."""

M = 10_000
APPRAISAL = MARKET = 50000 * M
DISCOUNT = 20          # 법원 저감률(규칙표 상태 unknown, 입력 기본값)
DEPOSIT_PCT = 10       # 민사집행규칙 §63: 최저매각가격의 10%
ACQ_PCT, SELL_PCT = 1.0, 0.4
FIXED = (1500 + 300) * M


def krw(x):
    s, a = ("-" if x < 0 else ""), abs(x)
    man = round(a / 1e4)
    eok, rest = divmod(man, 10000)
    if eok:
        return s + f"{eok:,}억" + (f" {rest:,}만" if rest else "")
    return s + f"{rest:,}만"


def min_price(rounds, discount=DISCOUNT):
    return APPRAISAL * (1 - discount / 100) ** rounds


def hand(bid, market=MARKET, extra=0):
    cost = bid * (1 + ACQ_PCT / 100) + FIXED + extra      # 총 투입
    net = market * (1 - SELL_PCT / 100) - cost           # 세전 순수익
    return cost, net, net / cost * 100


for r in range(3):
    print(f"유찰 {r}회 최저가 {krw(min_price(r))}")
print(f"입찰 보증금(2회 유찰 최저가의 {DEPOSIT_PCT}%) {krw(min_price(2) * DEPOSIT_PCT / 100)}")

print("\n| 입찰가 | 낙찰가율 | 총 투입 | 세전 순수익 | 수익률 |")
print("|---:|---:|---:|---:|---:|")
for bid in (32000, 36000, 40000, 44000):
    cost, net, roi = hand(bid * M)
    print(f"| {krw(bid * M)} | {bid * M / APPRAISAL * 100:.0f}% | {krw(cost)} | {krw(net)} | {roi:.1f}% |")

# 손익분기: 1.01 B + 1,800만 = 5억 × 0.996
be = (MARKET * (1 - SELL_PCT / 100) - FIXED) / (1 + ACQ_PCT / 100)
print(f"\n손익분기 입찰가 {krw(be)} (낙찰가율 {be / APPRAISAL * 100:.1f}%)")

c, n, roi = hand(36000 * M, market=45000 * M)
print(f"3.6억 입찰, 시세 4.5억이면: 순수익 {krw(n)} ({roi:.1f}%)")
c, n, roi = hand(36000 * M, extra=8000 * M)
print(f"3.6억 입찰 + 인수 보증금 8,000만: 총 투입 {krw(c)}, 순수익 {krw(n)} ({roi:.1f}%)")
cost = 36000 * M * 1.01
n = MARKET * 0.996 - cost
print(f"3.6억 입찰, 명도·수리·체납 칸을 0으로 두면: 순수익 {krw(n)} ({n / cost * 100:.1f}%)")

print("\n저감률 30%를 넣으면:", ", ".join(f"{r}회 {krw(min_price(r, 30))}" for r in range(4)))
