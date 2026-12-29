# ch19_check.py: runs the two checks behind the "verification" line of the method screen: hand-worked cases
# (test_kr.js) and an independent implementation (dump_cases_kr.js -> cross_check_kr.py). The engine folder
# comes from AIPORT_ENGINE. The scripts write result files beside themselves, so they run in a temporary copy.
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "test_kr.js").exists():
    print("No app engine folder, comparison skipped: see the results in out/"); sys.exit(0)
NEED = ["engine.js", "tax_us.js", "rules_us.json", "kr.js", "tax_kr.js", "rules.js", "rules_kr.json", "flags_kr.json", "test_kr.js", "dump_cases_kr.js", "cross_check_kr.py"]
run = lambda cmd, cwd: subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")

with tempfile.TemporaryDirectory() as td:
    for f in NEED: shutil.copy2(Path(ENG) / f, Path(td) / f)
    (Path(td) / "package.json").write_text('{"type": "module"}', encoding="utf-8")   # read .js as ES modules
    t = run(["node", "test_kr.js"], td)
    res = json.loads((Path(td) / "tests_result_kr.json").read_text(encoding="utf-8"))
    d = run(["node", "dump_cases_kr.js"], td)
    cases = json.loads((Path(td) / "cases_kr.json").read_text(encoding="utf-8"))
    c = run([sys.executable, "-I", "cross_check_kr.py"], td)
    cc = json.loads((Path(td) / "cross_check_kr_result.json").read_text(encoding="utf-8"))
    first = (Path(td) / "cases_kr.json").read_text(encoding="utf-8")
    run(["node", "dump_cases_kr.js"], td)                       # generate again: same cases (fixed seed)?
    same = first == (Path(td) / "cases_kr.json").read_text(encoding="utf-8")
    src = (Path(td) / "test_kr.js").read_text(encoding="utf-8")

print("1) hand-worked cases, test_kr.js (exit code %d)" % t.returncode)
print("   " + t.stdout.strip().splitlines()[-1])
# labels of the basis field in test_kr.js: "independent review", "by hand", "definition", "monotonic"
REVIEW, HAND, SIMPLE = "\uB3C5\uB9BD \uAC80\uC218", "\uC190\uACC4\uC0B0", ("\uC815\uC758", "\uB2E8\uC870")
basis = {}
for r in res["results"]:
    b = r.get("ref") or ""
    key = "independent review" if REVIEW in b else "by hand" if HAND in b else "definition or monotonic" if b in SIMPLE else "statute and other"
    basis[key] = basis.get(key, 0) + 1
print("   cases by stated basis:")
for k, v in sorted(basis.items(), key=lambda x: -x[1]):
    print(f"     {k}: {v}")
fail = [r["name"] for r in res["results"] if not r["ok"]]
print(f"   failed cases: {len(fail)}")

print("\n2) independent implementation (exit codes: dump %d, cross %d)" % (d.returncode, c.returncode))
print("   " + c.stdout.strip().splitlines()[0])
fields = sorted({k for x in cases for k in x["out"]})
print(f"   {len(cases)} cases, {cc['checks'] // len(cases)} comparisons each\n   result groups compared: {', '.join(fields)}")
print(f"   failed {cc['failed']} · regenerated cases: {'identical (fixed seed)' if same else 'different'}")

print("\n3) inputs the tests do not feed in")
for key in ("delayYears", "interestAtEnd", "temporary2", "spouseAccountYears"):
    print(f"   occurrences of '{key}' in test_kr.js: {src.count(key)}")
