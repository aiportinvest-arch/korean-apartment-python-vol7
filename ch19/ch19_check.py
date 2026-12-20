# ch19_check.py — 방법 화면의 '검증' 두 갈래를 직접 돌린다: 손계산 대조(test_kr.js)와 독립 구현 대조(dump_cases_kr.js → cross_check_kr.py).
# 엔진 폴더는 환경 변수 AIPORT_ENGINE 으로 받는다. 두 스크립트는 자기 폴더에 결과 파일을 쓰므로 임시 폴더에 복사해서 돌린다.
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.stdout.reconfigure(encoding="utf-8")
ENG = os.environ.get("AIPORT_ENGINE")
if not ENG or not (Path(ENG) / "test_kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
NEED = ["engine.js", "tax_us.js", "rules_us.json", "kr.js", "tax_kr.js", "rules.js", "rules_kr.json", "flags_kr.json", "test_kr.js", "dump_cases_kr.js", "cross_check_kr.py"]
run = lambda cmd, cwd: subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8")

with tempfile.TemporaryDirectory() as td:
    for f in NEED: shutil.copy2(Path(ENG) / f, Path(td) / f)
    (Path(td) / "package.json").write_text('{"type": "module"}', encoding="utf-8")   # .js 를 ES 모듈로 읽게 한다
    t = run(["node", "test_kr.js"], td)
    res = json.loads((Path(td) / "tests_result_kr.json").read_text(encoding="utf-8"))
    d = run(["node", "dump_cases_kr.js"], td)
    cases = json.loads((Path(td) / "cases_kr.json").read_text(encoding="utf-8"))
    c = run([sys.executable, "-I", "cross_check_kr.py"], td)
    cc = json.loads((Path(td) / "cross_check_kr_result.json").read_text(encoding="utf-8"))
    first = (Path(td) / "cases_kr.json").read_text(encoding="utf-8")
    run(["node", "dump_cases_kr.js"], td)                       # 한 번 더 만들어 같은 사례인지(고정 시드) 본다
    same = first == (Path(td) / "cases_kr.json").read_text(encoding="utf-8")
    src = (Path(td) / "test_kr.js").read_text(encoding="utf-8")

print("1) 손계산 대조 test_kr.js (종료 코드 %d)" % t.returncode)
print("   " + t.stdout.strip().splitlines()[-1])
basis = {}
for r in res["results"]:
    b = r.get("ref") or ""
    key = "독립 검수" if "독립 검수" in b else "손계산" if "손계산" in b else "정의·단조" if b in ("정의", "단조") else "조문·기타"
    basis[key] = basis.get(key, 0) + 1
print("   근거 표시별 개수: " + ", ".join(f"{k} {v}" for k, v in sorted(basis.items(), key=lambda x: -x[1])))
fail = [r["name"] for r in res["results"] if not r["ok"]]
print(f"   실패한 시험 {len(fail)}개" + (": " + ", ".join(fail) if fail else ""))

print("\n2) 독립 구현 대조 (종료 코드 dump %d, cross %d)" % (d.returncode, c.returncode))
print("   " + c.stdout.strip().splitlines()[0])
fields = sorted({k for x in cases for k in x["out"]})
print(f"   사례 {len(cases)}개, 사례당 비교 {cc['checks'] // len(cases)}개 · 비교한 결과 묶음: {', '.join(fields)}")
print(f"   실패 {cc['failed']}개 · 사례를 다시 만들면 {'같은 사례(고정 시드)' if same else '다른 사례'}")

print("\n3) 시험이 넣지 않는 입력")
for key in ("delayYears", "interestAtEnd", "temporary2", "spouseAccountYears"):
    print(f"   test_kr.js 에 '{key}' 가 나오는 횟수: {src.count(key)}")
