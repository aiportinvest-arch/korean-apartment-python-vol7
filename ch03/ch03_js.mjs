// 3장 대조(node): 계산 엔진 kr.js·rules.js 를 그대로 불러와 대출 화면(mortgage.html:51-57)과
// 매매 화면(purchase.html:86-90)의 한도 계산을 같은 입력으로 되풀이한다. 사용: node ch03_js.mjs <엔진 폴더>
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
  const houses = screen === "purchase" ? after - 1 : own;            // 매매 화면은 '취득 후 보유 주택 수 - 1'을 넘긴다
  const ml = K.maxLoan({ price, regulated: reg, metro, firstTime: false, houses, disposeCondition: disp }, R);
  const stress = metro && reg ? R.stressRatePct.metroRegulated : R.stressRatePct.other;
  const g = screen === "purchase" ? 12 : undefined;
  const d = K.dsr({ income, existingAnnual: ex, L, ratePct: r, years: n, kind: "annuity", stressPct: stress, graceMonths: g });
  const dm = K.maxLoanByDsr({ income, existingAnnual: ex, ratePct: r, years: n, stressPct: stress, limitPct: R.dsrLimitPct.bank, kind: "annuity", graceMonths: g });
  const maxAll = screen === "purchase" ? Math.min(ml.max, dm || Infinity) : Math.min(ml.max, dm);
  out.push({ name: c.name, ltvPct: ml.ltvPct, byLtv: ml.byLtv, cap: ml.cap === Infinity ? null : ml.cap, mlMax: ml.max, stress, ratio: d.ratio, dsrMax: dm, maxAll: maxAll === Infinity ? null : maxAll });
}
console.log(JSON.stringify({ checked: raw.checked, out }));
