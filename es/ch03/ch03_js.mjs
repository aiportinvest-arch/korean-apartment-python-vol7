// Comprobación cruzada del capítulo 3 (node): cargar tal cual los archivos del motor kr.js y rules.js y repetir el cálculo del límite de
// la pantalla de préstamo (mortgage.html:51-57) y la de compra (purchase.html:86-90). Uso: node ch03_js.mjs <engine dir>
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { join } from "node:path";
const eng = process.argv[2];
const K = await import(pathToFileURL(join(eng, "kr.js")).href);
const { loadRules } = await import(pathToFileURL(join(eng, "rules.js")).href);
const raw = JSON.parse(readFileSync(join(eng, "rules_kr.json"), "utf8"));
const R = loadRules(raw);
const cases = JSON.parse(process.argv[3]);
const out = [];
for (const c of cases) {
  const { price, income, ex = 0, L, r, n = 30, own = 0, after = 1, metro = true, reg = true, disp = false, screen = "mortgage" } = c;
  const houses = screen === "purchase" ? after - 1 : own;            // la pantalla de compra pasa 'viviendas tras comprar - 1'
  const ml = K.maxLoan({ price, regulated: reg, metro, firstTime: false, houses, disposeCondition: disp }, R);
  const stress = metro && reg ? R.stressRatePct.metroRegulated : R.stressRatePct.other;
  const g = screen === "purchase" ? 12 : undefined;
  const d = K.dsr({ income, existingAnnual: ex, L, ratePct: r, years: n, kind: "annuity", stressPct: stress, graceMonths: g });
  const dm = K.maxLoanByDsr({ income, existingAnnual: ex, ratePct: r, years: n, stressPct: stress, limitPct: R.dsrLimitPct.bank, kind: "annuity", graceMonths: g });
  const maxAll = screen === "purchase" ? Math.min(ml.max, dm || Infinity) : Math.min(ml.max, dm);
  out.push({ name: c.name, ltvPct: ml.ltvPct, byLtv: ml.byLtv, cap: ml.cap === Infinity ? null : ml.cap, mlMax: ml.max, stress, ratio: d.ratio, dsrMax: dm, maxAll: maxAll === Infinity ? null : maxAll });
}
console.log(JSON.stringify({ checked: raw.checked, out }));
