"""Comprobación cruzada del capítulo 3: dar las mismas entradas al motor (node, ch03_js.mjs) y a ch03_try.py, junto a los valores de pantalla.
AIPORT_ENGINE = carpeta del motor (kr.js, engine.js, rules.js, rules_kr.json)."""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch03_try as T
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("no se encontró la carpeta del motor; se omite la comprobación cruzada: vea el resultado guardado en out/"); sys.exit(0)
E = 100_000_000
BASE = dict(price=8 * E, income=9000e4, L=4 * E, r=4.88)
CASES = [  # (nombre, entradas, préstamo máximo y DSR leídos en la pantalla)
    ("Préstamo, valores iniciales", {}, "KRW 320M, 38.7%"),
    ("Precio KRW 2,000M", {"price": 20 * E}, "KRW 400M, 38.7%"),
    ("Ingreso KRW 50M", {"income": 5000e4}, "KRW 229.75M, 69.6%"),
    ("Una vivienda, sin compromiso", {"own": 1}, "KRW 0, 38.7%"),
    ("Deuda previa KRW 40M al año", {"ex": 4000e4}, "KRW 0, 83.1%"),
    ("Ni capital ni restringida", {"metro": False, "reg": False}, "KRW 480.62M, 33.3%"),
    ("Compra, valores iniciales (Seúl)", {"screen": "purchase", "price": 1086e6, "L": 434e6}, "límite KRW 413.56M, 42.0%"),
    ("Compra, deuda previa KRW 40M", {"screen": "purchase", "price": 1086e6, "L": 434e6, "ex": 4000e4}, "sin aviso de exceso, 86.4%"),
]
arg = json.dumps([dict(BASE, name=n, **kw) for n, kw, _ in CASES])
js = json.loads(subprocess.run(["node", str(Path(__file__).with_name("ch03_js.mjs")), eng, arg],
                               capture_output=True, text=True, encoding="utf-8", check=True).stdout)
print(f"rules_kr.json revisado el {js['checked']}")
print("| Caso | Máximo del motor | Python | DSR del motor | Límite DSR 40% | Pantalla |")
print("|---|---:|---:|---:|---:|---|")
bad = 0
for (name, kw, scr), j in zip(CASES, js["out"]):
    a = dict(BASE, **kw); pur = a.pop("screen", None) == "purchase"
    ml = T.max_loan(a["price"], a.get("reg", True), a.get("metro", True), houses=a.get("own", 0))
    st = T.STRESS["metroRegulated"] if a.get("metro", True) and a.get("reg", True) else T.STRESS["other"]
    dm = T.max_loan_by_dsr(a["income"], a["r"], 30, st, a.get("ex", 0))
    m = min(ml["max"], dm or (float("inf") if pur else 0))
    d = T.dsr(a["income"], a["L"], a["r"], 30, st, a.get("ex", 0))[1]
    ok = abs(j["maxAll"] - m) < 2 and abs(j["ratio"] - d) < 1e-6
    bad += not ok
    print(f"| {name} | {T.won(j['maxAll'])} | {T.won(m)} | {j['ratio']:.1f}% | {T.won(j['dsrMax'])} | {scr} |")
print(f"\nCasos en que motor y Python difieren en más de KRW 2: {bad}")
print("Pantalla de compra: cuando el límite por DSR es KRW 0, 'dsrMax || Infinity' deja el límite LTV de"
      f" {T.won(js['out'][-1]['maxAll'])} vigente (la pantalla de préstamo muestra KRW 0).")
