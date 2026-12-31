"""21장 직접 해 볼 것 (1): 압류 경매·세금 유치권·REO, 하우스 해킹, 신축 인센티브.

engine.js 의 foreclosureMaxBid·taxLien·reoCompare·houseHack(+rental)·newBuild 를
표준 라이브러리만으로 다시 썼다. 입력은 2026-12-20 화면 기본값이며 모두 가정이다.
"""
import sys

sys.stdout.reconfigure(encoding="utf-8")
PMI_AUTO_LTV = 0.78       # rules_us.json pmiAutoLTV


def usd(v):
    return ("-" if v < 0 else "") + f"${abs(v):,.0f}"


def payment(L, rate, n):
    i = rate / 1200
    return L / n if i == 0 else L * i / (1 - (1 + i) ** -n)


def foreclosure_max_bid(arv, profit_pct, rehab, hold, cost_pct, liens, back_tax, evict):
    fixed = rehab + hold + arv * cost_pct / 100 + liens + back_tax + evict
    return arv * (1 - profit_pct / 100) - fixed, fixed


def tax_lien(cert, rate, months, penalty, p_redeem, acquire, value):
    redeem = cert * rate / 100 * months / 12 + cert * penalty / 100
    no_redeem = value - cert - acquire
    exp = None if p_redeem is None else p_redeem / 100 * redeem + (1 - p_redeem / 100) * no_redeem
    return redeem, redeem / cert * 12 / months * 100, no_redeem, exp


def house_hack(x):
    L = x["price"] * (1 - x["down"] / 100)
    pi = payment(L, x["rate"], 360)
    pmi = L * x["pmi"] / 100 / 12 if x["down"] < 20 else 0.0
    piti = pi + x["price"] * x["tax"] / 100 / 12 + x["ins"] / 12 + pmi
    other = x["rent"] * (x["units"] - 1) * (1 - x["vac"] / 100)
    net = piti + x["shared"] - other
    gsr = x["rent"] * x["units"] * 12                       # 이사 나가 전부 임대(rental)
    egi = gsr * (1 - x["vac"] / 100)
    opex = (x["price"] * x["tax"] / 100 + x["ins"] + egi * 0.08 + x["price"] * 0.01
            + gsr * 0.05 + x["shared"] * 12)
    noi, ds = egi - opex, 12 * pi
    return dict(piti=piti, pmi=pmi, other=other, net=net, vs=x["comp"] - net,
                noi=noi, cf=(noi - ds) / 12, dscr=noi / ds)


def new_build(x):
    T, i = x["years"] * 12, x["disc"] / 1200
    n = 360

    def run(price, rate, credit=0.0, temp=None):
        L = price * (1 - x["down"] / 100)
        M = payment(L, rate, n)
        other = price * x["tax"] / 100 / 12 + x["ins"] / 12
        cash0 = price * x["down"] / 100 + x["closing"] - credit
        pv, total, sub, bal = cash0, 0.0, 0.0, L
        for m in range(1, T + 1):
            bal -= M - bal * rate / 1200                    # 그달 상환 뒤 잔액  
            pmi = L * x["pmi"] / 100 / 12 if x["down"] < 20 and bal > PMI_AUTO_LTV * price else 0.0
            pi, k = M, (m - 1) // 12
            if temp and k < len(temp) and temp[k] > 0:
                red = payment(L, rate - temp[k], n)
                sub += M - red
                pi = red
            pay = pi + other + pmi
            total += pay
            pv += pay / (1 + i) ** m
        first = payment(L, rate - temp[0], n) if temp else M
        return dict(cash=cash0, first=first, sub=sub, total=cash0 + total + bal,
                    pv=pv + bal / (1 + i) ** T)

    o = {"A permanent buydown": run(x["price"], x["buydown"]),
         "B temporary 2-1": run(x["price"], x["rate"], temp=[2, 1]),
         "C closing-cost help": run(x["price"], x["rate"], credit=min(x["inc"], x["closing"])),
         "D lower price": run(x["price"] - x["inc"], x["rate"])}
    return o, min(o, key=lambda k: o[k]["pv"])


if __name__ == "__main__":
    mb, fx = foreclosure_max_bid(300_000, 20, 40_000, 10_000, 8, 0, 3_000, 2_000)
    print(f"[압류 경매] ARV $300,000, 목표 이익 20% → 고정비 {usd(fx)}, 최대 입찰 {usd(mb)}")
    for b in (150_000,) + tuple(round(mb * (1 + d / 100) / 1000) * 1000 for d in (-20, -10, 0, 10, 20)):
        print(f"  입찰 {usd(b)} → 이익 {usd(300_000 - b - fx)}")
    print(f"  떠안는 선순위 채권 $20,000 이면 최대 입찰 "
          f"{usd(foreclosure_max_bid(300_000, 20, 40_000, 10_000, 8, 20_000, 3_000, 2_000)[0])}")
    for p in (None, 95, 80):
        r, ann, nr, ex = tax_lien(10_000, 12, 18, 0, p, 5_000, 80_000)
        print(f"[유치권] 증서 $10,000, 연 12%, 18개월, 상환확률 {p}: 상환 이익 {usd(r)}(연 {ann:.1f}%),"
              f" 미상환 이익 {usd(nr)}, 기대값 {'—' if ex is None else usd(ex)}")
    g, yrs = 8.11, 2026 - 2020                              # 플로리다 FHFA 10년 연평균(자료값)
    adj = 210_000 * (1 + g / 100) ** yrs
    print(f"[REO] 2020년 $210,000 x (1+{g}%)^{yrs} = {usd(adj)}, 호가 $260,000 은 {usd(260_000 - adj)}"
          f" ({(260_000 / adj - 1) * 100:+.1f}%)")

    hh = house_hack(dict(price=600_000, down=5, rate=7.11, tax=1.49, ins=2_400, pmi=0.5, units=3,
                         rent=1_105, vac=5, shared=150, comp=1_105))
    print(f"[하우스 해킹] PITI {usd(hh['piti'])}(PMI {usd(hh['pmi'])}), 다른 가구 월세 {usd(hh['other'])},"
          f" 순 주거비 {usd(hh['net'])}, 임대와 차이 {usd(hh['vs'])}")
    print(f"  전부 임대: NOI {usd(hh['noi'])}, 월 현금흐름 {usd(hh['cf'])}, DSCR {hh['dscr']:.2f}")

    o, best = new_build(dict(price=450_000, down=10, rate=7.11, buydown=6.11, tax=1.49, ins=1_800,
                             pmi=0.5, closing=12_000, inc=15_000, years=7, disc=4))
    print("[신축 인센티브] $450,000, 인센티브 $15,000, 7년, 할인율 4%")
    for k, v in o.items():
        print(f"  {k:<20} 현금 {usd(v['cash']):>8}  첫해 원리금 {usd(v['first'])}  보조 {usd(v['sub']):>6}"
              f"  7년 총비용 {usd(v['total'])}  현재가치 {usd(v['pv'])}")
    print(f"  현재가치 최저: {best}")
