"""Chapter 16 "Try it yourself": rewrite the money format, calculator links, link receiver, regulated-area test
and monthly-deal cell color of the Seoul and Gyeonggi screens with the standard library only. Ported from
build_seoul.py, seoul_prefill.js, kr.js and ext_kr_regions.py; the area list is regulatedRegionNames of
rules_kr.json. Link prices and areas are assumed; monthly deals are the Nowon-gu row of Seoul hub panel 2."""
import math, re, sys

def eok(m):                                         # build_seoul.py eok(); eok = KRW 100M, man = KRW 10,000
    if m is None: return "–"
    m = int(round(m))
    if m < 0: return "-" + eok(-m)
    e, r = divmod(m, 10000)
    return ((f"{e} eok " if e else "") + (f"{r:,} man" if r or not e else "")).strip() if (e or r) else "0"

def calc_links(price, jeonse, area):                # no jeonse -> no gap link
    q = f"price={int(price)}" if price else ""
    if jeonse: q += f"&jeonse={int(jeonse)}"
    if area: q += f"&area={area:g}"
    base = {"purchase": "purchase", "gap": "gap-investment", "jeonse-wolse": "jeonse-wolse", "mortgage": "mortgage", "tax-cost": "tax-cost"}
    return [f"/ko/tools/{base[k]}/?{q}" for k in base if not (k == "gap" and not jeonse)]

PREFILL = {"/ko/tools/purchase/": {"price": "P", "area": "area"}, "/ko/tools/gap-investment/": {"price": "P", "jeonse": "J", "area": "area"},
           "/ko/tools/jeonse-wolse/": {"price": "P", "jeonse": "j"}, "/ko/tools/mortgage/": {"price": "P"},
           "/ko/tools/tax-cost/": {"price": "a_price", "area": "a_area"}}

def prefill(url):                                   # seoul_prefill.js: fields per screen, digits and dots only
    path, _, qs = url.partition("?")
    q = dict(p.split("=", 1) for p in qs.split("&") if "=" in p)
    m = PREFILL.get(path, {})
    return {m[k]: v for k, v in q.items() if k in m and re.fullmatch(r"[0-9.]+", v)}

# Area names are engine data, so they stay in Korean (escaped). EN gives the reading of each word.
EN = {"\uc11c\uc6b8": "Seoul", "\uacfc\ucc9c\uc2dc": "Gwacheon-si", "\uad11\uba85\uc2dc": "Gwangmyeong-si",
      "\uc131\ub0a8\uc2dc": "Seongnam-si", "\ubd84\ub2f9\uad6c": "Bundang-gu", "\uc218\uc815\uad6c": "Sujeong-gu",
      "\uc911\uc6d0\uad6c": "Jungwon-gu", "\uc218\uc6d0\uc2dc": "Suwon-si", "\uc601\ud1b5\uad6c": "Yeongtong-gu",
      "\uc7a5\uc548\uad6c": "Jangan-gu", "\ud314\ub2ec\uad6c": "Paldal-gu", "\uc548\uc591\uc2dc": "Anyang-si",
      "\ub3d9\uc548\uad6c": "Dongan-gu", "\uc6a9\uc778\uc2dc": "Yongin-si", "\uc218\uc9c0\uad6c": "Suji-gu",
      "\uae30\ud765\uad6c": "Giheung-gu", "\uc758\uc655\uc2dc": "Uiwang-si", "\ud558\ub0a8\uc2dc": "Hanam-si",
      "\ud654\uc131\uc2dc": "Hwaseong-si", "\ub3d9\ud0c4\uad6c": "Dongtan-gu", "\uad6c\ub9ac\uc2dc": "Guri-si",
      "\uacbd\uae30": "Gyeonggi", "\uac15\ub0a8\uad6c": "Gangnam-gu", "\uad8c\uc120\uad6c": "Gwonseon-gu",
      "\uacbd\ubd801\uad8c": "Gyeongbu-1", "\uacbd\ubd802\uad8c": "Gyeongbu-2", "\ub3d9\ubd801\uad8c": "East-1"}
KO = {v: k for k, v in EN.items()}
def ko(path): return ">".join(KO[t] for t in path.split(">"))

REG = [" ".join(KO[w] for w in n.split()) for n in (
       "Seoul", "Gwacheon-si", "Gwangmyeong-si", "Seongnam-si Bundang-gu", "Seongnam-si Sujeong-gu", "Seongnam-si Jungwon-gu",
       "Suwon-si Yeongtong-gu", "Suwon-si Jangan-gu", "Suwon-si Paldal-gu", "Anyang-si Dongan-gu", "Yongin-si Suji-gu",
       "Yongin-si Giheung-gu", "Uiwang-si", "Hanam-si", "Hwaseong-si Dongtan-gu", "Guri-si")]

def is_regulated(full):                             # kr.js isRegulated(): every word of a name is in the path
    toks = [s.strip() for s in full.split(">")]
    return any(all(t in toks for t in n.split(" ")) for n in REG)

def js_round(x): return math.floor(x + 0.5)         # rounds like Math.round

def bg(x, cap, rnd=round):                          # only the mix percentage of _bg() in ext_kr_regions.py
    if x is None: return None
    a = min(1, abs(x) / cap); return ("up" if x >= 0 else "down", rnd(4 + a * 30))

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print("eok:", " | ".join(eok(m) for m in (123000, 95000, 312800, -2500, 5000, 0, None)))
    links = calc_links(152000, 88000, 84.97)
    print(f"\nWith jeonse, {len(links)} links:"); [print("  " + u) for u in links]
    print("Without jeonse:", len(calc_links(152000, None, 84.97)), "links")
    for u in (links[0], links[3], links[4], "/ko/tools/purchase/?price=15\uc5b5&area=1e2"):
        print("fields filled on", u.split("?")[0].split("/")[3], "->", prefill(u))
    for full in ("Seoul>Gangnam-gu", "Gyeonggi>Gyeongbu-1>Seongnam-si>Bundang-gu", "Gyeonggi>Seongnam-si",
                 "Gyeonggi>Suwon-si>Gwonseon-gu", "Gyeonggi>East-1>Guri-si", "Gyeonggi>Hwaseong-si>Dongtan-gu", "Gyeonggi>Hwaseong-si"):
        print(f"  {full:42s} regulated {is_regulated(ko(full))}")
    by_month = {"06": 680, "07": 735, "08": 533, "09": 415, "10": 351, "11": 8}   # Nowon-gu deals, June-November 2026
    avg = sum(by_month.values()) / len(by_month)
    print(f"\n6-month average {avg:.1f} deals")
    for m, v in by_month.items():
        c = (v / avg - 1) * 100
        print(f"  month {m} {v:4d} deals {c:+6.1f}% -> {bg(c, 60)}")
    print("Rounding difference: x=-29% cap 60 -> Python", bg(-29, 60), "/ Math.round", bg(-29, 60, js_round))
