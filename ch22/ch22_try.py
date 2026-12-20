"""22장: 리파이낸스 손익분기와 임대 분석 원장을 engine.js 와 같은 식으로 다시 쓴다.
예시 입력은 가정으로 만든 값이다(리파이낸스는 화면 기본값, 임대는 엔진 시험 사례)."""
import math


def usd(v):
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def payment(L, rate_pct, n):
    i = rate_pct / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)


def balance_after(L, rate_pct, n, k):
    i, M = rate_pct / 1200, payment(L, rate_pct, n)
    return max(L * (1 + i) ** k - M * ((1 + i) ** k - 1) / i, 0)


def refinance(cur, nw):
    m_old = payment(cur["balance"], cur["rate"], cur["remainingMonths"])
    L2 = cur["balance"] + (nw["closing"] if nw["rollClosing"] else 0) + nw.get("cashOut", 0)
    m_new = payment(L2, nw["rate"], nw["termMonths"])
    save = m_old - m_new
    be = math.ceil(nw["closing"] / save) if save > 0 else None
    return {"Mold": m_old, "Mnew": m_new, "save": save, "be": be, "newLoan": L2,
            "intOld": m_old * cur["remainingMonths"] - cur["balance"],
            "intNew": m_new * nw["termMonths"] - L2}


# 범주 → 성격 (engine.js CAT 의 일부)
CAT = {"capital": "capital", "purchase": "transfer", "principal": "transfer", "buy_cost": "cost",
       "rent": "income", "vacancy": "income", "other_income": "income", "tax": "opex",
       "insurance": "opex", "hoa": "opex", "mgmt": "opex", "maint": "opex", "capex": "opex",
       "utilities": "opex", "interest": "debt"}
LIAB = {"loan"}


def rental(x):
    L = x["price"] * (1 - x["downPct"] / 100)
    n, i = x["termYears"] * 12, x["rate"] / 1200
    cash0 = x["price"] * x["downPct"] / 100 + x["closingCost"]
    log = [(0, "capital", [("cash", cash0)]),
           (0, "purchase", [("cash", -(x["price"] - L)), ("prop", x["price"]), ("loan", L)]),
           (0, "buy_cost", [("cash", -x["closingCost"])])]
    gsr_m, bal, M = x["rentMonthly"], L, payment(L, x["rate"], n)
    for m in range(1, 13):
        egi_m = gsr_m * (1 - x["vacancyPct"] / 100)
        for cat, amt in [("rent", gsr_m), ("vacancy", -gsr_m * x["vacancyPct"] / 100),
                         ("tax", -x["taxYr"] / 12), ("insurance", -x["insuranceYr"] / 12),
                         ("mgmt", -egi_m * x["mgmtPct"] / 100),
                         ("maint", -x["price"] * x["maintPct"] / 100 / 12),
                         ("capex", -gsr_m * x["capexPct"] / 100)]:
            log.append((m, cat, [("cash", amt)]))
        it = bal * i; prin = M - it; bal -= prin
        log.append((m, "interest", [("cash", -it)]))
        log.append((m, "principal", [("cash", -prin), ("loan", -prin)]))
    nw = lambda post: sum(-a if acct in LIAB else a for acct, a in post)
    by = {}
    for m, cat, post in log:
        if m >= 1:
            by[cat] = by.get(cat, 0) + nw(post)
    GSR, EGI = by["rent"], by["rent"] + by["vacancy"]
    NOI = sum(v for k, v in by.items() if CAT[k] in ("income", "opex"))
    DS = -(by["interest"] + sum(a for m, c, p in log if m >= 1 and c == "principal" for ac, a in p if ac == "cash"))
    opex = EGI - NOI
    # 불변식: transfer 이벤트의 순자산 효과 0, 범주 합 = 기말 순자산
    bad = [e for e in log if CAT[e[1]] == "transfer" and abs(nw(e[2])) > 1e-6]
    end = {"cash": 0, "prop": 0, "loan": 0}
    for _, _, post in log:
        for acct, a in post:
            end[acct] += a
    ok = abs(sum(nw(p) for _, _, p in log) - (end["cash"] + end["prop"] - end["loan"])) < 1e-6
    return {"GSR": GSR, "EGI": EGI, "opex": opex, "NOI": NOI, "DS": DS, "CFBT": NOI - DS,
            "cap": NOI / x["price"] * 100, "coc": (NOI - DS) / cash0 * 100, "DSCR": NOI / DS,
            "beOcc": (opex + DS) / GSR * 100, "lc": DS / L * 100,
            "spread": NOI / x["price"] * 100 - DS / L * 100, "transferOK": not bad, "reconcileOK": ok,
            "mgmt": -by["mgmt"], "capex": -by["capex"]}


if __name__ == "__main__":
    cur = {"balance": 320000, "rate": 7.75, "remainingMonths": 27 * 12}
    for label, roll, term in [("현금으로 비용", False, 360), ("비용을 대출에", True, 360), ("남은 기간 유지", False, 324)]:
        r = refinance(cur, {"rate": 7.11, "termMonths": term, "closing": 6000, "rollClosing": roll})
        upfront = 0 if roll else 6000
        net5 = r["save"] * 60 - upfront
        gap = balance_after(r["newLoan"], 7.11, term, 60) - balance_after(320000, 7.75, 324, 60)
        print(f"[{label}] 월 ${r['Mold']:,.0f} -> ${r['Mnew']:,.0f}, 절약 ${r['save']:,.2f}/월, "
              f"본전 {r['be']}개월, 신규 대출 ${r['newLoan']:,.0f}")
        print(f"   남은 이자 ${r['intOld']:,.0f} -> ${r['intNew']:,.0f}, 5년 순절약(화면식) ${net5:,.0f}, "
              f"5년 뒤 잔액 차 {usd(gap)}, 잔액 차 반영 {usd(net5 - gap)}")
        life = r["Mnew"] * term + upfront - r["Mold"] * 324  # 끝까지 갚을 때 총지출 차(+면 손해)
        print(f"   끝까지 갚을 때 총지출 차 {usd(life)}")
    x = {"price": 300000, "rentMonthly": 2500, "vacancyPct": 5, "taxYr": 3600, "insuranceYr": 1500,
         "mgmtPct": 8, "maintPct": 1, "capexPct": 5, "downPct": 25, "rate": 7.5, "termYears": 30,
         "closingCost": 9000}
    r = rental(x)
    print(f"\n임대: GSR ${r['GSR']:,.0f}, EGI ${r['EGI']:,.0f}, 운영비 ${r['opex']:,.0f}, NOI ${r['NOI']:,.0f}")
    print(f"  부채 상환 {usd(r['DS'])}, 세전 현금흐름 {usd(r['CFBT'])} (월 {usd(r['CFBT'] / 12)})")
    print(f"  cap {r['cap']:.2f}%, cash-on-cash {r['coc']:.2f}%, DSCR {r['DSCR']:.2f}, "
          f"손익분기 입주율 {r['beOcc']:.1f}%")
    print(f"  대출 상수 {r['lc']:.2f}%, 레버리지 스프레드 {r['spread']:.2f}%p")
    print(f"  관리비 8%(EGI 기준) ${r['mgmt']:,.0f}, capex 5%(GSR 기준) ${r['capex']:,.0f}")
    print(f"  원장 점검 transferOK={r['transferOK']} reconcileOK={r['reconcileOK']}")
