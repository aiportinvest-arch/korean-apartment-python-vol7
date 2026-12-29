"""Comprobación del capítulo 15 con los datos del sitio (assets/data): (1) la matriz de correlación del panel 5 del
tablero y (2) la cuadrícula de Gyeonggi, calculadas en Python y con los módulos del sitio (corr de terminal.js,
gridFromCoords de map.js) en node; (3) si los números de región de las filas de ventas y de precio de vivienda
nueva corresponden a sus regiones. AIPORT_SITE = carpeta del sitio (con assets/). Sin ella, se imprime un aviso."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch15_try import corr, mom, grid_from_coords

site = os.environ.get("AIPORT_SITE")
if not site or not (Path(site) / "assets" / "map.js").exists():
    print("No se encontró la carpeta del sitio; se omite la comprobación: vea los resultados en out/"); sys.exit(0)
A = Path(site) / "assets"; D = A / "data"
rone = json.loads((D / "kr_rone.json").read_text(encoding="utf-8"))
gg = json.loads((D / "kr_gg_units.json").read_text(encoding="utf-8"))
JG = "\uc804\ub0a8\uad11\uc8fc>"          # claves: nombres coreanos de región de los datos
SIDO = [("Seúl", "\uc11c\uc6b8"), ("Gyeonggi", "\uacbd\uae30"), ("Incheon", "\uc778\ucc9c"), ("Busan", "\ubd80\uc0b0"),
        ("Daegu", "\ub300\uad6c"), ("Daejeon", "\ub300\uc804"), ("Ulsan", "\uc6b8\uc0b0"), ("Sejong", "\uc138\uc885"),
        ("Gangwon", "\uac15\uc6d0"), ("Chungbuk", "\ucda9\ubd81"), ("Chungnam", "\ucda9\ub0a8"), ("Jeonbuk", "\uc804\ubd81"),
        ("Gyeongbuk", "\uacbd\ubd81"), ("Gyeongnam", "\uacbd\ub0a8"), ("Jeju", "\uc81c\uc8fc"),
        ("Gwangju", JG + "\uad11\uc8fc"), ("Jeonnam", JG + "\uc804\ub0a8")]
rid = lambda full: next((k for k, r in rone["regions"].items() if r["full"] == full), None)
def ser(tbl, i, item=None):
    t = rone["tables"][tbl]
    ks = [k for k in t["series"] if k.split("|")[0] == i and (item is None or t["items"][k] == item)]
    return t["series"][ks[0]] if ks else None
def last(v): return next((x for x in reversed(v or []) if x is not None), None)

# (1) correlación de cambios mensuales, 8 provincias de mayor precio mediano
sd = [(lab, rid(full)) for lab, full in SIDO]
top8 = sorted(sd, key=lambda r: -(last(ser("median_price", r[1])) or 0))[:8]
CH = {i: mom(ser("sale_index", i)) for _, i in top8}
pairs = sorted(((a[0], b[0], corr(CH[a[1]], CH[b[1]])) for k, a in enumerate(top8) for b in top8[k + 1:]), key=lambda p: -p[2])
print("8 primeras:", [l for l, _ in top8])
print("Python, par más alto:", pairs[0][0], pairs[0][1], round(pairs[0][2], 4), "\n  par más bajo:", pairs[-1][0], pairs[-1][1], round(pairs[-1][2], 4))

# (2) cuadrícula de Gyeonggi: tabla latitud/longitud de kr_maps.js, en el orden de ggMap
src = (A / "kr_maps.js").read_text(encoding="utf-8")
LL = {m[0] or m[1]: (float(m[2]), float(m[3])) for m in re.findall(r'(?:"([\w-]+)"|(\b[a-z][\w]*)): \[([\d.]+), ([\d.]+)\]', src.split("const GG_LL")[1].split("};")[0])}
items = [("__seoul", 126.99, 37.56)] + [(u["slug"], *LL[u["slug"]]) for u in gg["units"] if u["slug"] in LL]
py_grid = grid_from_coords(items, 126.6, 38.12, .1, .085)

js = """
import { readFileSync } from "node:fs";
globalThis.document = { documentElement: { lang: "ko" } };
const T = await import(process.argv[2]); const M = await import(process.argv[3]);
const a = JSON.parse(readFileSync(0, "utf8"));
const g = M.gridFromCoords(a.items.map(([id, lon, lat]) => ({ id, lon, lat })), { lon0: 126.6, lat0: 38.12, dx: .1, dy: .085 });
console.log(JSON.stringify({ c: a.pairs.map(([x, y]) => T.corr(x, y)), g: g.map(o => [o.id, o.col, o.row]) }));
"""
arg = json.dumps({"items": items, "pairs": [[CH[a[1]], CH[b[1]]] for k, a in enumerate(top8) for b in top8[k + 1:]]})
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "c15.mjs"; f.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(f), (A / "terminal.js").as_uri(), (A / "map.js").as_uri()], input=arg, capture_output=True, text=True, encoding="utf-8")
if r.returncode: print("node falló:", r.stderr.strip()[:300]); sys.exit(0)
J = json.loads(r.stdout)
py_c = [corr(CH[a[1]], CH[b[1]]) for k, a in enumerate(top8) for b in top8[k + 1:]]
print(f"Correlaciones, {len(py_c)} pares: máxima diferencia {max(abs(x - y) for x, y in zip(py_c, J['c'])):.1e}")
same = sum(tuple(p) == tuple(q) for p, q in zip(py_grid, J["g"]))
print(f"Cuadrícula de Gyeonggi: {same} de {len(py_grid)} mosaicos en el mismo lugar -> {'coincide' if same == len(py_grid) else 'difiere'}")

# (3) números de región de las filas de ventas y de precio de vivienda nueva
UNITS = "\ub3d9(\ud638)\uc218"            # nombre del ítem en los datos: número de viviendas
tr = {lab: last(ser("trades_sale", rid(full), UNITS)) for lab, full in [("Área capital", "\uc218\ub3c4\uad8c"), ("Seúl", "\uc11c\uc6b8"), ("Gyeonggi", "\uacbd\uae30"), ("Incheon", "\uc778\ucc9c")]}
molit = sum((u.get("trades_by_month") or {}).get("202609", 0) for u in gg["units"])
print("Ventas R-ONE, sept. 2026 (valor que lee la tabla de pantalla):\n ", tr)
print("Ventas declaradas al ministerio, 47 zonas de Gyeonggi, sept. 2026:", molit)
pp = {k.split("|")[0] for k in rone["tables"]["presale_price_region"]["series"]}
print("Números de región comunes a la tabla de vivienda nueva y las provincias:\n ", len(pp & {i for _, i in sd}), "/ provincias", len(sd))
