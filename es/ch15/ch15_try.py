"""Capítulo 15, "Cosas para probar": reescribe con la biblioteca estándar las reglas pequeñas de las pantallas de
mapa, tablero y región: sidoOf() de region.html, la clave de viviendas sin vender de kr_maps.js, las escalas de
color, el color de etiqueta y la cuadrícula por latitud/longitud de map.js, corr() de terminal.js y el panel
"precio pagado x variación del índice" de board.html. Valores regionales e índices: supuestos."""
import math, sys

JNGJ = "\uc804\ub0a8\uad11\uc8fc"                  # clave de datos: región Jeonnam-Gwangju
GJ, JN, TOTAL = "\uad11\uc8fc", "\uc804\ub0a8", "\uacc4"   # Gwangju, Jeonnam, total
SEOUL, GG = "\uc11c\uc6b8", "\uacbd\uae30"
EN = {JNGJ: "JeonnamGwangju", GJ: "Gwangju", JN: "Jeonnam", TOTAL: "total", SEOUL: "Seúl", GG: "Gyeonggi",
      "\uac15\ub0a8\uad6c": "Gangnam-gu", "\ubd81\uad6c": "Buk-gu", "\uc21c\ucc9c\uc2dc": "Suncheon-si",
      "\uc218\uc6d0\uc2dc": "Suwon-si", "\uc601\ud1b5\uad6c": "Yeongtong-gu"}
def en(path): return ">".join(EN[t] for t in path.split(">"))

def sido_of(full):                         # region.html: 1.ª parte; solo se divide JeonnamGwangju
    f = full.split(">")
    return (GJ if f[1] == GJ else JN) if f[0] == JNGJ else f[0]

def unsold_key(label):                     # unsoldOf() de common_kr.js / unsoldKey de kr_maps.js
    return JNGJ + ">" + TOTAL if label in (GJ, JN) else label + ">" + TOTAL

SEQ = ["#f3e6d8", "#e6c3a2", "#d39a72", "#a2583a", "#7e3f24"]
NEG, POS = ["#dbe6f3", "#9cbbe0", "#3f6fae"], ["#f6dcc4", "#eba56c", "#b3510f"]

def quant(a, p):
    s = sorted(x for x in a if x is not None); i = (len(s) - 1) * p; lo = math.floor(i)
    return s[lo] + (s[math.ceil(i)] - s[lo]) * (i - lo)

def scale(vals, diverging):                # scale() de map.js
    arr = [v for v in vals.values() if v is not None]
    if diverging:
        mx = max(max(abs(v) for v in arr), 1e-9)
        def f(v):
            a = abs(v) / mx; k = 2 if a > .66 else 1 if a > .33 else 0
            return NEG[k] if v < 0 else POS[k]
        return f
    qs = [quant(arr, p) for p in (.2, .4, .6, .8)]
    return lambda v: SEQ[sum(v > q for q in qs)]

def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]

def ink_on(h):                             # negro o blanco, el que contraste más
    L = lum(h)
    return "#1b120c" if (L + .05) / (lum("#1b120c") + .05) >= 1.05 / (L + .05) else "#ffffff"

def grid_from_coords(items, lon0, lat0, dx, dy):   # gridFromCoords() de map.js
    used, out = set(), []
    for name, lon, lat in items:
        c, r = round((lon - lon0) / dx), round((lat0 - lat) / dy)
        if (c, r) in used:
            best = None
            for d in range(1, 6):
                for i in range(-d, d + 1):
                    for j in range(-d, d + 1):
                        if (c + i, r + j) not in used and best is None: best = (c + i, r + j)
                if best: break
            c, r = best
        used.add((c, r)); out.append([name, c, r])
    mc, mr = min(o[1] for o in out), min(o[2] for o in out)
    return [(n, c - mc, r - mr) for n, c, r in out]

def corr(a, b):                            # corr() de terminal.js: None con menos de 6 pares
    p = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(p) < 6: return None
    ma, mb = sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p)
    sab = sum((x - ma) * (y - mb) for x, y in p); saa = sum((x - ma) ** 2 for x, _ in p); sbb = sum((y - mb) ** 2 for _, y in p)
    return sab / math.sqrt(saa * sbb) if saa and sbb else None

def mom(v): return [None if i == 0 or x is None or v[i - 1] is None else (x / v[i - 1] - 1) * 100 for i, x in enumerate(v)]

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for full in (f"{SEOUL}>\uac15\ub0a8\uad6c", f"{JNGJ}>{GJ}>\ubd81\uad6c", f"{JNGJ}>\uc21c\ucc9c\uc2dc",
                 f"{GG}>\uc218\uc6d0\uc2dc>\uc601\ud1b5\uad6c"):
        s = sido_of(full); print(f"{en(full):29s} -> provincia {EN[s]}, clave {en(unsold_key(s))}")
    yoy = {"Seúl": 11.72, "Gyeonggi": 6.66, "Sejong": -0.59, "Jeju": -2.38, "Gwangju": -1.08}
    f = scale(yoy, True)
    print("\nEscala de alza/baja (mayor valor absoluto 11.72):", {k: f(v) for k, v in yoy.items()})
    ppp = {"Gangnam": 12585, "Seocho": 8556, "Mapo": 6226, "Gangseo": 4633, "Nowon": 3649, "Dobong": 2531}
    g = scale(ppp, False)
    print("Escala secuencial (quintiles):", {k: g(v) for k, v in ppp.items()})
    print("Color de etiqueta:", {c: ink_on(c) for c in ("#f3e6d8", "#a2583a", "#7e3f24", "#3f6fae")})
    items = [("Seúl", 126.99, 37.56), ("Gwacheon", 126.99, 37.44), ("Hanam", 127.21, 37.54), ("Guri", 127.14, 37.60), ("Gwangmyeong", 126.87, 37.47), ("Sujeong", 127.14, 37.46)]
    print("Cuadrícula:", grid_from_coords(items, 126.6, 38.12, .1, .085))
    a = [100, 100.4, 100.9, 101.1, 101.0, 101.6, 102.2, 102.5]; b = [90, 90.2, 90.7, 90.8, 90.8, 91.3, 91.8, 92.0]
    print("Correlación de cambios mensuales:", round(corr(mom(a), mom(b)), 3), "| de niveles del índice:", round(corr(a, b), 3))
    idx = [104.0, 100.1, 97.0, 96.5, 97.8, 98.9]; buy = 50000 * 1e4
    now = buy * idx[-1] / idx[0]
    print(f"Pagado KRW 500M, índice {idx[0]} al comprar -> {idx[-1]} hoy:\n  cerca de KRW {now / 1e6:,.2f}M ({(now / buy - 1) * 100:+.1f}%)")
