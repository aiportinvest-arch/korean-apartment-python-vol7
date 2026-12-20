"""1장 대조: 사이트 빌드 스크립트(build_site.py)를 그대로 불러와 ch01_try.py 의 다시 쓴 함수와 같은 답을 내는지 본다.
빌드 스크립트 폴더(build_site.py 와 pages_ko/ 가 있는 곳)는 AIPORT_SITE 에서, 없으면 AIPORT_ENGINE 옆의 site_build 에서 찾는다.
빌드(main)는 실행하지 않고 함수만 쓴다."""
import importlib.util, io, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch01_try as T

cands = [os.environ.get("AIPORT_SITE")] + ([str(Path(os.environ["AIPORT_ENGINE"]).parent / "site_build")] if os.environ.get("AIPORT_ENGINE") else [])
site = next((c for c in cands if c and (Path(c) / "build_site.py").exists()), None)
if not site:
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
spec = importlib.util.spec_from_file_location("build_site", Path(site) / "build_site.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")

# 1) 메뉴: 빌드 스크립트 원래 값 + 확장 모듈과 같은 덧붙이기
base_ok = B.MENU["ko"] == T.MENU_KO and B.TOOL_GROUPS["ko"] == T.TOOL_GROUPS_KO
B.MENU["ko"] = [(g, (it + ["seoul", "gyeonggi"]) if g == "시장" else it) for g, it in B.MENU["ko"]]      # ext_kr_regions.py:25
B.MENU["ko"].insert(len(B.MENU["ko"]) - 1, ("상장 부동산", ["lrace", "lprofile", "lcompare", "lrates", "lhousing"]))  # ext_listed.py:21
menu, _ = T.apply_extensions(T.MENU_KO, T.TOOL_GROUPS_KO)
print(f"MENU['ko'] 원래 값 일치: {base_ok} / 확장 뒤 일치: {B.MENU['ko'] == menu}")
for pid in ("region", "mortgage", "lrace", "data"):
    print(f"  group_of_pid({pid!r}) = {B.group_of_pid('ko', pid)!r}, 다시 쓴 사이드바 첫 묶음 = {T.side_order(menu, pid)[0]!r}")

# 2) reels_first: 실제 한국어 템플릿 전부
print("\n| 템플릿 | 움직이는 화면 | 같은 결과 | 빌드 뒤 순서(앞 6개) |")
print("|---|---:|---|---|")
same_all = True
for f in sorted((Path(site) / "pages_ko").glob("*.html")):
    m = re.search(r"<main[^>]*>(.*?)</main>", f.read_text(encoding="utf-8"), re.S)
    if not m: continue
    inner = m.group(1); n = len(T.REEL_BLOCK.findall(inner))
    a, b = B.reels_first(inner), T.reels_first(inner); same_all &= (a == b)
    if n: print(f"| {f.stem} | {n} | {a == b} | {', '.join(T.order(a)[:6])} |")
print(f"\n모든 템플릿에서 같은 결과: {same_all}")

# 3) frame_main: 홈은 전체 폭, 나머지는 [사이드바 | 본문]
demo = '<html><body><main id="main"><h1>x</h1><p class="lead">y</p></main></body></html>'
home = B.frame_main(demo, "ko", "home", {}, None)
print("홈 감싸기:", "lx-full" in home and "lab-app" not in home)
side = B.frame_main(demo.replace("<h1>", '<section class="tm-panel reel-panel">R</section><h1>'), "ko", "home", {}, None)
print("홈 감싸기 안에서 움직이는 화면이 소개 문단 뒤로:", side.index("reel-panel") > side.index('class="lead"'))
