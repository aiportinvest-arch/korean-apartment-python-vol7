# ch19_check.py: ejecuta las dos pruebas detrás de la frase de "verificación" de la pantalla de método: casos
# hechos a mano (test_kr.js) y una implementación independiente (dump_cases_kr.js -> cross_check_kr.py). La
# carpeta del motor viene de AIPORT_ENGINE. Los scripts escriben a su lado, así que corren en una copia temporal.
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "test_kr.js").exists():
    print("Sin carpeta del motor de la aplicación; se omite la comparación: vea los resultados en out/"); sys.exit(0)
NEED = ["engine.js", "tax_us.js", "rules_us.json", "kr.js", "tax_kr.js", "rules.js", "rules_kr.json", "flags_kr.json", "test_kr.js", "dump_cases_kr.js", "cross_check_kr.py"]
run = lambda cmd, cwd: subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")

with tempfile.TemporaryDirectory() as td:
    for f in NEED: shutil.copy2(Path(ENG) / f, Path(td) / f)
    (Path(td) / "package.json").write_text('{"type": "module"}', encoding="utf-8")   # leer .js como módulos ES
    t = run(["node", "test_kr.js"], td)
    res = json.loads((Path(td) / "tests_result_kr.json").read_text(encoding="utf-8"))
    d = run(["node", "dump_cases_kr.js"], td)
    cases = json.loads((Path(td) / "cases_kr.json").read_text(encoding="utf-8"))
    c = run([sys.executable, "-I", "cross_check_kr.py"], td)
    cc = json.loads((Path(td) / "cross_check_kr_result.json").read_text(encoding="utf-8"))
    first = (Path(td) / "cases_kr.json").read_text(encoding="utf-8")
    run(["node", "dump_cases_kr.js"], td)                       # generar otra vez: ¿mismos casos (semilla fija)?
    same = first == (Path(td) / "cases_kr.json").read_text(encoding="utf-8")
    src = (Path(td) / "test_kr.js").read_text(encoding="utf-8")

print("1) casos hechos a mano, test_kr.js (código de salida %d)" % t.returncode)
print("   " + t.stdout.strip().splitlines()[-1])
# etiquetas del campo de base en test_kr.js: revisión independiente, a mano, definición, monotonía
REVIEW, HAND, SIMPLE = "\uB3C5\uB9BD \uAC80\uC218", "\uC190\uACC4\uC0B0", ("\uC815\uC758", "\uB2E8\uC870")
basis = {}
for r in res["results"]:
    b = r.get("ref") or ""
    key = "revisión independiente" if REVIEW in b else "cálculo a mano" if HAND in b else "definición o monotonía" if b in SIMPLE else "ley y otros"
    basis[key] = basis.get(key, 0) + 1
print("   casos según la base declarada:")
for k, v in sorted(basis.items(), key=lambda x: -x[1]):
    print(f"     {k}: {v}")
fail = [r["name"] for r in res["results"] if not r["ok"]]
print(f"   casos fallidos: {len(fail)}")

print("\n2) implementación independiente (códigos: dump %d, cross %d)" % (d.returncode, c.returncode))
print("   " + c.stdout.strip().splitlines()[0])
fields = sorted({k for x in cases for k in x["out"]})
print(f"   {len(cases)} casos, {cc['checks'] // len(cases)} comparaciones cada uno\n   grupos comparados: {', '.join(fields)}")
print(f"   fallos {cc['failed']} · casos regenerados: {'idénticos (semilla fija)' if same else 'distintos'}")

print("\n3) datos que las pruebas no introducen")
for key in ("delayYears", "interestAtEnd", "temporary2", "spouseAccountYears"):
    print(f"   apariciones de '{key}' en test_kr.js: {src.count(key)}")
