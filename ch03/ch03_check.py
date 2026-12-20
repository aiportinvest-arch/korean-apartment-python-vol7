"""3장 대조: 계산 엔진(node, ch03_js.mjs)과 ch03_try.py 의 다시 쓴 함수에 같은 입력을 넣고, 화면에서 읽은 값과 나란히 놓는다.
AIPORT_ENGINE = 계산 엔진 폴더(kr.js·engine.js·rules.js·rules_kr.json)."""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch03_try as T
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("앱 엔진 폴더가 없어 대조를 건너뜀: out/ 의 결과를 보라"); sys.exit(0)
E = 100_000_000
BASE = dict(price=8 * E, income=9000e4, L=4 * E, r=4.88)
CASES = [  # (이름, 입력, 화면에서 읽은 최대 대출·DSR)
    ("대출 기본값", {}, "3억 2,000만원 · 38.7%"),
    ("시세 20억", {"price": 20 * E}, "4억원 · 38.7%"),
    ("연소득 5,000만", {"income": 5000e4}, "2억 2,975만원 · 69.6%"),
    ("1주택(처분 조건 없음)", {"own": 1}, "0원 · 38.7%"),
    ("기존 대출 연 4,000만", {"ex": 4000e4}, "0원 · 83.1%"),
    ("수도권·규제 해제", {"metro": False, "reg": False}, "4억 8,062만원 · 33.3%"),
    ("매매 기본값(서울)", {"screen": "purchase", "price": 1086e6, "L": 434e6}, "한도 4억 1,356만원 · 42.0%"),
    ("매매, 기존 대출 연 4,000만", {"screen": "purchase", "price": 1086e6, "L": 434e6, "ex": 4000e4}, "한도 넘침 문구 없음 · 86.4%"),
]
arg = json.dumps([dict(BASE, name=n, **kw) for n, kw, _ in CASES])
js = json.loads(subprocess.run(["node", str(Path(__file__).with_name("ch03_js.mjs")), eng, arg],
                               capture_output=True, text=True, encoding="utf-8", check=True).stdout)
print(f"rules_kr.json 조사 기준일 {js['checked']}")
print("| 경우 | 엔진 최대 대출 | 파이썬 | 엔진 DSR | DSR 40% 한도 | 화면 |")
print("|---|---:|---:|---:|---:|---|")
bad = 0
for (name, kw, scr), j in zip(CASES, js["out"]):
    a = dict(BASE, **kw); pur = a.pop("screen", None) == "purchase"
    ml = T.max_loan(a["price"], a.get("reg", True), a.get("metro", True), houses=a.get("own", 0))
    st = T.STRESS["metroRegulated"] if a.get("metro", True) and a.get("reg", True) else T.STRESS["other"]
    dm = T.max_loan_by_dsr(a["income"], a["r"], 30, st, a.get("ex", 0))
    m = min(ml["max"], dm or (float("inf") if pur else 0))
    d = T.dsr(a["income"], a["L"], a["r"], 30, st, a.get("ex", 0))[1]
    ok = abs(j["maxAll"] - m) < 2 and abs(j["ratio"] - d) < 1e-6
    bad += not ok
    print(f"| {name} | {T.won(j['maxAll'])} | {T.won(m)} | {j['ratio']:.1f}% | {T.won(j['dsrMax'])} | {scr} |")
print(f"\n엔진과 파이썬이 2원 넘게 다른 경우: {bad}건")
print("매매 화면은 DSR 한도가 0원이면 'dsrMax || Infinity' 때문에 LTV 한도"
      f" {T.won(js['out'][-1]['maxAll'])}원이 그대로 남는다(대출 화면은 0원).")
