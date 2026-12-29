"""Chapter 1 check: load the site build script (build_site.py) as is and see that it gives the same answers as the rewrite in ch01_try.py.
The build script folder (with build_site.py and pages_ko/) comes from AIPORT_SITE, otherwise from site_build next to AIPORT_ENGINE.
The build (main) is not run; only its functions are used."""
import importlib.util, io, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch01_try as T

cands = [os.environ.get("AIPORT_SITE")] + ([str(Path(os.environ["AIPORT_ENGINE"]).parent / "site_build")] if os.environ.get("AIPORT_ENGINE") else [])
site = next((c for c in cands if c and (Path(c) / "build_site.py").exists()), None)
if not site:
    print("App engine folder not found, check skipped: see the results in out/"); sys.exit(0)
spec = importlib.util.spec_from_file_location("build_site", Path(site) / "build_site.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")

# 1) Menu: original build-script values + the same additions the extension modules make
base_ok = B.MENU["ko"] == T.MENU_KO and B.TOOL_GROUPS["ko"] == T.TOOL_GROUPS_KO
B.MENU["ko"] = [(g, (it + ["seoul", "gyeonggi"]) if g == T.MARKET else it) for g, it in B.MENU["ko"]]      # ext_kr_regions.py:25
B.MENU["ko"].insert(len(B.MENU["ko"]) - 1, (T.LISTED, ["lrace", "lprofile", "lcompare", "lrates", "lhousing"]))  # ext_listed.py:21
menu, _ = T.apply_extensions(T.MENU_KO, T.TOOL_GROUPS_KO)
print(f"MENU['ko'] original values match: {base_ok} / match after extensions: {B.MENU['ko'] == menu}")
for pid in ("region", "mortgage", "lrace", "data"):
    print(f"  group_of_pid({pid!r}) = {T.GROUP[B.group_of_pid('ko', pid)]!r}, first sidebar group in the rewrite = {T.GROUP[T.side_order(menu, pid)[0]]!r}")

# 2) reels_first: every real Korean template
print("\n| Template | Animated panels | Same result | Order after build (first 6) |")
print("|---|---:|---|---|")
same_all = True
for f in sorted((Path(site) / "pages_ko").glob("*.html")):
    m = re.search(r"<main[^>]*>(.*?)</main>", f.read_text(encoding="utf-8"), re.S)
    if not m: continue
    inner = m.group(1); n = len(T.REEL_BLOCK.findall(inner))
    a, b = B.reels_first(inner), T.reels_first(inner); same_all &= (a == b)
    if n: print(f"| {f.stem} | {n} | {a == b} | {', '.join(T.order(a)[:6])} |")
print(f"\nSame result on every template: {same_all}")

# 3) frame_main: home is full width, other screens are [sidebar | body]
demo = '<html><body><main id="main"><h1>x</h1><p class="lead">y</p></main></body></html>'
home = B.frame_main(demo, "ko", "home", {}, None)
print("Home wrapping:", "lx-full" in home and "lab-app" not in home)
side = B.frame_main(demo.replace("<h1>", '<section class="tm-panel reel-panel">R</section><h1>'), "ko", "home", {}, None)
print("Inside the home wrapping the animated panel moves after the intro paragraph:", side.index("reel-panel") > side.index('class="lead"'))
