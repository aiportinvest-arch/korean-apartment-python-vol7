"""Capítulo 20, pruébelo (2): libro mensual de comprar o alquilar y costo de ser propietario (avalúo fiscal).

amortize, buyVsRent y costOfOwnership de engine.js, reescritas con la biblioteca estándar.
Los datos son los valores iniciales al 2026-12-20 (Texas, supuestos). tax_fixed=True es una
rama experimental que no está en el motor: el predial se queda sobre el precio de compra.
"""
PMI_AUTO_LTV = 0.78       # rules_us.json pmiAutoLTV


def amortize(L, rate, n):                         # tabla a tasa fija (interés, capital, saldo)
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
    own_cash = 0.0                                # el pago inicial y el cierre se gastan de una vez
    rent_cash = s["price"] * (s["down"] + s["bc"]) / 100   # el inquilino invierte el mismo dinero
    years, breakeven = [], None
    for m in range(1, s["hz"] * 12 + 1):
        home *= 1 + g_m                           # primero el crecimiento (orden del motor)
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
        B = max(own_cost, rent)                   # los dos gastan el mismo presupuesto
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
    print("[Comprar o alquilar] $350,000, inicial 10%, 7.11%, alquiler $1,403, 15 años")
    yrs, be = buy_vs_rent(s)
    for y, o, r, oc, rt in yrs:
        if y in (1, 5, 10, 15):
            print(f"  año {y:>2} compra ${o:>8,.0f} alq. ${r:>8,.0f} costo dueño ${oc:,.0f} alquiler ${rt:,.0f}")
    print(f"  punto de equilibrio: {be if be else 'ninguno en 15 años'}")
    for pg in (4.1, 6.1, 8.1):
        cells = []
        for rg in (2.0, 3.0, 4.0):
            last = buy_vs_rent({**s, "pg": pg, "rg": rg})[0][-1]
            cells.append(f"{last[1] - last[2]:>+10,.0f}")
        print(f"  precio {pg}%/año: alquiler +2/3/4% →" + "".join(cells))
    last = buy_vs_rent(s, tax_fixed=True)[0][-1]
    print(f"  (experimento) predial sobre la compra: compra-alquiler año 15 {last[1] - last[2]:+,.0f}")

    c = dict(price=400_000, down=20, rate=7.11, cap=2, pg=3, ins=1_800, insg=5, mt=1)
    print("[Costo de ser dueño] $400,000, inicial 20%, 7.11%, precios 3%/año, seguro 5%/año")
    rank = []
    for name, t in (("Texas", 1.491), ("Florida", 0.76), ("Ohio", 1.314), ("California", 0.697)):
        f, _, cum = cost_of_ownership(c, t)
        rank.append((cum, name, t, sum(f)))
    for k, (cum, name, t, mon) in enumerate(sorted(rank), 1):
        print(f"  #{k} {name:<10} tasa {t:.2f}%  año 1 ${mon:,.0f}/mes  total 10 años ${cum:,.0f}")
    pi, tx, ins, mt = cost_of_ownership(c, 1.491)[0]
    print(f"  TX mensual año 1: cap.+int. ${pi:,.0f} + predial ${tx:,.0f} + seguro ${ins:,.0f} + mant. ${mt:,.0f}")
    for a in ("market", "capped", "purchase"):
        _, tax10, cum = cost_of_ownership(c, 1.491, a)
        print(f"  avalúo {a:<8}: predial año 10 ${tax10:,.0f}, total 10 años ${cum:,.0f}")
