"""Capítulo 21, práctica (1): subasta por ejecución, gravamen fiscal, REO, house hack e incentivos de obra nueva.

foreclosureMaxBid, taxLien, reoCompare, houseHack (+rental) y newBuild de engine.js,
reescritas con la biblioteca estándar. Las entradas son los valores de pantalla del 2026-12-20, supuestos.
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
    gsr = x["rent"] * x["units"] * 12                       # mudarse y alquilar todas las unidades (rental)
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
            bal -= M - bal * rate / 1200                    # saldo después del pago del mes  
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

    o = {"A rebaja permanente": run(x["price"], x["buydown"]),
         "B temporal 2-1": run(x["price"], x["rate"], temp=[2, 1]),
         "C ayuda de cierre": run(x["price"], x["rate"], credit=min(x["inc"], x["closing"])),
         "D precio menor": run(x["price"] - x["inc"], x["rate"])}
    return o, min(o, key=lambda k: o[k]["pv"])


if __name__ == "__main__":
    mb, fx = foreclosure_max_bid(300_000, 20, 40_000, 10_000, 8, 0, 3_000, 2_000)
    print(f"[Ejecución] ARV $300,000, ganancia meta 20% → fijos {usd(fx)}, oferta máxima {usd(mb)}")
    for b in (150_000,) + tuple(round(mb * (1 + d / 100) / 1000) * 1000 for d in (-20, -10, 0, 10, 20)):
        print(f"  oferta {usd(b)} → ganancia {usd(300_000 - b - fx)}")
    print(f"  si asume $20,000 de gravámenes preferentes, oferta máxima "
          f"{usd(foreclosure_max_bid(300_000, 20, 40_000, 10_000, 8, 20_000, 3_000, 2_000)[0])}")
    for p in (None, 95, 80):
        r, ann, nr, ex = tax_lien(10_000, 12, 18, 0, p, 5_000, 80_000)
        print(f"[Gravamen] $10,000, 12% anual, 18 meses, prob. de redención {p}: redimido {usd(r)} ({ann:.1f}% anual),\n"
              f"  sin redimir {usd(nr)}, valor esperado {'—' if ex is None else usd(ex)}")
    g, yrs = 8.11, 2026 - 2020                              # promedio de 10 años de la FHFA para Florida (dato)
    adj = 210_000 * (1 + g / 100) ** yrs
    print(f"[REO] 2020: $210,000 x (1+{g}%)^{yrs} = {usd(adj)}, precio pedido $260,000: {usd(260_000 - adj)}"
          f" ({(260_000 / adj - 1) * 100:+.1f}%)")

    hh = house_hack(dict(price=600_000, down=5, rate=7.11, tax=1.49, ins=2_400, pmi=0.5, units=3,
                         rent=1_105, vac=5, shared=150, comp=1_105))
    print(f"[House hack] PITI {usd(hh['piti'])} (PMI {usd(hh['pmi'])}), otras unidades {usd(hh['other'])},\n"
          f"  costo neto de vivienda {usd(hh['net'])}, frente a alquilar {usd(hh['vs'])}")
    print(f"  todo alquilado: NOI {usd(hh['noi'])}, flujo de caja {usd(hh['cf'])}/mes, DSCR {hh['dscr']:.2f}")

    o, best = new_build(dict(price=450_000, down=10, rate=7.11, buydown=6.11, tax=1.49, ins=1_800,
                             pmi=0.5, closing=12_000, inc=15_000, years=7, disc=4))
    print("[Obra nueva] $450,000, incentivo $15,000, 7 años, tasa de descuento 4%")
    for k, v in o.items():
        print(f"  {k:<20} efectivo {usd(v['cash']):>8}  P&I año 1 {usd(v['first'])}  ayuda {usd(v['sub']):>6}\n"
              f"  {'':<20} total 7 años {usd(v['total'])}  valor presente {usd(v['pv'])}")
    print(f"  menor valor presente: {best}")
