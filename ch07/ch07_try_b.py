"""7장 보충: (1) 이자후불을 고르면 사라지는 이자, (2) 전세가율별 입주 달 부족액,
(3) 자금 곡선 6개월 간격 표. 계산 함수는 같은 폴더의 ch07_try.py 를 쓴다."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch07_try import presale_cashflow, krw  # noqa: E402

M = 10_000
PRICE, RATE = 60000 * M, 4.88
BASE = dict(price=PRICE, dep_pct=20, int_pct=60, cnt=6, every=4, loan_pct=100, rate=RATE,
            bal_month=30, savings=20000 * M, monthly=0)

# (1) 이자후불: 엔진은 월 이자를 빼지 않을 뿐, 입주 달에 모아서 빼지도 않는다.
loan, interest = 0.0, 0.0
for m in range(1, 31):
    if m in (4, 8, 12, 16, 20, 24):
        loan += 6000 * M
    interest += loan * RATE / 1200
paid = presale_cashflow(bal_loan=0, interest_at_end=False, **BASE)
later = presale_cashflow(bal_loan=0, interest_at_end=True, **BASE)
print("[1] 중도금 대출 이자 합계(30개월, 4.88%):", krw(interest))
print("    이자 월납 부족액:", krw(paid["need"]), "/ 이자후불 부족액:", krw(later["need"]))
print(f"    두 부족액의 차이: {krw(paid['need'] - later['need'])}"
      " → 후불을 고르면 이자 합계만큼이 계산에서 빠진다")

# (2) 전세가율별: 전세금으로 중도금 대출(3.6억)을 먼저 갚고 남는 돈만 잔금에 쓴다고 보면
#     잔금 대출 칸 = 전세금 - 중도금 대출. 음수면 모자라는 상환액이 잔금에 더해진다.
print("\n[2] 전세가율별 입주 달 부족액 (이자후불, 시세 = 분양가 6억 가정)")
print("| 전세가율 | 전세금 | 잔금 대출 칸 | 엔진 부족액 | 책의 손계산 |")
print("|---:|---:|---:|---:|---:|")
for ratio in (50, 55, 60, 65, 70, 80):
    jeonse = PRICE * ratio / 100
    bl = jeonse - 36000 * M
    r = presale_cashflow(bal_loan=bl, interest_at_end=True, **BASE)
    hand = max(0.0, 48000 * M - (8000 * M + jeonse))   # 필요 4.8억 - (남은 자기자금 0.8억 + 전세금)
    print(f"| {ratio}% | {krw(jeonse)} | {krw(bl)} | {krw(r['need'])} | {krw(hand)} |")

# (3) 화면 그래프가 그리는 월말 현금(6개월 간격), 잔금 대출 0 · 이자 월납
print("\n[3] 월말 현금 잔액 (잔금 대출 0, 이자 월납)")
for m, cash in paid["curve"]:
    if m % 6 == 0 or m in (1, 4, 29):
        print(f"  {m:>2}개월: {krw(cash)}")
