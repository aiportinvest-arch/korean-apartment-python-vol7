"""Capítulo 22: la alternativa REIT (lado REIT de reitVsDirect) y la puntuación de estados
(suma ponderada de puntuaciones z de la pantalla de comparación).
Las entradas REIT son los valores de pantalla y la opción VNQ; las medidas, los cuatro estados del 2026-12-20."""


def npv(rate_pct, flows):
    r = rate_pct / 100
    return sum(c / (1 + r) ** t for t, c in enumerate(flows))


def irr(flows):  # irr() de engine.js: bisección en [-99%, 1000%], 200 pasos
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


# medidas: precio/ingreso, impuesto predial efectivo (%), alquiler mediano, valor mediano, alza media de precios a 10 años (%)
STATES = {"Texas": (3.62, 1.491, 1403, 283800, 6.11), "Florida": (4.81, 0.76, 1669, 359000, 8.11),
          "Ohio": (3.01, 1.314, 1034, 214800, 7.66), "California": (7.41, 0.697, 2036, 734700, 5.79)}


def z(arr, sign):  # desviación estándar poblacional (entre n); usar 1 si es 0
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
    for label, extra in [("por defecto", {}), ("VNQ elegido", {"divYieldPct": 3.62, "growthPct": 4.8})]:
        r = reit({**base, **extra})
        print(f"REIT[{label}] a los 10 años ${r['end']:,.0f}, impuesto a la ganancia ${r['cgt']:,.0f}, neto ${r['after']:,.0f}, "
              f"TIR {r['irr']:.2f}%, por $1 {r['mult']:.2f}, del patrimonio {r['conc']:.1f}%")
    print()
    for W in ([3, 2, 2, 1], [0, 0, 5, 0], [0, 0, 0, 5], [5, 0, 0, 0]):
        order, yld = scores(W)
        print("ponderaciones", W, " | ".join(f"{n} {v:.2f}" for n, v in order))
    print("rendimiento bruto de alquiler:", ", ".join(f"{n} {v:.2f}%" for n, v in yld.items()))
