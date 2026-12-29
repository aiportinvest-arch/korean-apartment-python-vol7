"""Capítulo 14: el marco común (orden lateral, botones de idioma, división del pie) y el formato de
números, el color de celda y el abanico (remuestreo) del terminal, solo con la biblioteca estándar.
El menú sigue build_site.py y las funciones siguen terminal.js. Los valores del índice son supuestos."""
import math, sys

MENU = [("Mercado", ["map", "board", "region", "seoul", "gyeonggi"]),
        ("Decidir", ["purchase", "mortgage", "jeonse", "tax"]),
        ("Invertir", ["gap", "auction", "pubauction", "presale", "redev"]),
        ("Evidencia", ["data", "method", "limits"])]
KO_ONLY = {"region", "purchase", "jeonse", "tax", "gap", "auction", "pubauction", "presale", "redev", "seoul", "gyeonggi"}
DISC = ("Esta es una calculadora de escenarios que ayuda a decidir. No es asesoría financiera, fiscal, legal "
        "ni inmobiliaria y no pronostica precios, tasas ni rendimientos.")   # texto de la página, en español

def group_of(pid):
    return next((g for g, it in MENU if pid in it), None)

def side_order(pid):                      # side(): grupo actual primero
    cg = group_of(pid)
    return [g for g, _ in MENU if g == cg] + [g for g, _ in MENU if g != cg]

def lang_target(pid, o):                  # si no existe: inicio de ese idioma
    has = o == "ko" or pid not in KO_ONLY
    return f"{pid}@{o}" if has else f"home@{o}"

def split_disc(disc, lang):               # pie: 1.ª frase en negrita
    sep = ". " if lang != "ko" else "\ub2e4. "
    first, _, rest = disc.partition(sep)
    return (first + sep if rest else disc), rest

def sp(x, d=1, suf="%"):                  # sp(): signo, miles, decimales
    if x is None: return "—"
    s = "+" if x > 0 else "−" if x < 0 else ""
    return s + f"{abs(x):,.{d}f}" + suf

def heat_bg(x, cap):                      # heatBg(): mezcla de 4% a 34%
    if x is None: return "var(--card)"
    a = min(1, abs(x) / cap)
    return f"{'up' if x >= 0 else 'down'} {math.floor(4 + a * 30 + 0.5)}%"   # como Math.round

M32 = 0xFFFFFFFF
def i32(v): v &= M32; return v - (1 << 32) if v & 0x80000000 else v
def imul(a, b): return i32((a & M32) * (b & M32))
def rng(seed):                            # rng(): mulberry32
    st = [i32(seed)]
    def nxt():
        s = i32(st[0] + 0x6D2B79F5); st[0] = s
        x = imul(s ^ ((s & M32) >> 15), 1 | s)
        x = i32(i32(x + imul(x ^ ((x & M32) >> 7), 61 | x)) ^ x)
        return ((x ^ ((x & M32) >> 14)) & M32) / 4294967296
    return nxt

def resample_paths(hist, h, n=400, seed=7):
    v = [x for x in hist if x is not None]
    ch = [math.log(v[i] / v[i - 1]) for i in range(1, len(v))]
    r, out = rng(seed), []
    for _ in range(n):
        p = [v[-1]]
        for i in range(h): p.append(p[i] * math.exp(ch[math.floor(r() * len(ch))]))
        out.append(p)
    return out

def quant(arr, p):
    s = sorted(a for a in arr if a is not None)
    i = (len(s) - 1) * p; lo = math.floor(i)
    return s[lo] + (s[math.ceil(i)] - s[lo]) * (i - lo)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for pid in ("home", "purchase", "auction", "seoul", "limits"):
        print(f"{pid}: botón EN → {lang_target(pid, 'en')}\n    lateral {side_order(pid) if group_of(pid) else 'ninguna (ancho completo)'}")
    b, rest = split_disc(DISC, "es")
    print("\nnegrita:", b, "\nnormal:", rest[:34] + "…")
    print("muestra corta:", split_disc("Es una herramienta. No es asesoría.", "es"))
    print("\nsp:", sp(3.774, 2), sp(-0.004, 2), sp(0.0, 2), sp(1234.5, 1, " casos"))
    print("heatBg(cap .6):", [heat_bg(v, .6) for v in (0.82, 0.30, 0.0, -0.29, -0.61)])
    r = rng(5); print("rng(5), primeros tres:", [round(r(), 6) for _ in range(3)])
    idx = [100.0, 99.2, 98.1, 97.6, 97.5, 97.9, 98.3, 98.2, 98.6, 99.1, 99.8, 100.4, 101.2]   # 13 meses supuestos
    paths = resample_paths(idx, 12, 500, 5)
    q = [quant([p[-1] for p in paths], x) for x in (.05, .25, .5, .75, .95)]
    print("valor final a 12 meses, 5·25·50·75·95%:\n ", [round(x, 2) for x in q])
    print(f"banda del 90%: {q[0]:.1f} a {q[4]:.1f} (hoy {idx[-1]})")
