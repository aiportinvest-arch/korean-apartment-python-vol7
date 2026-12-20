"""4장 직접 해 볼 것 2: purchaseScenario·breakevenGrowth·손익 분해(1세대 1주택, 가정으로 만든 예시 값).
kr.js·tax_kr.js 의 해당 부분을 옮겼다. 규칙표(rules_kr.json) 값은 상수로 적었다. 표준 라이브러리만 쓴다."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # 같은 폴더의 ch04_try.py 를 쓴다
from ch04_try import amortize_kr, solve  # noqa: E402

BROKER_SALE = [(5e7, .6, 25e4), (2e8, .5, 8e5), (9e8, .4, None), (1.2e9, .5, None), (1.5e9, .6, None), (None, .7, None)]
STAMP = [(1e7, 0), (3e7, 2e4), (5e7, 4e4), (1e8, 7e4), (1e9, 15e4), (None, 35e4)]
PROP_ONE = [(6e7, .05), (1.5e8, .1), (3e8, .2), (None, .35)]      # 1세대1주택 특례세율(공시 9억 이하)
PROP_GEN = [(6e7, .1), (1.5e8, .15), (3e8, .25), (None, .4)]
JONGBU = [(3e8, .5), (6e8, .7), (1.2e9, 1.0), (2.5e9, 1.3), (5e9, 1.5), (9.4e9, 2.0), (None, 2.7)]
CGT = [(1.4e7, 6), (5e7, 15), (8.8e7, 24), (1.5e8, 35), (3e8, 38), (5e8, 40), (1e9, 42), (None, 45)]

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

def lookup(table, x):
    return next(v for hi, v in table if hi is None or x <= hi)

def acq_tax(price):  # 1주택·중과 없음·85㎡ 이하·감면 없음: 취득세 + 지방교육세(세율의 10%)
    rate = 1.0 if price <= 6e8 else 3.0 if price > 9e8 else round((price / 1e8 * 2 / 3 - 3) * 1e4) / 1e4
    return round(price * rate / 100) + round(price * rate * 0.1 / 100)

def broker_sale(amount):  # 중개보수 상한 + 부가세 10% (brokerageFee().total)
    row = next(r for r in BROKER_SALE if r[0] is None or amount < r[0])
    fee = amount * row[1] / 100 if row[2] is None else min(amount * row[1] / 100, row[2])
    return round(fee * 1.1)

def stamp_tax(amount):
    return 0 if amount <= 1e8 else next(t for hi, t in STAMP if hi is None or amount <= hi)

def hold_tax(official):  # 1세대1주택: 재산세(+도시지역분 0.14%, 교육세 20%) + 종부세(공제 12억, 농특세 20%)
    base = official * lookup([(3e8, 43), (6e8, 44), (None, 45)], official) / 100
    pt = bracket(PROP_ONE if official <= 9e8 else PROP_GEN, base)
    jb_base = max(0, official - 1.2e9) * 0.6
    jb = max(0, bracket(JONGBU, jb_base) - pt * max(0, official - 1.2e9) / official)
    return pt + base * 0.0014 + pt * 0.2 + jb * 1.2  # 나이·보유 공제는 0으로 둔다

def cgt_one_home(sale, buy, expenses, hold):  # 1세대1주택 비과세(보유 2년 이상) + 12억 초과분 안분, 보유=거주 가정
    gain = sale - buy - expenses
    if sale <= 1.2e9 or gain <= 0:
        return 0.0
    step = lambda tbl, x: max([v for lo, v in tbl if x >= lo], default=0)  # noqa: E731
    ltd = min(80, step([(k, 4 * k) for k in range(3, 11)], hold) + (step([(k, 4 * k) for k in range(2, 11)], hold) if hold >= 3 else 0))
    base = max(0, gain * (sale - 1.2e9) / sale * (1 - ltd / 100) - 2.5e6)
    return bracket(CGT, base) * 1.1  # 지방소득세 10%

def npv(r_pct, flows):
    return sum(c / (1 + r_pct / 100) ** t for t, c in enumerate(flows))

def irr(flows):  # engine.js irr(): [-99%, 1000%] 이분법, 기간당 %
    lo, hi = -99.0, 1000.0
    flo = npv(lo, flows)
    if flo * npv(hi, flows) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2; f = npv(mid, flows)
        if abs(f) < 1e-9:
            return mid
        if f * flo < 0:
            hi = mid
        else:
            lo, flo = mid, f
    return (lo + hi) / 2

def purchase(price, loan, rate, years, growth, hold, move=0.0, official_ratio=0.7):
    acq, buy_b, stamp = acq_tax(price), broker_sale(price), stamp_tax(price)
    upfront = acq + buy_b + stamp + move
    L = min(loan, price); cash = price - L + upfront; months = hold * 12
    rows = amortize_kr(L, rate, years * 12)
    g_m = (1 + growth / 100) ** (1 / 12)
    flows, value, hold_sum, pay_t, int_t, out_t = [-cash], price, 0.0, 0.0, 0.0, 0.0
    for m in range(1, months + 1):
        value *= g_m
        if (m - 1) % 12 == 0:
            hold_sum = hold_tax(value * official_ratio)
        pay, it = rows[m - 1][0], rows[m - 1][1]
        pay_t += pay; int_t += it; out_t += pay + hold_sum / 12
        flows.append(-(pay + hold_sum / 12))
    bal = rows[months - 1][3]
    sell_b = broker_sale(value)
    cgt = cgt_one_home(value, price, acq + buy_b, hold)  # 이사·수리비(moveCost)는 필요경비에 넣지 않는다
    proceeds = value - sell_b - bal - cgt
    flows[months] += proceeds
    im = irr(flows)
    return dict(upfront=upfront, acq=acq, buy_b=buy_b, stamp=stamp, cash=cash, pay1=rows[0][0], hold1=hold_tax(price * g_m * official_ratio),
                end=value, sell_b=sell_b, bal=bal, cgt=cgt, proceeds=proceeds, out=out_t, pay_t=pay_t, int_t=int_t,
                net=proceeds - cash - out_t, irr=-100 if im is None else ((1 + im / 100) ** 12 - 1) * 100)

def krw(x):
    s, a = ("−" if x < 0 else ""), round(abs(x) / 1e4)
    return s + (f"{a // 10000}억 {a % 10000:,}만" if a >= 10000 else f"{a:,}만") + "원"

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    case = dict(price=6e8, loan=3e8, rate=4.0, years=30, growth=0.0, hold=5, move=3e6)
    r = purchase(**case)
    print("가정: 6억, 대출 3억 4.0% 30년 원리금균등, 5년 보유, 연 가격 변동 0%, 예금 2.5%, 이사·수리 300만")
    print(f"취득 비용 {krw(r['upfront'])} = 취득세·교육세 {krw(r['acq'])} + 중개(부가세 포함) {krw(r['buy_b'])}"
          f" + 인지세 {krw(r['stamp'])} + 이사·수리 300만원")
    print(f"자기자금 {krw(r['cash'])}, 첫 달 상환 {r['pay1']:,.0f}원, 1년차 보유세 {r['hold1']:,.0f}원")
    parts = [("가격 변화", r["end"] - case["price"]), ("취득 비용", -r["upfront"]), ("대출 이자", -r["int_t"]),
             ("보유세", -(r["out"] - r["pay_t"])), ("매도 중개보수", -r["sell_b"]), ("양도세", -r["cgt"])]
    for k, v in parts:
        print(f"  {k:<8} {krw(v)}")
    print(f"  합계 {krw(sum(v for _, v in parts))}, netGain {krw(r['net'])}, 차이 {sum(v for _, v in parts) - r['net']:.6f}원")
    print(f"연환산 수익률 {r['irr']:.2f}%, 예금 대비 {r['irr'] - 2.5:+.2f}%p")
    be = solve(lambda g: purchase(**{**case, "growth": g})["irr"], 2.5, -20, 30, 1e-4)
    print(f"예금 2.5%와 같아지는 연 상승률(breakevenGrowth) {be:.2f}%, 5년 누적 {((1 + be / 100) ** 5 - 1) * 100:.1f}%")
