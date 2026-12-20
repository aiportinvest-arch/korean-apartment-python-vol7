"""14장 대조: 시작 화면 패널 2 의 '1년 뒤 전국 지수 범위(90% 띠)'를
(1) ch14_try.py 의 파이썬 재표본으로, (2) 사이트의 terminal.js 를 node 로 직접 불러 계산해 비교한다.
AIPORT_SITE = 사이트 폴더(assets/ 가 있는 곳). 없으면 안내만 찍고 끝낸다."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ch14_try import resample_paths, quant, sp, heat_bg

site = os.environ.get("AIPORT_SITE")
if not site or not (Path(site) / "assets" / "terminal.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
A = Path(site) / "assets"
rone = json.loads((A / "data" / "kr_rone.json").read_text(encoding="utf-8"))
t = rone["tables"]["sale_index"]
key = next(k for k in t["series"] if k.split("|")[0] == "500001")      # 전국
vals = t["series"][key]
hist = [v for v in vals if v is not None]
py_paths = resample_paths(vals, 12, 500, 5)
py_q = [quant([p[i] for p in py_paths], .05) for i in range(13)], [quant([p[i] for p in py_paths], .95) for i in range(13)]
print(f"전국 매매가격지수 {t['months'][0]}~{t['months'][-1]} {len(hist)}개, 마지막 {hist[-1]}")
print(f"파이썬: 12개월 뒤 5% {py_q[0][-1]:.4f}  95% {py_q[1][-1]:.4f}  → 화면 글자 {py_q[0][-1]:.1f}~{py_q[1][-1]:.1f}")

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
    print("node 실행 실패:", r.stderr.strip()[:300]); sys.exit(0)
J = json.loads(r.stdout)
print(f"terminal.js: 12개월 뒤 5·25·50·75·95% = {[round(x, 4) for x in J['q']]}")
d5, d95 = abs(J["q"][0] - py_q[0][-1]), abs(J["q"][4] - py_q[1][-1])
print(f"차이: 5% {d5:.2e}, 95% {d95:.2e} → {'일치' if max(d5, d95) < 1e-9 else '불일치'}")
print("sp   파이썬", [sp(3.774, 2), sp(-0.004, 2), sp(0.0, 2)], " terminal.js", J["sp"])
py_bg = [heat_bg(x, .6) for x in (0.82, 0.30, 0.0, -0.29, -0.61)]
js_bg = [b.replace("color-mix(in srgb, var(--", "").replace(") ", " ").replace(", var(--card))", "") for b in J["bg"]]
print("heatBg 파이썬", py_bg, "\n       terminal.js", js_bg, "→", "일치" if py_bg == js_bg else "불일치")
