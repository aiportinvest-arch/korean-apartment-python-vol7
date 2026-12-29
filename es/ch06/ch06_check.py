"""Comprobación del capítulo 6: ejecuta gapInvest, gapRisk y gapWorstCase del kr.js del sitio en node
y compara con ch06_try y ch06_try_b.
La carpeta del motor se toma de la variable de entorno AIPORT_ENGINE."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch06_try import gap_risk, gap_worst  # noqa: E402
from ch06_try_b import gap_invest  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("No se encontró la carpeta del motor de la aplicación; se omite la comprobación: vea los resultados en out/")
    sys.exit(0)
base = Path(eng).resolve().as_uri() + "/"
# (precio, jeonse, años, alza, alza del jeonse, préstamo, tasa, viviendas, zona designada, otros)
CASES = [(5e8, 4e8, 2, 0, 0, 0, 0, 2, False, 0), (5e8, 4e8, 2, 4.88, 0, 0, 0, 2, False, 0), (5e8, 4e8, 2, -10.56, 0, 0, 0, 2, False, 0),
         (5e8, 4e8, 4, 0, -5, 0, 0, 2, False, 0), (5e8, 4e8, 4, 5, 5, 0, 0, 2, True, 0), (5e8, 4e8, 1, 20, 0, 0, 0, 2, False, 0),
         (1.6e9, 1e9, 4, 3, 0, 2e8, 4.88, 3, True, 3e6), (4.78e8, 3.2e8, 4, 0, 0, 0, 4.88, 2, False, 3e6)]
js = f"""
import * as K from "{base}kr.js"; import {{ loadRules }} from "{base}rules.js";
import {{ readFileSync }} from "fs";
const R = loadRules(JSON.parse(readFileSync(new URL("{base}rules_kr.json"), "utf8")));
const out = {json.dumps(CASES)}.map(([price, jeonse, years, g, jg, loan, rate, houses, adjusted, other]) => {{
  const s = {{ price, jeonse, loan, loanRatePct: rate, growthPct: g, years, jeonseGrowthPct: jg, houses, adjusted, metro: true, areaM2: 84, officialRatio: 0.7, other }};
  const r = K.gapInvest(s, R), k = K.gapRisk(s);
  return {{ cashIn: r.cashIn, flows: r.flows, deposit: r.endDeposit, cgt: r.cgt.total, irr: r.annualIrr, lev: r.leverageOnGap,
           risk: [k.breakDropPct, k.jeonseRatioPct, ...k.rows.map(x => x.returnNeed)],
           worst: [[10, 10], [20, 10], [20, 20]].map(([p, j]) => {{ const w = K.gapWorstCase(s, R, p, j); return [w.priceNow, w.returnNeed, w.equityLeft, w.cashIn]; }}) }};
}});
console.log(JSON.stringify(out));
"""
tmp = Path(tempfile.gettempdir()) / "ch06_check.mjs"
tmp.write_text(js, encoding="utf-8")
J = json.loads(subprocess.run(["node", str(tmp)], capture_output=True, text=True, check=True).stdout)
worst = 0.0
for c, e in zip(CASES, J):
    price, jeonse, years, g, jg, loan, rate, houses, adj, other = c
    r = gap_invest(price, jeonse, years, g, jg, loan, rate, houses, adj, other)
    rows, brk, ratio = gap_risk(price, jeonse)
    py = [r["cash_in"], r["deposit"], r["cgt"], sum(r["flows"]), brk, ratio] + [v for _, v in rows]
    en = [e["cashIn"], e["deposit"], e["cgt"], sum(e["flows"]), *e["risk"][:2], *e["risk"][2:]]
    for (p, j), w in zip(((10, 10), (20, 10), (20, 20)), e["worst"]):
        py += list(gap_worst(price, jeonse, loan, p, j, houses, adj)); en += w
    py += r["flows"]; en += e["flows"]
    d = max(abs(a - b) for a, b in zip(py, en))
    di = 0.0 if r["irr"] is None and e["irr"] is None else abs(r["irr"] - e["irr"])
    worst = max(worst, d, di)
    irr_txt = "—" if e["irr"] is None else f"{e['irr']:+.2f}%"
    print(f"{price / 1e6:g}M / jeonse {jeonse / 1e6:g}M, {years} a, precio {g:+g}%, jeonse {jg:+g}%, prést. {loan / 1e6:g}M,"
          f" {houses} viviendas{', designada' if adj else ''}:\n"
          f"  cashIn {e['cashIn'] / 1e6:,.2f}M, suma de flujos {sum(e['flows']) / 1e6:,.2f}M, imp. {e['cgt'] / 1e6:,.2f}M, TIR {irr_txt},\n"
          f"  leverageOnGap {e['lev']:.1f}% -> {len(py)} valores, dif. máx. {max(d, di):.6f}")
print(f"diferencia máxima {worst:.6f} -> {'coincide' if worst < 1e-6 else 'NO COINCIDE'}")
