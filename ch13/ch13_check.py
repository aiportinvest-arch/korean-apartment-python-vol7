"""13장 엔진 대조: (1) ch13_try 의 상수(상태 수·상태·화면별 규칙 이름)를 규칙 파일·화면 코드와 맞춰 보고,
(2) common_kr.js 의 ruleNote 와 파이썬 rule_note, (3) engine.js 의 flags 와 파이썬 flags 를 같은 입력으로 비교한다.
엔진 폴더는 AIPORT_ENGINE, 사이트 원본 폴더는 AIPORT_SITE."""
import json, os, random, re, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

ENG, SITE = os.environ.get("AIPORT_ENGINE"), os.environ.get("AIPORT_SITE")
if not ENG or not SITE or not (Path(ENG) / "engine.js").exists() or not (Path(SITE) / "common_kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라")
    sys.exit(0)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch13_try as A
from ch13_try_b import flags as py_flags, value

eng, site = Path(ENG).resolve(), Path(SITE).resolve()
raw = json.loads((eng / "rules_kr.json").read_text(encoding="utf-8"))
V = raw["values"]
cnt = Counter(o.get("status") for o in V.values())
print("상태 수:", dict(cnt), "| 상수와 같음:", dict(cnt) == A.COUNTS)
print("상수 7개의 상태가 파일과 같음:", all(V[k]["status"] == st for k, (st, _) in A.RULES.items()))
pages = next(p for p in site.rglob("pages_ko") if p.is_dir())
found = {}
for f in sorted(pages.glob("*.html")):
    for m in re.finditer(r'ruleNote\(rulesRaw, \[([^\]]*)\]\)', f.read_text(encoding="utf-8")):
        found[f.stem] = re.findall(r'"(\w+)"', m.group(1))
name = {"purchase": "매매", "auction": "경매", "pubauction": "공매", "gap": "갭투자", "jeonse": "전월세",
        "mortgage": "대출", "presale": "청약", "redev": "재건축"}
print("화면별 규칙 이름이 화면 코드와 같음:", all(found[k] == A.SCREENS[v] for k, v in name.items()), f"({len(found)}개 화면)")


def rule_note_full(ids):  # 상수 대신 파일의 상태·출처 전체로 같은 규칙을 적용
    bad = [V[i] for i in ids if i in V and V[i]["status"] != "confirmed"]
    return "" if not bad else "계산에 쓴 규칙 중 확인이 덜 된 값: " + " · ".join(
        f"{o['source'].split(' — ')[0].split(':')[0]} ({A.STATUS_TEXT[o['status']]})" for o in bad)


src = (site / "common_kr.js").read_text(encoding="utf-8").splitlines()
start = next(i for i, l in enumerate(src) if l.startswith("export const statusText"))
end = next(i for i in range(start, len(src)) if src[i] == "}")
fn = "\n".join(src[start:end + 1])                                    # statusText 와 ruleNote 함수 본문
FT = json.loads((eng / "flags_kr.json").read_text(encoding="utf-8"))
random.seed(13)
ids_sets = list(A.SCREENS.values()) + [random.sample(sorted(V), 4) for _ in range(200)]
paths = sorted({p for r in FT["rules"] for a, _, b in r["when"] for p in (a, b) if isinstance(p, str)})
pick = lambda: random.choice([None, 0, -1.5, 0.0, 40, 40.5, 80, 79.9, 3e8, -2e8, float("nan")])
ctxs = []
for _ in range(500):
    c = {}
    for p in paths:
        head, key = p.split(".")
        c.setdefault(head, {})[key] = random.choice([True, False]) if key == "forbidden" else pick()
    ctxs.append(c)

with tempfile.TemporaryDirectory() as td:
    js = fn + f"""
import * as E from "{eng.as_uri()}/engine.js";
import {{ readFileSync }} from "node:fs";
const rulesRaw = JSON.parse(readFileSync(new URL("{eng.as_uri()}/rules_kr.json")));
const FT = JSON.parse(readFileSync(new URL("{eng.as_uri()}/flags_kr.json")));
const C = JSON.parse(readFileSync(process.argv[2], "utf8"), (k, v) => v === "NaN" ? NaN : v);
console.log(JSON.stringify({{ notes: C.ids.map(i => ruleNote(rulesRaw, i)), flags: C.ctx.map(c => E.flags(FT, c).map(f => f.id)) }}));"""
    (Path(td) / "c.mjs").write_text(js, encoding="utf-8")
    payload = json.dumps({"ids": ids_sets, "ctx": ctxs}).replace("NaN", '"NaN"')
    (Path(td) / "c.json").write_text(payload, encoding="utf-8")
    r = subprocess.run(["node", str(Path(td) / "c.mjs"), str(Path(td) / "c.json")], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        print(r.stderr)
        sys.exit(1)
    J = json.loads(r.stdout)

bad_note = sum(a != rule_note_full(i) for a, i in zip(J["notes"], ids_sets))
bad_short = sum(J["notes"][k] != A.rule_note(v) for k, v in enumerate(A.SCREENS.values()))
bad_flag = sum(a != py_flags(FT["rules"], c) for a, c in zip(J["flags"], ctxs))
fired = Counter(i for a in J["flags"] for i in a)
print(f"ruleNote: 규칙 이름 묶음 {len(ids_sets)}개, 불일치 {bad_note}개 (화면 {len(A.SCREENS)}개를 상수 버전으로 다시 비교: 불일치 {bad_short}개)")
print(f"flags: 입력 {len(ctxs)}개 x 경고 규칙 {len(FT['rules'])}개, 결과 목록 불일치 {bad_flag}개")
print("  가장 자주 뜬 경고:", fired.most_common(3), "| 한 번도 안 뜬 경고:", [r["id"] for r in FT["rules"] if r["id"] not in fired])
print("  presale.shortfall = 0 일 때 경고:", py_flags(FT["rules"], {"presale": {"shortfall": 0}}))
