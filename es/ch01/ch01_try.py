"""Capítulo 1: el menú de la edición coreana (cuatro grupos más lo que agregan los módulos de extensión) y reels_first(), reescritos con la biblioteca estándar.
Los valores MENU y TOOL_GROUPS del script y las adiciones de los módulos (ext_kr_regions, ext_listed) se copian como constantes."""
import re

MARKET, DECIDE, INVEST, EVIDENCE = "\uc2dc\uc7a5", "\ud310\ub2e8", "\ud22c\uc790", "\uadfc\uac70"   # las claves coreanas de grupo del propio script
LISTED = "\uc0c1\uc7a5 \ubd80\ub3d9\uc0b0"                                                          # grupo que agrega ext_listed
GROUP = {MARKET: "Mercado", DECIDE: "Decidir", INVEST: "Invertir", EVIDENCE: "Evidencia", LISTED: "Inmobiliario cotizado"}
MENU_KO = [(MARKET, ["map", "board", "region"]), (DECIDE, ["purchase", "mortgage", "jeonse", "tax"]),
           (INVEST, ["gap", "auction", "pubauction", "presale", "redev"]), (EVIDENCE, ["data", "method", "limits"])]
TOOL_GROUPS_KO = (MARKET, DECIDE, INVEST)
NAV = {"map": "Mapa del mercado", "board": "Tablero del mercado", "region": "Mercado regional", "seoul": "Apartamentos de Seúl", "gyeonggi": "Apartamentos de Gyeonggi",
       "purchase": "Compra", "mortgage": "Préstamo y DSR", "jeonse": "Jeonse y alquiler", "tax": "Impuestos y costos", "gap": "Inversión gap", "auction": "Subasta judicial",
       "pubauction": "Venta pública", "presale": "Vivienda nueva", "redev": "Reurbanización", "lrace": "Carrera de posiciones", "lprofile": "Perfil de la acción",
       "lcompare": "Comparación de acciones", "lrates": "Sensibilidad a tasas", "lhousing": "Frente al precio de la vivienda", "data": "Datos y actualización", "method": "Método", "limits": "Límites y aviso"}

def apply_extensions(menu, groups):
    """ext_kr_regions.pre: Seúl y Gyeonggi al final de Mercado / ext_listed.pre: grupo Inmobiliario cotizado justo antes de Evidencia."""
    menu = [(g, (it + ["seoul", "gyeonggi"]) if g == MARKET else it) for g, it in menu]
    menu.insert(len(menu) - 1, (LISTED, ["lrace", "lprofile", "lcompare", "lrates", "lhousing"]))
    return menu, groups + (LISTED,)

def side_order(menu, cur):
    """build_site.side(): el grupo de la pantalla actual va arriba; los demás conservan su orden."""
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
    """Devuelve el orden de los bloques del cuerpo como etiquetas."""
    tags = [("h1", r"<h1>"), ("lead", r'<p class="lead"'), ("hero", r'class="hero-block"'), ("wrap", r'class="lx-wrap"'),
            ("note", r'<p class="note"'), ("reel", r'reel-panel'), ("tm", r'id="tm"'), ("card", r'class="two"')]
    hits = []
    for name, pat in tags:
        hits += [(m.start(), name) for m in re.finditer(pat, html)]
    return [n for _, n in sorted(hits)]

SAMPLES = {   # solo el esqueleto dentro de <main> de las plantillas reales (mercado regional, compra, inicio)
    "Mercado regional": '<h1>Indicadores del mercado regional</h1>\n<p class="lead">…</p>\n<section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">A</section>\n',
    "Compra": '<h1>Escenario de compra</h1>\n<p class="lead">…</p>\n<section class="tm-panel reel-panel">A</section>\n<div class="two">…</div><section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">B</section>\n',
    "Inicio": '<section class="pi-cover"><h1>…</h1></section>\n<div class="lx-wrap">\n<p class="note">…</p>\n<section class="tm" id="tm"></section>\n<section class="tm-panel reel-panel">A</section>\n',
}

if __name__ == "__main__":
    menu, groups = apply_extensions(MENU_KO, TOOL_GROUPS_KO)
    print("| Grupo | Pantallas | Nombres en el menú | Tarjetas en 'Todas las herramientas' |")
    print("|---|---:|---|---|")
    for g, it in menu:
        print(f"| {GROUP[g]} | {len(it)} | {', '.join(NAV[i] for i in it)} | {'sí' if g in groups else 'no'} |")
    n = sum(len(it) for _, it in menu); nt = sum(len(it) for g, it in menu if g in groups)
    print(f"\nSolo con MENU del script: {sum(len(it) for _, it in MENU_KO)}; con los módulos de extensión: {n} ({nt} herramientas en tarjetas + {n - nt} de evidencia)")
    print("Orden de grupos en la barra lateral (en Mercado regional):", " > ".join(GROUP[g] for g in side_order(menu, "region")))
    print("Orden de grupos en la barra lateral (en Préstamo y DSR):", " > ".join(GROUP[g] for g in side_order(menu, "mortgage")))
    for name, html in SAMPLES.items():
        print(f"\n[{name}] antes de construir   {order(html)}")
        print(f"[{name}] después de construir {order(reels_first(html))}")
