"""Chapter 3 cross-check: feed the same inputs to the engine (node, ch03_js.mjs) and to ch03_try.py, next to the screen values.
AIPORT_ENGINE = engine folder (kr.js, engine.js, rules.js, rules_kr.json)."""
import json, os, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch03_try as T
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
eng = os.environ.get("AIPORT_ENGINE")
if not eng or not (Path(eng) / "kr.js").exists():
    print("app engine folder not found, cross-check skipped: see the saved result in out/"); sys.exit(0)
E = 100_000_000
BASE = dict(price=8 * E, income=9000e4, L=4 * E, r=4.88)
CASES = [  # (name, inputs, max loan and DSR read from the screen)
    ("Loan defaults", {}, "KRW 320M, 38.7%"),
    ("Price KRW 2,000M", {"price": 20 * E}, "KRW 400M, 38.7%"),
    ("Income KRW 50M", {"income": 5000e4}, "KRW 229.75M, 69.6%"),
    ("One home, no sale pledge", {"own": 1}, "KRW 0, 38.7%"),
    ("Old debt KRW 40M a year", {"ex": 4000e4}, "KRW 0, 83.1%"),
    ("Not metro, not restricted", {"metro": False, "reg": False}, "KRW 480.62M, 33.3%"),
    ("Purchase defaults (Seoul)", {"screen": "purchase", "price": 1086e6, "L": 434e6}, "limit KRW 413.56M, 42.0%"),
    ("Purchase, old debt KRW 40M", {"screen": "purchase", "price": 1086e6, "L": 434e6, "ex": 4000e4}, "no over-limit line, 86.4%"),
]
arg = json.dumps([dict(BASE, name=n, **kw) for n, kw, _ in CASES])
js = json.loads(subprocess.run(["node", str(Path(__file__).with_name("ch03_js.mjs")), eng, arg],
                               capture_output=True, text=True, encoding="utf-8", check=True).stdout)
print(f"rules_kr.json checked on {js['checked']}")
print("| Case | Engine max loan | Python | Engine DSR | DSR 40% limit | Screen |")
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
print(f"\nCases where engine and Python differ by more than KRW 2: {bad}")
print("Purchase screen: when the DSR limit is KRW 0, 'dsrMax || Infinity' leaves the LTV limit of"
      f" {T.won(js['out'][-1]['maxAll'])} in place (the loan screen shows KRW 0).")
