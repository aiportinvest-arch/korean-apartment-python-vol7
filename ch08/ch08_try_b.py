"""8장: 엔진 auctionBid·auctionMaxBid 를 세금(취득세·양도세)까지 옮긴 파이썬판.
규칙표 값(rules_kr.json, 확인일 2026-11-11)은 상수로 적었다. 표준 라이브러리만 쓴다."""
ACQ = dict(low_max=6e8, high_min=9e8, low=1.0, high=3.0, edu_ratio=0.1, nong=0.2)
SUR = dict(base=4.0, adj2=8.0, non3=8.0, adj3=12.0, non4=12.0)
CGT = [(14e6, 6), (50e6, 15), (88e6, 24), (150e6, 35), (300e6, 38), (500e6, 40), (1e9, 42), (None, 45)]
SHORT = dict(lt1y=70, lt2y=60)
CGT_SUR = dict(h2=20, h3=30)
LTD = [(y, 2 * y) for y in range(3, 16)]      # 일반 장기보유특별공제: 3년 6% ... 15년 30%
BASIC, LOCAL_PCT = 2_500_000, 10
DEPOSIT = dict(court=10, onbid=10)
COURT_DISCOUNT = 20


def acq_rate(p):
    if p <= ACQ["low_max"]:
        return ACQ["low"]
    if p > ACQ["high_min"]:
        return ACQ["high"]
    return round((p / 1e8 * 2 / 3 - 3) * 1e4) / 1e4


def acquisition_tax(p, area=84, houses=2, adjusted=False):
    sur = None
    if houses == 2 and adjusted:
        sur = SUR["adj2"]
    elif houses >= 3 and adjusted:
        sur = SUR["adj3"]
    elif houses == 3:
        sur = SUR["non3"]
    elif houses >= 4:
        sur = SUR["non4"]
    rate = sur if sur is not None else acq_rate(p)
    edu_pct = (SUR["base"] - 2) * 0.2 if sur is not None else rate * ACQ["edu_ratio"]
    nong_pct = ((rate - 2) * 0.1 if sur is not None else ACQ["nong"]) if area > 85 else 0
    return round(p * rate / 100) + round(p * edu_pct / 100) + round(p * nong_pct / 100)


def bracket(x):
    tax, lo = 0.0, 0.0
    for hi, r in CGT:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * r / 100
        if x <= top:
            break
        lo = top
    return tax


def cgt(sale, buy, exp, hold_y, houses=2, adjusted=False):
    gain = sale - buy - exp
    if gain <= 0:
        return 0.0, "none"
    sur = (CGT_SUR["h3"] if houses >= 3 else CGT_SUR["h2"] if houses == 2 else 0) if adjusted else 0
    ltd = 0 if sur else max([v for y, v in LTD if hold_y >= y], default=0)
    base = max(0.0, gain * (1 - ltd / 100) - BASIC)
    tax, kind = bracket(base) + base * sur / 100, "progressive"
    short = SHORT["lt1y"] if hold_y < 1 else SHORT["lt2y"] if hold_y < 2 else None
    if short and base * short / 100 > tax:
        tax, kind = base * short / 100, f"short{1 if hold_y < 1 else 2}y"
    return tax * (1 + LOCAL_PCT / 100), kind


def auction_bid(s, bid):
    kind = s.get("kind", "court")
    if kind == "onbid":
        mp = max(s["appraisal"] * (1 - 10 / 100 * s["rounds"]), s["appraisal"] * 50 / 100)
    else:
        mp = s["appraisal"] * (1 - s.get("discount", COURT_DISCOUNT) / 100) ** s["rounds"]
    acq = acquisition_tax(bid, s.get("area", 84), s.get("houses", 2), s.get("adjusted", False))
    loan = bid * s.get("ltv", 0) / 100
    interest = loan * s.get("rate", 0) / 100 * s["hold_m"] / 12
    fixed = s.get("evict", 0) + s.get("repair", 0) + s.get("arrears", 0) + s.get("assumed", 0)
    sell = s["market"] * s.get("sell_pct", 0.5) / 100
    cost = bid + acq + fixed + interest
    tax, kind_t = cgt(s["market"], bid, acq + fixed + sell, s["hold_m"] / 12, s.get("houses", 2), s.get("adjusted", False))
    before = s["market"] - sell - cost
    equity = cost - loan
    return dict(min=mp, deposit=mp * DEPOSIT[kind] / 100, acq=acq, before=before, tax=tax, kind=kind_t,
                profit=before - tax, equity=equity, roe=(before - tax) / equity * 100 if equity > 0 else None)


def solve(fn, target, lo, hi, tol):
    flo = fn(lo) - target
    if flo * (fn(hi) - target) > 0:
        return None
    for _ in range(200):
        if hi - lo <= tol:
            break
        mid = (lo + hi) / 2
        f = fn(mid) - target
        if f * flo <= 0:
            hi = mid
        else:
            lo, flo = mid, f
    return (lo + hi) / 2


def auction_max_bid(s, target=0.0):
    f = lambda b: auction_bid(s, b)["roe"] if auction_bid(s, b)["roe"] is not None else -1e9
    lo = max(1, s["appraisal"] * 0.3 * 0.5)
    hi = max(lo + 1, (s["market"] or s["appraisal"]) * 1.2)
    if f(hi) >= target:
        return hi
    if f(lo) < target:
        return None
    return solve(lambda b: -f(b), -target, lo, hi, 1000)


if __name__ == "__main__":
    M = 10_000
    screen = dict(appraisal=1e9, market=1e9, rounds=2, evict=500 * M, repair=2000 * M, hold_m=6, rate=5.0)
    r = auction_bid(screen, 68000 * M)
    print("[화면 기본값] 10억·유찰 2회·입찰 6.8억·명도 500만·수리 2,000만·6개월·2주택")
    print(f"  최저가 {r['min']:,.0f} 보증금 {r['deposit']:,.0f} 취득세 등 {r['acq']:,}")
    print(f"  세전 {r['before']:,.0f} 양도세 {r['tax']:,.0f}({r['kind']}) 세후 {r['profit']:,.0f} ROE {r['roe']:.1f}%")
    print(f"  목표 10% 최대 입찰가 {auction_max_bid(screen, 10):,.0f}")
    for f in (0.6, 0.7, 0.8, 0.9, 1.0):
        x = auction_bid(screen, round(1e9 * f / 1e6) * 1e6)
        print(f"  입찰 {f:.0%}: 세후 {x['profit'] / 1e4:,.0f}만 ROE {x['roe']:.1f}%")

    book = dict(appraisal=5e8, market=5e8, rounds=2, evict=1500 * M, arrears=300 * M, hold_m=6, houses=1, sell_pct=0.4)
    print("\n[책의 예시를 엔진으로] 5억·유찰 2회·명도+수리 1,500만·체납 300만·6개월·1주택·매도 0.4%")
    for bid in (32000, 36000, 40000, 44000):
        x = auction_bid(book, bid * M)
        print(f"  {bid / 1e4:g}억: 취득세 등 {x['acq'] / 1e4:,.0f}만 세전 {x['before'] / 1e4:,.0f}만 "
              f"양도세 {x['tax'] / 1e4:,.0f}만({x['kind']}) 세후 {x['profit'] / 1e4:,.0f}만 ROE {x['roe']:.1f}%")
    print(f"  세후 이익 0 최대 입찰가 {auction_max_bid(book, 0) / 1e4:,.0f}만, "
          f"목표 10% 최대 입찰가 {auction_max_bid(book, 10) / 1e4:,.0f}만")
    long = dict(book, hold_m=24)
    x = auction_bid(long, 36000 * M)
    print(f"  같은 3.6억을 24개월 보유: 양도세 {x['tax'] / 1e4:,.0f}만({x['kind']}) 세후 {x['profit'] / 1e4:,.0f}만 ROE {x['roe']:.1f}%")
