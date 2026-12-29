"""Comprobación del capítulo 16: (1) ejecutar en node isRegulated() de kr.js sobre todas las rutas de región de
Seúl y Gyeonggi de R-ONE y comparar con la versión Python de ch16_try.py; (2) contar, en las páginas de distrito,
cuándo queda en blanco la razón de jeonse de un complejo; (3) revisar que existan en las calculadoras los campos
que nombra seoul_prefill.js. AIPORT_ENGINE = carpeta del motor (kr.js, rules.js, rules_kr.json),
AIPORT_SITE = carpeta del sitio (assets/, ko/)."""
import json, os, re, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch16_try import is_regulated, PREFILL, EN

eng, site = os.environ.get("AIPORT_ENGINE"), os.environ.get("AIPORT_SITE")
if not eng or not site or not (Path(eng) / "kr.js").exists() or not (Path(site) / "ko").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/"); sys.exit(0)
E, S = Path(eng), Path(site)
SEOUL, GG = "\uc11c\uc6b8", "\uacbd\uae30"
rone = json.loads((S / "assets" / "data" / "kr_rone.json").read_text(encoding="utf-8"))
fulls = sorted({r["full"] for r in rone["regions"].values() if r["full"].split(">")[0] in (SEOUL, GG)})

js = """
import { readFileSync } from "node:fs";
const K = await import(process.argv[2]); const { loadRules } = await import(process.argv[3]);
const R = loadRules(JSON.parse(readFileSync(process.argv[4], "utf8")));
const f = JSON.parse(readFileSync(0, "utf8"));
console.log(JSON.stringify({ reg: f.map(x => K.isRegulated(x, R)), names: R.regulatedRegionNames ?? null }));
"""
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / "c16.mjs"; p.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(p), (E / "kr.js").as_uri(), (E / "rules.js").as_uri(), str(E / "rules_kr.json")],
                       input=json.dumps(fulls), capture_output=True, text=True, encoding="utf-8")
if r.returncode: print("node falló:", r.stderr.strip()[:300]); sys.exit(0)
J = json.loads(r.stdout)
py = [is_regulated(f) for f in fulls]
diff = [f for f, a, b in zip(fulls, py, J["reg"]) if a != b]
print(f"{len(fulls)} rutas de Seúl y Gyeonggi: kr.js True {sum(J['reg'])}, Python True {sum(py)}, distintas {len(diff)}")
gg_true = sorted({f.split(">")[-1] if f.count(">") == 1 else ">".join(f.split(">")[-2:]) for f, b in zip(fulls, J["reg"]) if b and f.startswith(GG)})
MORE = {"\uc11c\ud574\uc548\uad8c": "Costa Oeste"}            # nombres de área que solo aparecen en las rutas de R-ONE
name = lambda path: ">".join({**EN, **MORE}.get(t, "?") for t in path.split(">"))
print("Nombres finales de Gyeonggi con True:", ", ".join(name(x) for x in gg_true))

# (2) filas de complejos con muestra pequeña
ROW = re.compile(r'<td>[\d.]+㎡<br><span class="src">(\d+)\uac74([^<]*)</span></td><td>[^<]*</td><td>([^<]*)<br><span class="src">(\d+)\uac74</span></td><td>([^<]*)</td><td>([^<]*)</td>')
cnt = Counter()
for area in ("seoul", "gyeonggi"):
    for h in (S / "ko" / area).glob("*/index.html"):
        for nb, tag, jeon, nj, ratio, gap in ROW.findall(h.read_text(encoding="utf-8")):
            cnt[(int(nb) < 3, min(int(nj), 2), ratio.strip() in ("–", ""))] += 1
print(f"\n{sum(cnt.values())} filas de complejos (todas las páginas de distrito y ciudad)")
print("ventas        contratos     razón      filas")
for (lo, nj, blank), n in sorted(cnt.items()):
    print(f"{'menos de 3' if lo else '3 o más':12s}  {('0', '1', '2 o más')[nj]:12s}  {'en blanco' if blank else 'visible':9s}  {n:5d}")

# (3) campos de entrada que nombra el mapa de prellenado
for path, m in PREFILL.items():
    h = (S / path.strip("/") / "index.html").read_text(encoding="utf-8")
    ok = {i: (f'id="{i}"' in h) for i in m.values()}
    print(f"{path:28s} campos {ok}  carga seoul_prefill.js {'seoul_prefill.js' in h}")
