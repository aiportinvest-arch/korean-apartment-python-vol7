"""Comprobación del capítulo 5: ejecuta kr.js y tax_kr.js del sitio en node y compara con ch05_try.
La carpeta del motor se toma de la variable de entorno AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch05_try as P  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/")
    sys.exit(0)
base = Path(eng).resolve().as_uri() + "/"
TEN = [(3e8, 5e7, 9e5, 66.67, 4.0, 2.5), (3e8, 5e7, 9e5, 0, 4.0, 2.5), (5.58e8, 5e7, 1.3e6, 70, 4.0, 3.0)]
SAFE = [(4e8, 3e8, 8e7), (3.6e8, 3e8, 8e7), (1.086e9, 5.58e8, 0)]
LAND = [(5e8, 5e7, 1e6, 2.5, 0), (5e8, 5e7, 1e6, 2.5, 1), (4e8, 3e8, 0, 2.5, 0), (1.086e9, 1e8, 1.5e6, 3.0, 0)]
LEASE = [(3e8, 0), (5e7, 9e5), (1e7, 5e5), (5.58e8, 0)]
js = f"""
import * as K from "{base}kr.js"; import * as T from "{base}tax_kr.js"; import {{ loadRules }} from "{base}rules.js";
import {{ readFileSync }} from "fs";
const R = loadRules(JSON.parse(readFileSync(new URL("{base}rules_kr.json"), "utf8")));
const o = {{}};
o.cap = [1.5, 3.0, 9.0].map(b => K.conversionCapPct(b, R));
o.conv = [K.jeonseToWolse(3e8, 5e7, 5.0), K.wolseToJeonse(5e7, 9e5, 5.0), K.impliedConversionPct(3e8, 5e7, 9e5), K.impliedConversionPct(5e7, 5e7, 9e5)];
o.ten = {json.dumps(TEN)}.map(([j, wd, wm, lr, lrate, dep]) => {{ const t = K.tenantCompare({{ jeonse: j, wolseDeposit: wd, wolseMonthly: wm, loanRatio: lr, loanRatePct: lrate, depositRatePct: dep }}); return [t.jeonseMonthly, t.wolseMonthly, t.diff]; }});
o.safe = {json.dumps(SAFE)}.map(([p, d, s]) => {{ const r = K.depositSafety({{ price: p, deposit: d, senior: s }}); return [r.jeonseRatioPct, r.riskRatioPct]; }});
o.land = {json.dumps(LAND)}.map(([p, d, m, r, v]) => {{ const y = K.landlordYield({{ price: p, deposit: d, monthly: m, depositRatePct: r, vacancyMonths: v }}); return [y.annualIncome, y.invested, y.yieldPct]; }});
o.lease = {json.dumps(LEASE)}.map(([d, m]) => {{ const f = T.brokerageFee({{ kind: "lease", deposit: d, monthly: m }}, R); return [f.amount, f.fee, f.total]; }});
console.log(JSON.stringify(o));
"""
tmp = Path(tempfile.gettempdir()) / "ch05_check.mjs"
tmp.write_text(js, encoding="utf-8")
J = json.loads(subprocess.run(["node", str(tmp)], capture_output=True, text=True, check=True).stdout)
rows = []
rows += [(f"tope (tasa oficial {b}%)", P.conversion_cap(b), e) for b, e in zip((1.5, 3.0, 9.0), J["cap"])]
py_conv = [P.jeonse_to_wolse(3e8, 5e7, 5.0), P.wolse_to_jeonse(5e7, 9e5, 5.0), P.implied_pct(3e8, 5e7, 9e5)]
rows += [(nm, a, b) for nm, a, b in zip(("jeonse a renta (won/mes)", "renta a jeonse (won)", "tasa implícita (%)"), py_conv, J["conv"])]
print(f"Tasa implícita si los dos depósitos son iguales: Python {P.implied_pct(5e7, 5e7, 9e5)}, motor {J['conv'][3]}")
for args, e in zip(TEN, J["ten"]):
    p = P.tenant_compare(*args)
    rows += [(f"inquilino {args[0] / 1e6:g}M, prést. {args[3]}%: {k}", a, b) for k, a, b in zip(("jeonse/mes", "renta/mes", "dif."), p[:3], e)]
for args, e in zip(SAFE, J["safe"]):
    rows += [(f"seguridad, precio {args[0] / 1e6:g}M: {k}", a, b) for k, a, b in zip(("ratio jeonse", "ratio riesgo"), P.deposit_safety(*args), e)]
for args, e in zip(LAND, J["land"]):
    rows += [(f"arr. {args[0] / 1e6:g}M, dep {args[1] / 1e6:g}M, vac {args[4]}: {k}", a, b) for k, a, b in zip(("ingreso", "invertido", "rend."), P.landlord_yield(*args), e)]
for args, e in zip(LEASE, J["lease"]):
    rows += [(f"corredor {args[0] / 1e6:g}M+{args[1] / 1e6:g}M: {k}", a, b) for k, a, b in zip(("base", "tope", "con IVA"), P.broker_lease(*args), e)]
worst = 0.0
for nm, a, b in rows:
    d = abs(a - b); worst = max(worst, d)
    print(f" {nm:<40} py {a:>16,.4f} js {b:>16,.4f} d {d:.6f}")
print(f"{len(rows)} valores, diferencia máxima {worst:.6f} -> {'coincide' if worst < 1e-6 else 'NO COINCIDE'}")
