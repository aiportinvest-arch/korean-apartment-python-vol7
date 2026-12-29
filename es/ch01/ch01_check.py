"""Comprobación del capítulo 1: cargar tal cual el script de construcción del sitio (build_site.py) y ver que responde igual que la reescritura de ch01_try.py.
La carpeta del script (con build_site.py y pages_ko/) se toma de AIPORT_SITE; si no, de site_build junto a AIPORT_ENGINE.
No se ejecuta la construcción (main); solo se usan sus funciones."""
import importlib.util, io, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch01_try as T

cands = [os.environ.get("AIPORT_SITE")] + ([str(Path(os.environ["AIPORT_ENGINE"]).parent / "site_build")] if os.environ.get("AIPORT_ENGINE") else [])
site = next((c for c in cands if c and (Path(c) / "build_site.py").exists()), None)
if not site:
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/"); sys.exit(0)
spec = importlib.util.spec_from_file_location("build_site", Path(site) / "build_site.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")

# 1) Menú: valores originales del script + las mismas adiciones que hacen los módulos de extensión
base_ok = B.MENU["ko"] == T.MENU_KO and B.TOOL_GROUPS["ko"] == T.TOOL_GROUPS_KO
B.MENU["ko"] = [(g, (it + ["seoul", "gyeonggi"]) if g == T.MARKET else it) for g, it in B.MENU["ko"]]      # ext_kr_regions.py:25
B.MENU["ko"].insert(len(B.MENU["ko"]) - 1, (T.LISTED, ["lrace", "lprofile", "lcompare", "lrates", "lhousing"]))  # ext_listed.py:21
menu, _ = T.apply_extensions(T.MENU_KO, T.TOOL_GROUPS_KO)
print(f"MENU['ko']: coinciden los valores originales: {base_ok} / coinciden tras las extensiones: {B.MENU['ko'] == menu}")
for pid in ("region", "mortgage", "lrace", "data"):
    print(f"  group_of_pid({pid!r}) = {T.GROUP[B.group_of_pid('ko', pid)]!r}, primer grupo lateral en la reescritura = {T.GROUP[T.side_order(menu, pid)[0]]!r}")

# 2) reels_first: todas las plantillas coreanas reales
print("\n| Plantilla | Paneles animados | Mismo resultado | Orden tras construir (6 primeros) |")
print("|---|---:|---|---|")
same_all = True
for f in sorted((Path(site) / "pages_ko").glob("*.html")):
    m = re.search(r"<main[^>]*>(.*?)</main>", f.read_text(encoding="utf-8"), re.S)
    if not m: continue
    inner = m.group(1); n = len(T.REEL_BLOCK.findall(inner))
    a, b = B.reels_first(inner), T.reels_first(inner); same_all &= (a == b)
    if n: print(f"| {f.stem} | {n} | {a == b} | {', '.join(T.order(a)[:6])} |")
print(f"\nMismo resultado en todas las plantillas: {same_all}")

# 3) frame_main: el inicio va a todo el ancho; las demás pantallas son [barra lateral | cuerpo]
demo = '<html><body><main id="main"><h1>x</h1><p class="lead">y</p></main></body></html>'
home = B.frame_main(demo, "ko", "home", {}, None)
print("Envoltura del inicio:", "lx-full" in home and "lab-app" not in home)
side = B.frame_main(demo.replace("<h1>", '<section class="tm-panel reel-panel">R</section><h1>'), "ko", "home", {}, None)
print("Dentro de la envoltura del inicio el panel animado pasa detrás del párrafo inicial:", side.index("reel-panel") > side.index('class="lead"'))
