"""20장 직접 해 볼 것 (2): 매수 vs 임대 월별 원장과 보유 비용(재산세 평가 방식).

engine.js 의 amortize·buyVsRent·costOfOwnership 을 표준 라이브러리만으로 다시 썼다.
입력은 2026-12-20 화면 기본값(텍사스, 가정). tax_fixed=True 는 엔진에 없는
실험용 갈래로, 재산세를 산 값에 묶었을 때 결과가 얼마나 달라지는지 본다.
"""
PMI_AUTO_LTV = 0.78       # rules_us.json pmiAutoLTV


def amortize(L, rate, n):                         # 고정 금리 상환표(월 이자, 원금, 잔액)
    i = rate / 1200
    M = L * i / (1 - (1 + i) ** -n)
    rows, bal = [], L
    for _ in range(n):
        it = bal * i
        pr = min(M - it, bal)
        bal -= pr
        rows.append((it, pr, max(bal, 0.0)))
    return rows


def buy_vs_rent(s, tax_fixed=False):
    L = s["price"] * (1 - s["down"] / 100)
    rows = amortize(L, s["rate"], 360)
    i_inv = (1 + s["inv"] / 100) ** (1 / 12) - 1
    g_m = (1 + s["pg"] / 100) ** (1 / 12) - 1
    home, loan = s["price"], L
    own_cash = 0.0                                # 계약금+매수비용을 넣고 바로 쓴다
    rent_cash = s["price"] * (s["down"] + s["bc"]) / 100   # 임차인은 같은 돈을 투자
    years, breakeven = [], None
    for m in range(1, s["hz"] * 12 + 1):
        home *= 1 + g_m                           # 성장 먼저(엔진 원장 순서)
        own_cash *= 1 + i_inv
        rent_cash *= 1 + i_inv
        y = (m - 1) // 12
        it, pr, bal = rows[m - 1]
        tax = (s["price"] if tax_fixed else home) * s["tax"] / 100 / 12
        ins = s["ins"] / 12 * 1.03 ** y
        maint = home * s["mt"] / 100 / 12
        pmi = L * 0.5 / 100 / 12 if s["down"] < 20 and bal > PMI_AUTO_LTV * s["price"] else 0.0
        own_cost = it + pr + tax + ins + maint + pmi
        rent = s["rent"] * (1 + s["rg"] / 100) ** y
        B = max(own_cost, rent)                   # 두 사람이 같은 예산을 쓴다
        own_cash += B - own_cost
        loan -= pr
        rent_cash += B - rent
        if m % 12 == 0:
            owner = home + own_cash - loan - home * s["sc"] / 100
            years.append((m // 12, owner, rent_cash, own_cost, rent))
            if breakeven is None and owner >= rent_cash:
                breakeven = m // 12
    return years, breakeven


def cost_of_ownership(c, tax_pct, assess="market"):
    L = c["price"] * (1 - c["down"] / 100)
    rows = amortize(L, c["rate"], 360)
    M12 = 12 * L * (c["rate"] / 1200) / (1 - (1 + c["rate"] / 1200) ** -360)
    assessed, cum, first = c["price"], 0.0, None
    for y in range(1, 11):
        value = c["price"] * (1 + c["pg"] / 100) ** (y - 1)
        if y > 1:
            assessed = {"market": value, "capped": min(value, assessed * (1 + c["cap"] / 100)),
                        "purchase": c["price"]}[assess]
        tax = assessed * tax_pct / 100
        ins = c["ins"] * (1 + c["insg"] / 100) ** (y - 1)
        maint = value * c["mt"] / 100
        bal0 = L if y == 1 else rows[12 * (y - 1) - 1][2]
        pmi = L * 0.5 / 100 if c["down"] < 20 and bal0 > PMI_AUTO_LTV * c["price"] else 0.0
        cum += tax + ins + maint + pmi + M12
        if y == 1:
            first = (M12 / 12, tax / 12, ins / 12, maint / 12)
    return first, tax, cum


if __name__ == "__main__":
    s = dict(price=350_000, down=10, rate=7.11, inv=5, pg=6.1, rg=3.0, bc=3, sc=6,
             tax=1.49, ins=1_800, mt=1, rent=1_403, hz=15)
    print("[매수 vs 임대] $350,000, 계약금 10%, 7.11%, 월세 $1,403, 15년")
    yrs, be = buy_vs_rent(s)
    for y, o, r, oc, rt in yrs:
        if y in (1, 5, 10, 15):
            print(f"  {y:>2}년  매수 ${o:>9,.0f}  임대 ${r:>9,.0f}  매수 월비용 ${oc:,.0f}  월세 ${rt:,.0f}")
    print(f"  손익분기: {be if be else '15년 안에 없음'}")
    for pg in (4.1, 6.1, 8.1):
        cells = []
        for rg in (2.0, 3.0, 4.0):
            last = buy_vs_rent({**s, "pg": pg, "rg": rg})[0][-1]
            cells.append(f"{last[1] - last[2]:>+10,.0f}")
        print(f"  집값 {pg}%/년: 월세 상승 2·3·4% →" + "".join(cells))
    last = buy_vs_rent(s, tax_fixed=True)[0][-1]
    print(f"  (실험) 재산세를 산 값에 묶으면 15년차 매수-임대 {last[1] - last[2]:+,.0f}")

    c = dict(price=400_000, down=20, rate=7.11, cap=2, pg=3, ins=1_800, insg=5, mt=1)
    print("[보유 비용] $400,000, 계약금 20%, 7.11%, 집값 3%/년, 보험 5%/년")
    rank = []
    for name, t in (("Texas", 1.491), ("Florida", 0.76), ("Ohio", 1.314), ("California", 0.697)):
        f, _, cum = cost_of_ownership(c, t)
        rank.append((cum, name, t, sum(f)))
    for k, (cum, name, t, mon) in enumerate(sorted(rank), 1):
        print(f"  {k}위 {name:<10} 세율 {t:.2f}%  1년차 월 ${mon:,.0f}  10년 합계 ${cum:,.0f}")
    pi, tx, ins, mt = cost_of_ownership(c, 1.491)[0]
    print(f"  텍사스 1년차 월: 원리금 ${pi:,.0f} + 재산세 ${tx:,.0f} + 보험 ${ins:,.0f} + 유지비 ${mt:,.0f}")
    for a in ("market", "capped", "purchase"):
        _, tax10, cum = cost_of_ownership(c, 1.491, a)
        print(f"  평가 방식 {a:<8}: 10년차 재산세 ${tax10:,.0f}, 10년 합계 ${cum:,.0f}")
