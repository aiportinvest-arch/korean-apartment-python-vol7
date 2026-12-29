"""Chapter 14 check: the start screen's one-year national index range (90% band), computed
(1) by the Python resampling of ch14_try.py and (2) by the site's terminal.js loaded with node.
AIPORT_SITE = site folder (holds assets/). Without it, print a notice and stop."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch14_try import resample_paths, quant, sp, heat_bg

site = os.environ.get("AIPORT_SITE")
if not site or not (Path(site) / "assets" / "terminal.js").exists():
    print("No app engine folder, comparison skipped: see the results in out/"); sys.exit(0)
A = Path(site) / "assets"
rone = json.loads((A / "data" / "kr_rone.json").read_text(encoding="utf-8"))
t = rone["tables"]["sale_index"]
key = next(k for k in t["series"] if k.split("|")[0] == "500001")      # nationwide
vals = t["series"][key]
hist = [v for v in vals if v is not None]
py_paths = resample_paths(vals, 12, 500, 5)
py_q = [quant([p[i] for p in py_paths], .05) for i in range(13)], [quant([p[i] for p in py_paths], .95) for i in range(13)]
print(f"national sale index {t['months'][0]}-{t['months'][-1]}: {len(hist)} values\n  last {hist[-1]}")
print(f"Python: after 12 months 5% {py_q[0][-1]:.4f}  95% {py_q[1][-1]:.4f}\n  screen text {py_q[0][-1]:.1f}~{py_q[1][-1]:.1f}")

js = """
globalThis.document = { documentElement: { lang: "ko" } };
const T = await import(process.argv[2]);
const v = JSON.parse(process.argv[3]);
const P = T.resamplePaths(v, 12, 500, 5);
const F = T.fan(v.filter(x => x != null), P, {});
console.log(JSON.stringify({ q: F.q, sp: [T.sp(3.774, 2), T.sp(-0.004, 2), T.sp(0, 2)],
  bg: [0.82, 0.30, 0.0, -0.29, -0.61].map(x => T.heatBg(x, .6)) }));
"""
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "c14.mjs"; f.write_text(js, encoding="utf-8")
    r = subprocess.run(["node", str(f), (A / "terminal.js").as_uri(), json.dumps(vals)], capture_output=True, text=True, encoding="utf-8")
if r.returncode:
    print("node failed:", r.stderr.strip()[:300]); sys.exit(0)
J = json.loads(r.stdout)
print(f"terminal.js: after 12 months 5·25·50·75·95% =\n  {[round(x, 4) for x in J['q']]}")
d5, d95 = abs(J["q"][0] - py_q[0][-1]), abs(J["q"][4] - py_q[1][-1])
print(f"difference: 5% {d5:.2e}, 95% {d95:.2e} → {'match' if max(d5, d95) < 1e-9 else 'MISMATCH'}")
print("sp     Python     ", [sp(3.774, 2), sp(-0.004, 2), sp(0.0, 2)], "\n       terminal.js", J["sp"])
py_bg = [heat_bg(x, .6) for x in (0.82, 0.30, 0.0, -0.29, -0.61)]
js_bg = [b.replace("color-mix(in srgb, var(--", "").replace(") ", " ").replace(", var(--card))", "") for b in J["bg"]]
print("heatBg Python     ", py_bg, "\n       terminal.js", js_bg, "→", "match" if py_bg == js_bg else "MISMATCH")
