"""1장: 한국어 메뉴(네 묶음 + 확장 모듈이 더하는 것)와 reels_first()를 표준 라이브러리로 다시 쓴다.
빌드 스크립트의 MENU·TOOL_GROUPS 값과 확장 모듈(ext_kr_regions·ext_listed)의 덧붙이기를 상수로 옮겼다."""
import re

MENU_KO = [("시장", ["map", "board", "region"]), ("판단", ["purchase", "mortgage", "jeonse", "tax"]),
           ("투자", ["gap", "auction", "pubauction", "presale", "redev"]), ("근거", ["data", "method", "limits"])]
TOOL_GROUPS_KO = ("시장", "판단", "투자")
NAV = {"map": "시장 지도", "board": "시장 보드", "region": "지역 시장", "seoul": "서울 아파트", "gyeonggi": "경기 아파트",
       "purchase": "매매", "mortgage": "대출·DSR", "jeonse": "전월세", "tax": "세금·비용", "gap": "갭투자", "auction": "경매",
       "pubauction": "공매", "presale": "분양·청약", "redev": "재건축", "lrace": "순위 경주", "lprofile": "종목 프로필",
       "lcompare": "종목 비교", "lrates": "금리 민감도", "lhousing": "주택가격과 비교", "data": "자료·갱신", "method": "방법", "limits": "한계·면책"}

def apply_extensions(menu, groups):
    """ext_kr_regions.pre: 시장 묶음 끝에 서울·경기 / ext_listed.pre: 근거 바로 앞에 상장 부동산 묶음."""
    menu = [(g, (it + ["seoul", "gyeonggi"]) if g == "시장" else it) for g, it in menu]
    menu.insert(len(menu) - 1, ("상장 부동산", ["lrace", "lprofile", "lcompare", "lrates", "lhousing"]))
    return menu, groups + ("상장 부동산",)

def side_order(menu, cur):
    """build_site.side(): 지금 화면이 속한 묶음을 맨 위로, 나머지는 원래 순서."""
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
    """본문 덩어리의 순서를 이름표로 돌려준다."""
    tags = [("h1", r"<h1>"), ("lead", r'<p class="lead"'), ("hero", r'class="hero-block"'), ("wrap", r'class="lx-wrap"'),
            ("note", r'<p class="note"'), ("reel", r'reel-panel'), ("tm", r'id="tm"'), ("card", r'class="two"')]
    hits = []
    for name, pat in tags:
        hits += [(m.start(), name) for m in re.finditer(pat, html)]
    return [n for _, n in sorted(hits)]

SAMPLES = {   # 실제 템플릿 <main> 안의 뼈대만 옮긴 것(지역 시장·매매·홈)
    "지역 시장": '<h1>지역 시장 지표</h1>\n<p class="lead">…</p>\n<section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">A</section>\n',
    "매매": '<h1>매매 시나리오</h1>\n<p class="lead">…</p>\n<section class="tm-panel reel-panel">A</section>\n<div class="two">…</div><section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">B</section>\n',
    "홈": '<section class="pi-cover"><h1>…</h1></section>\n<div class="lx-wrap">\n<p class="note">…</p>\n<section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">A</section>\n',
}

if __name__ == "__main__":
    menu, groups = apply_extensions(MENU_KO, TOOL_GROUPS_KO)
    print("| 묶음 | 화면 수 | 메뉴 이름 | '모든 도구' 카드 |")
    print("|---|---:|---|---|")
    for g, it in menu:
        print(f"| {g} | {len(it)} | {', '.join(NAV[i] for i in it)} | {'있음' if g in groups else '없음'} |")
    n = sum(len(it) for _, it in menu); nt = sum(len(it) for g, it in menu if g in groups)
    print(f"\n빌드 스크립트 MENU만 보면 {sum(len(it) for _, it in MENU_KO)}개, 확장 모듈을 더하면 {n}개(카드로 나오는 도구 {nt}개 + 근거 {n - nt}개)")
    print("사이드바 묶음 순서(지역 시장에서):", " > ".join(side_order(menu, "region")))
    print("사이드바 묶음 순서(대출·DSR에서):", " > ".join(side_order(menu, "mortgage")))
    for name, html in SAMPLES.items():
        print(f"\n[{name}] 빌드 전 {order(html)}")
        print(f"[{name}] 빌드 뒤 {order(reels_first(html))}")
