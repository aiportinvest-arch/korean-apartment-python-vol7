// Comprobación del capítulo 2 (node): recortar del archivo los cuerpos de las funciones del módulo común common_kr.js y ejecutarlos tal cual.
// (Tiene un import que solo sirve en el navegador, así que no se carga como módulo.) Uso: node ch02_js.mjs <common_kr.js> <kr.js> <rules_kr.json> <kr_rone.json>
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const [commonPath, krPath, rulesPath, ronePath] = process.argv.slice(2);
const src = readFileSync(commonPath, "utf8").split("\n");
const want = ["SIDO", "regionIdByFull", "sidoRegions", "unsoldOf", "unsoldNational", "series", "lastValue", "yoy", "defaultsFor"];
const chunks = [];
for (const name of want) {   // desde la línea "export function name(" o "export const name =" hasta el siguiente export o línea de comentario
  const i = src.findIndex(l => l.startsWith(`export function ${name}(`) || l.startsWith(`export const ${name} =`));
  let j = i + 1; while (j < src.length && !/^(export |\/\/)/.test(src[j])) j++;
  chunks.push(src.slice(i, j).join("\n").replace(/^export /, ""));
}
const F = new Function(chunks.join("\n") + `\nreturn { ${want.join(", ")} };`)();
const K = await import(pathToFileURL(krPath).href);
const { loadRules } = await import(pathToFileURL(krPath.replace(/kr\.js$/, "rules.js")).href);
const R = loadRules(JSON.parse(readFileSync(rulesPath, "utf8")));
const rone = JSON.parse(readFileSync(ronePath, "utf8"));
const out = { regions: {}, sido: {} };
for (const id of ["500001", "500008", "500009", "500011"]) {
  const s = F.series(rone, "sale_index", id), l = F.lastValue(s), back = s.values[l.i - 36];
  out.regions[id] = { yoy: F.yoy(s), g3: back ? (Math.pow(l.v / back, 1 / 3) - 1) * 100 : null, d: F.defaultsFor(rone, id, R, K.isRegulated) };
}
for (const r of F.sidoRegions(rone)) out.sido[r.label] = { yoy: F.yoy(F.series(rone, "sale_index", r.id)), unsold: F.unsoldOf(rone, r.label)?.v ?? null };
out.national = F.unsoldNational(rone);
out.lines = chunks.map(c => c.split("\n").length).reduce((a, b) => a + b, 0);
console.log(JSON.stringify(out));
