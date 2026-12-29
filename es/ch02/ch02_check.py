"""Comprobación del capítulo 2: ejecutar las funciones del sitio (node, ch02_js.mjs) y una reescritura en Python sobre el mismo archivo R-ONE (kr_rone.json) y ponerlas junto a los valores de pantalla.
AIPORT_ENGINE = carpeta del motor de cálculo (kr.js, rules.js, rules_kr.json; el módulo común common_kr.js está un nivel arriba),
AIPORT_SITE = carpeta del sitio (con assets/data/kr_rone.json; si el módulo común no está junto al motor, assets/common_kr.js)."""
import json, os, subprocess, sys
from pathlib import Path
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
eng, site = os.environ.get("AIPORT_ENGINE"), os.environ.get("AIPORT_SITE")
if not eng or not site or not (Path(eng) / "kr.js").exists() or not (Path(site) / "assets" / "data" / "kr_rone.json").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/"); sys.exit(0)
eng, data = Path(eng), Path(site) / "assets" / "data"
common = next(p for p in (eng.parent / "common_kr.js", Path(site) / "assets" / "common_kr.js") if p.exists())
args = [str(common), str(eng / "kr.js"), str(eng / "rules_kr.json"), str(data / "kr_rone.json")]
js = json.loads(subprocess.run(["node", str(Path(__file__).with_name("ch02_js.mjs")), *args], capture_output=True, text=True, encoding="utf-8", check=True).stdout)
rone = json.loads((data / "kr_rone.json").read_text(encoding="utf-8"))
REG = json.loads((eng / "rules_kr.json").read_text(encoding="utf-8"))["values"]["regulatedRegionNames"]["v"]

def series(t, rid):
    T = rone["tables"][t]; ks = [k for k in T["series"] if k.split("|")[0] == rid]
    return (T["months"], T["series"][ks[0]]) if ks else None
def last(s):
    m, v = s
    for i in range(len(v) - 1, -1, -1):
        if v[i] is not None: return v[i], m[i], i
def yoy(s):
    l = last(s); p = s[1][l[2] - 12] if l[2] >= 12 else None
    return (l[0] / p - 1) * 100 if p else None
def regulated(full): return any(all(t in full.split(">") for t in n.split(" ")) for n in REG)
def defaults(rid):
    med, jr = last(series("median_price", rid)), last(series("jeonse_ratio", rid)); cv = series("conversion_rate", rid)
    price = med[0] * 1000
    return {"price": price, "jeonse": round(price * jr[0] / 100), "ratio": jr[0], "conv": last(cv)[0] if cv else None,
            "asofConv": last(cv)[1] if cv else None, "regulated": regulated(rone["regions"][rid]["full"])}

SCREEN = {"500001": ("Todo el país", "+3.77%"), "500008": ("Seúl", "+11.72%"),
          "500009": ("Gyeonggi", "+6.66%"), "500011": ("Busan", "+0.50%")}
# Gwangju y Jeonnam: sus rutas en el archivo de datos
PATHS = {"\uad11\uc8fc": "\uc804\ub0a8\uad11\uc8fc>\uad11\uc8fc", "\uc804\ub0a8": "\uc804\ub0a8\uad11\uc8fc>\uc804\ub0a8"}
bad = 0
print("| Región | 1 año (node) | 1 año (Python) | Pantalla | Media 3 años (node) | Precio inicial (KRW 10k) | Jeonse inicial (KRW 10k) | Zona | Conversión (mes) |")
print("|---|---:|---:|---:|---:|---:|---:|---|---:|")
for rid, (nm, sy) in SCREEN.items():
    j = js["regions"][rid]; p = defaults(rid); py = yoy(series("sale_index", rid))
    same = abs(j["yoy"] - py) < 1e-9 and j["d"]["price"] == p["price"] and j["d"]["jeonse"] == p["jeonse"] and j["d"]["regulated"] == p["regulated"]
    bad += not same
    print(f"| {nm} | {j['yoy']:+.4f}% | {py:+.4f}% | {sy} | {j['g3']:+.2f}% | {j['d']['price'] / 1e4:,.0f} | {j['d']['jeonse'] / 1e4:,.0f} | "
          f"{j['d']['regulated']} | {j['d']['conversionPct']:.2f}%({j['d']['asofConv']}) |")
s17 = 0
for nm, j in js["sido"].items():
    py = yoy(series("sale_index", next(k for k, r in rone["regions"].items() if r["full"] == PATHS.get(nm, nm))))
    bad += abs(j["yoy"] - py) > 1e-9; s17 += j["unsold"] or 0
nat = js["national"]
print(f"\nVariación de 1 año en las 17 provincias: {bad} casos en que node y Python difieren (incluidos los 4 de arriba)")
print(f"unsoldNational: {nat['v']:,} unidades ({nat['ym']}, {nat['n']} filas de total provincial) / indicador en pantalla 65,941")
print(f"Sumar unsoldOf de las 17 provincias tal cual da {s17:,} (Gwangju y Jeonnam reciben la misma fila de total conjunto)")
print(f"Funciones del sitio ejecutadas para {len(js['regions'])} regiones y 17 provincias, {js['lines']} líneas de cuerpos recortadas")
