# ch18_try_b.py — 공매(pubauction.html)의 유찰 단계표, 분양(presale.html)의 가점·자금 곡선, 재건축(redev.html)의 기본값을
# kr.js 식 그대로 다시 계산한다. 표준 라이브러리만 쓴다. 규칙표 값(rules_kr.json, 기준일 2026-11-11)은 상수로 옮겨 적었다.
import sys
sys.stdout.reconfigure(encoding="utf-8")
def man(x):
    s = "−" if x < 0 else ""; m = int(abs(x) / 1e4 + 0.5)
    return s + (f"{m // 10000}억 {m % 10000:,}만" if m >= 10000 and m % 10000 else f"{m // 10000}억" if m >= 10000 else f"{m:,}만")

# ---- 공매: onbidDiscountPct = {perRound 10, floorPct 50}, 보증금 10% ----
A = 1e9
print("공매 유찰 단계(minPriceAfter, onbid): " + ", ".join(
    f"{n}회 {man(max(A * (1 - 10 / 100 * n), A * 50 / 100))}" for n in (0, 1, 2, 3, 4, 5, 6, 8)))
# 온비드 통계 2025년 캠코 압류재산 '전체' 행(kr_onbid_stats.json)의 합계와 평균 비교
ap, lo, won = 1790438884914, 614570872000, 675571821005
print(f"  2025 압류재산 전체: 합계 비율 낙찰/감정 {won / ap * 100:.1f}% · 최저/감정 {lo / ap * 100:.1f}% · 낙찰/최저 {won / lo * 100:.1f}%"
      " (화면의 평균 낙찰가율은 57.09%, 최저입찰가 대비 111.23%)")

# ---- 청약 가점: presaleScoreHomeless / Dependents / Account (각 [최소, 점수]) ----
HOMELESS = [(y, 2 + 2 * y) for y in range(16)]                  # 0년 2점 … 15년 32점
DEPEND = [(k, 5 + 5 * k) for k in range(7)]                     # 0명 5점 … 6명 35점
ACCOUNT = [(0, 1), (0.5, 2)] + [(y, 2 + y) for y in range(1, 16)]  # 6개월 2점, 1년 3점 … 15년 17점
def up(tbl, x):                                                 # kr.js stepsUp: 첫 값에서 시작해 x 이상인 마지막 값
    v = tbl[0][1]
    for m, val in tbl:
        if x >= m: v = val
    return v
def score(h, d, a, sp=0):
    hl = 2 if h < 1 else up(HOMELESS, int(h)); dp = up(DEPEND, min(d, 6))
    acc = min(17, up(ACCOUNT, a) + (min(3, up(ACCOUNT, sp) * .5) if sp else 0))
    return hl, dp, acc, hl + dp + acc
print("가점(무주택 8년·부양 3명·통장 10년): 무주택 %d · 부양 %d · 통장 %d · 합계 %d / 84" % score(8, 3, 10))
print("  배우자 통장 4년을 더하면 통장 %d점(최대 17) · 합계 %d" % score(8, 3, 10, 4)[2:])
# 움직이는 화면 reel_b/14_apply_score.html 의 '당첨 가능성' 모형: 신청자 가점 ~ N(38, 15) 가정
import math
def chance(s, rate, mu=38, sd=15):
    if rate <= 1: return 1.0
    above = 1 - 0.5 * (1 + math.erf((s - mu) / sd / math.sqrt(2)))    # 나보다 높은 신청자 비율
    return 1 / (1 + math.exp(math.log(max(1e-9, rate * above)) / .35))
for s in (50, 70):
    print(f"  가점 {s}점의 모형 가능성: " + ", ".join(f"경쟁률 {r}:1 → {chance(s, r) * 100:.1f}%" for r in (2, 5, 46.44)))

# ---- 분양 자금 곡선: 9억, 계약금 10%(2회), 중도금 60%·6회·4개월 간격·대출 60%, 입주 30개월, 잔금 대출 3억 ----
def cashflow(price=9e8, dep=10, itm=60, cnt=6, every=4, iloan=60, rate=4.88, bm=30, bloan=3e8, sv=1.2e8, ms=150e4, after=False):
    d, it = price * dep / 100, price * itm / 100; bal = price - d - it
    ev = [(0, "d", d / 2), (1, "d", d - d / 2)] + [(4 + k * every, "i", it / cnt) for k in range(cnt)] + [(bm, "b", bal)]
    cash, low, first, lb, curve = sv, sv, None, 0.0, []
    for m in range(bm + 1):
        out = 0.0
        for mm, kind, amt in ev:
            if mm != m: continue
            if kind == "i": lb += amt * iloan / 100; out += amt * (1 - iloan / 100)
            elif kind == "b": out += amt - min(amt, bloan)
            else: out += amt
        interest = lb * rate / 1200 if m > 0 else 0
        cash += (ms if m > 0 else 0) - out - (0 if after else interest)
        curve.append(cash); low = min(low, cash)
        if cash < 0 and first is None: first = m
    return d, it, bal, max(0, -low), first, curve, lb
d, it, bal, need, first, curve, lb = cashflow()
print(f"\n분양: 계약금 {man(d)} / 중도금 {man(it)} / 잔금 {man(bal)} · 처음 부족 {first}개월 · 가장 큰 부족액 {man(need)}")
print("  곡선(6개월마다): " + ", ".join(f"{m}개월 {man(curve[m])}" for m in range(0, 31, 6)))
print(f"  입주 때 남은 중도금 대출 {man(lb)} (곡선에는 갚는 돈이 없다)")
print(f"  이자후불을 켜면 가장 큰 부족액 {man(cashflow(after=True)[3])}")

# ---- 재건축: 종전 5억(총 500억), 종후 900억, 사업비 300억, 분양가 8억, 매입 9억, 금융 4%, 8년, 입주 후 18억, 평균 초과이익 1억 ----
LEVY = [(8e7, 0), (1.3e8, 10), (1.8e8, 20), (2.3e8, 30), (2.8e8, 40), (None, 50)]
def levy(g):
    tax, lo = 0.0, 0.0
    for hi, p in LEVY:
        top = float("inf") if hi is None else hi
        if g > lo: tax += (min(g, top) - lo) * p / 100
        if g <= top: break
        lo = top
    return tax
def redev(after=9e10, delay_input=0, prior=5e8, ptot=5e10, cost=3e10, unit=8e8, buy=9e8, fr=4, base=8, mkt=1.8e9, ex=1e8):
    pr = (after - cost) / ptot * 100; rv = prior * pr / 100; ct = unit - rv; lv = levy(ex)
    rows = []
    for dly in (0, 3, 6):
        dly += delay_input * 0                                      # kr.js 264행 그대로: 입력한 지연에 0을 곱한다
        yrs = base + dly; fin = buy * fr / 100 * yrs; inv = buy + max(ct, 0) + fin + lv
        net = mkt + max(-ct, 0) - inv; rows.append((dly, yrs, fin, inv, net, net / inv * 100))
    return pr, rv, ct, lv, rows
pr, rv, ct, lv, rows = redev()
print(f"\n재건축: 비례율 {pr:.1f}% · 권리가액 {man(rv)} · 분담금 {man(ct)} · 환수금 {man(lv)}")
for dly, yrs, fin, inv, net, pct in rows:
    print(f"  +{dly}년 지연: {yrs}년 · 금융 {man(fin)} · 투입 {man(inv)} · 순이익 {man(net)} · {pct:.1f}%")
print("  종후자산 변동: " + ", ".join(f"{x:+d}% 비례율 {redev(9e10 * (1 + x / 100))[0]:.1f}% 분담 {man(redev(9e10 * (1 + x / 100))[2])} 순이익 {man(redev(9e10 * (1 + x / 100))[4][0][4])}" for x in (-20, -10, 0, 10, 20)))
print(f"  delayYears=2 를 넣어도 기준 순이익 {man(redev(delay_input=2)[4][0][4])} (입력 지연이 반영되지 않음)")
