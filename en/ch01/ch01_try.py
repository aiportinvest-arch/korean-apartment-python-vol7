"""Chapter 1: the Korean-edition menu (four groups plus what the extension modules add) and reels_first(), rewritten with the standard library.
The MENU and TOOL_GROUPS values of the build script and the additions of the extension modules (ext_kr_regions, ext_listed) are copied as constants."""
import re

MARKET, DECIDE, INVEST, EVIDENCE = "\uc2dc\uc7a5", "\ud310\ub2e8", "\ud22c\uc790", "\uadfc\uac70"   # the build script's own Korean group keys
LISTED = "\uc0c1\uc7a5 \ubd80\ub3d9\uc0b0"                                                          # group added by ext_listed
GROUP = {MARKET: "Market", DECIDE: "Decide", INVEST: "Invest", EVIDENCE: "Evidence", LISTED: "Listed property"}
MENU_KO = [(MARKET, ["map", "board", "region"]), (DECIDE, ["purchase", "mortgage", "jeonse", "tax"]),
           (INVEST, ["gap", "auction", "pubauction", "presale", "redev"]), (EVIDENCE, ["data", "method", "limits"])]
TOOL_GROUPS_KO = (MARKET, DECIDE, INVEST)
NAV = {"map": "Market map", "board": "Market board", "region": "Regional market", "seoul": "Seoul apartments", "gyeonggi": "Gyeonggi apartments",
       "purchase": "Purchase", "mortgage": "Loan and DSR", "jeonse": "Jeonse and rent", "tax": "Taxes and costs", "gap": "Gap investing", "auction": "Court auction",
       "pubauction": "Public sale", "presale": "New-home sales", "redev": "Redevelopment", "lrace": "Ranking race", "lprofile": "Stock profile",
       "lcompare": "Stock comparison", "lrates": "Rate sensitivity", "lhousing": "Versus house prices", "data": "Data and updates", "method": "Method", "limits": "Limits and disclaimer"}

def apply_extensions(menu, groups):
    """ext_kr_regions.pre: Seoul and Gyeonggi at the end of Market / ext_listed.pre: Listed property group just before Evidence."""
    menu = [(g, (it + ["seoul", "gyeonggi"]) if g == MARKET else it) for g, it in menu]
    menu.insert(len(menu) - 1, (LISTED, ["lrace", "lprofile", "lcompare", "lrates", "lhousing"]))
    return menu, groups + (LISTED,)

def side_order(menu, cur):
    """build_site.side(): the current screen's group goes on top, the rest keep their order."""
    cg = next((g for g, it in menu if cur in it), None)
    return [g for g, _ in menu if g == cg] + [g for g, _ in menu if g != cg]

REEL_BLOCK = re.compile(r'<section class="tm-panel reel-panel">.*?</section>\n?', re.S)
def reels_first(inner):
    blocks = REEL_BLOCK.findall(inner)
    if not blocks: return inner
    rest = REEL_BLOCK.sub("", inner)
    for pat in (r'<div class="lx-wrap">\n?', r'<(section|div) class="hero-block">.*?</\1>\n?', r'<p class="lead"[^>]*>.*?</p>\n?', r'</h1>\n?'):
        mm = re.search(pat, rest, re.S)
        if mm: return rest[:mm.end()] + "".join(blocks) + rest[mm.end():]
    return "".join(blocks) + rest

def order(html):
    """Return the order of the body blocks as labels."""
    tags = [("h1", r"<h1>"), ("lead", r'<p class="lead"'), ("hero", r'class="hero-block"'), ("wrap", r'class="lx-wrap"'),
            ("note", r'<p class="note"'), ("reel", r'reel-panel'), ("tm", r'id="tm"'), ("card", r'class="two"')]
    hits = []
    for name, pat in tags:
        hits += [(m.start(), name) for m in re.finditer(pat, html)]
    return [n for _, n in sorted(hits)]

SAMPLES = {   # only the skeleton inside <main> of the real templates (regional market, purchase, home)
    "Regional market": '<h1>Regional market indicators</h1>\n<p class="lead">…</p>\n<section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">A</section>\n',
    "Purchase": '<h1>Purchase scenario</h1>\n<p class="lead">…</p>\n<section class="tm-panel reel-panel">A</section>\n<div class="two">…</div><section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">B</section>\n',
    "Home": '<section class="pi-cover"><h1>…</h1></section>\n<div class="lx-wrap">\n<p class="note">…</p>\n<section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">A</section>\n',
}

if __name__ == "__main__":
    menu, groups = apply_extensions(MENU_KO, TOOL_GROUPS_KO)
    print("| Group | Screens | Menu names | 'All tools' cards |")
    print("|---|---:|---|---|")
    for g, it in menu:
        print(f"| {GROUP[g]} | {len(it)} | {', '.join(NAV[i] for i in it)} | {'yes' if g in groups else 'no'} |")
    n = sum(len(it) for _, it in menu); nt = sum(len(it) for g, it in menu if g in groups)
    print(f"\nBuild-script MENU alone: {sum(len(it) for _, it in MENU_KO)}; with extension modules: {n} ({nt} tools shown as cards + {n - nt} evidence)")
    print("Sidebar group order (on Regional market):", " > ".join(GROUP[g] for g in side_order(menu, "region")))
    print("Sidebar group order (on Loan and DSR):", " > ".join(GROUP[g] for g in side_order(menu, "mortgage")))
    for name, html in SAMPLES.items():
        print(f"\n[{name}] before build {order(html)}")
        print(f"[{name}] after build  {order(reels_first(html))}")
