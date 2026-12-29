"""Chapter 14: the shared frame (sidebar order, language buttons, footer split) and the market
terminal's number format, cell color and range fan (resampling), with the standard library only.
The menu table follows build_site.py, the functions terminal.js. Index values are assumptions."""
import math, sys

MENU = [("Market", ["map", "board", "region", "seoul", "gyeonggi"]),
        ("Decide", ["purchase", "mortgage", "jeonse", "tax"]),
        ("Invest", ["gap", "auction", "pubauction", "presale", "redev"]),
        ("Evidence", ["data", "method", "limits"])]
KO_ONLY = {"region", "purchase", "jeonse", "tax", "gap", "auction", "pubauction", "presale", "redev", "seoul", "gyeonggi"}
DISC = ("This is a scenario calculator that helps with decisions. It is not financial, tax, legal or "
        "real estate advice and does not forecast prices, rates or returns.")   # translated page text

def group_of(pid):
    return next((g for g, it in MENU if pid in it), None)

def side_order(pid):                      # side(): current group first
    cg = group_of(pid)
    return [g for g, _ in MENU if g == cg] + [g for g, _ in MENU if g != cg]

def lang_target(pid, o):                  # no such page: that language's home
    has = o == "ko" or pid not in KO_ONLY
    return f"{pid}@{o}" if has else f"home@{o}"

def split_disc(disc, lang):               # footer(): bold first sentence
    sep = ". " if lang != "ko" else "\ub2e4. "
    first, _, rest = disc.partition(sep)
    return (first + sep if rest else disc), rest

def sp(x, d=1, suf="%"):                  # sp(): sign, thousands, decimals
    if x is None: return "—"
    s = "+" if x > 0 else "−" if x < 0 else ""
    return s + f"{abs(x):,.{d}f}" + suf

def heat_bg(x, cap):                      # heatBg(): mix 4% to 34%
    if x is None: return "var(--card)"
    a = min(1, abs(x) / cap)
    return f"{'up' if x >= 0 else 'down'} {math.floor(4 + a * 30 + 0.5)}%"   # like Math.round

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
        print(f"{pid}: EN button → {lang_target(pid, 'en')}\n    sidebar {side_order(pid) if group_of(pid) else 'none (full width)'}")
    b, rest = split_disc(DISC, "en")
    print("\nbold:", b, "\nplain:", rest[:34] + "…")
    print("short sample:", split_disc("This is a scenario tool. It is not advice.", "en"))
    print("\nsp:", sp(3.774, 2), sp(-0.004, 2), sp(0.0, 2), sp(1234.5, 1, " cases"))
    print("heatBg(cap .6):", [heat_bg(v, .6) for v in (0.82, 0.30, 0.0, -0.29, -0.61)])
    r = rng(5); print("rng(5), first three:", [round(r(), 6) for _ in range(3)])
    idx = [100.0, 99.2, 98.1, 97.6, 97.5, 97.9, 98.3, 98.2, 98.6, 99.1, 99.8, 100.4, 101.2]   # 13 assumed months
    paths = resample_paths(idx, 12, 500, 5)
    q = [quant([p[-1] for p in paths], x) for x in (.05, .25, .5, .75, .95)]
    print("end value after 12 months, 5·25·50·75·95%:\n ", [round(x, 2) for x in q])
    print(f"90% band {q[0]:.1f} to {q[4]:.1f} (now {idx[-1]})")
