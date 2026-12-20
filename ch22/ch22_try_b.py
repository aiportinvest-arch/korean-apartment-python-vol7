"""22장: 리츠 대안(reitVsDirect 의 리츠 쪽)과 주 비교 점수(compare 화면의 z 점수 가중합)를 다시 쓴다.
리츠 입력은 화면 기본값과 VNQ 를 고른 값, 주 지표는 2026-12-20 화면에 보인 네 주의 값이다."""


def npv(rate_pct, flows):
    r = rate_pct / 100
    return sum(c / (1 + r) ** t for t, c in enumerate(flows))


def irr(flows):  # engine.js irr(): [-99%, 1000%] 이분법 200회
    lo, hi = -99.0, 1000.0
    flo, fhi = npv(lo, flows), npv(hi, flows)
    if flo * fhi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f = npv(mid, flows)
        if abs(f) < 1e-9:
            return mid
        if f * flo < 0:
            hi, fhi = mid, f
        else:
            lo, flo = mid, f
    return (lo + hi) / 2


def reit(x):
    V = basis = x["equity"]
    flows = [-x["equity"]]
    for _ in range(x["years"]):
        div = V * x["divYieldPct"] / 100
        tax = div * x["divTaxPct"] / 100
        V = V * (1 + (x["growthPct"] - x["feePct"]) / 100) + div - tax
        basis += div - tax
        flows.append(0)
    cgt = max(0, V - basis) * x["capGainTaxPct"] / 100
    flows[-1] = V - cgt
    return {"end": V, "after": V - cgt, "cgt": cgt, "irr": irr(flows),
            "mult": (V - cgt) / x["equity"], "conc": x["equity"] / x["netWorth"] * 100}


# 주 지표: 가격/소득, 실효 재산세율(%), 중위 임대료, 중위 주택가, 10년 연평균 가격 상승(%)
STATES = {"Texas": (3.62, 1.491, 1403, 283800, 6.11), "Florida": (4.81, 0.76, 1669, 359000, 8.11),
          "Ohio": (3.01, 1.314, 1034, 214800, 7.66), "California": (7.41, 0.697, 2036, 734700, 5.79)}


def z(arr, sign):  # 모표준편차(n 으로 나눔), 표준편차 0 이면 1
    mu = sum(arr) / len(arr)
    sd = (sum((a - mu) ** 2 for a in arr) / len(arr)) ** 0.5 or 1
    return [sign * (a - mu) / sd for a in arr]


def scores(W):
    names = list(STATES)
    p2i = [STATES[n][0] for n in names]
    tax = [STATES[n][1] for n in names]
    yld = [STATES[n][2] * 12 / STATES[n][3] * 100 for n in names]
    cagr = [STATES[n][4] for n in names]
    comps = [z(p2i, -1), z(tax, -1), z(yld, 1), z(cagr, 1)]
    s = {n: sum(W[k] * comps[k][i] for k in range(4)) for i, n in enumerate(names)}
    return sorted(s.items(), key=lambda kv: -kv[1]), dict(zip(names, yld))


if __name__ == "__main__":
    base = {"equity": 84000, "years": 10, "divYieldPct": 4, "growthPct": 3, "feePct": 0.12,
            "divTaxPct": 24, "capGainTaxPct": 15, "netWorth": 500000}
    for label, extra in [("기본값", {}), ("VNQ 선택", {"divYieldPct": 3.62, "growthPct": 4.8})]:
        r = reit({**base, **extra})
        print(f"리츠[{label}] 10년 뒤 ${r['end']:,.0f}, 양도세 ${r['cgt']:,.0f}, 세후 ${r['after']:,.0f}, "
              f"IRR {r['irr']:.2f}%, 1달러당 {r['mult']:.2f}, 순자산 대비 {r['conc']:.1f}%")
    print()
    for W in ([3, 2, 2, 1], [0, 0, 5, 0], [0, 0, 0, 5], [5, 0, 0, 0]):
        order, yld = scores(W)
        print("가중치", W, " | ".join(f"{n} {v:.2f}" for n, v in order))
    print("총임대수익률:", ", ".join(f"{n} {v:.2f}%" for n, v in yld.items()))
