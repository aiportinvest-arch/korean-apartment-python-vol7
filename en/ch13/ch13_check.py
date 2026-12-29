"""Chapter 13 engine check: (1) compare the ch13_try constants (status counts, statuses, rule
names per screen) with the rule file and screen code, (2) compare ruleNote of common_kr.js with a
Python version, (3) compare flags of engine.js with the Python flags on the same inputs.
Folders: AIPORT_ENGINE (engine) and AIPORT_SITE (site source)."""
import json, os, random, re, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path

ENG, SITE = os.environ.get("AIPORT_ENGINE"), os.environ.get("AIPORT_SITE")
if not ENG or not SITE or not (Path(ENG) / "engine.js").exists() or not (Path(SITE) / "common_kr.js").exists():
    print("No app engine folder, comparison skipped: see the results in out/")
    sys.exit(0)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ch13_try as A
from ch13_try_b import flags as py_flags, value

eng, site = Path(ENG).resolve(), Path(SITE).resolve()
raw = json.loads((eng / "rules_kr.json").read_text(encoding="utf-8"))
V = raw["values"]
cnt = Counter(o.get("status") for o in V.values())
print("status counts:", dict(cnt), "\n  same as the constants:", dict(cnt) == A.COUNTS)
print("statuses of the 7 constants match the file:", all(V[k]["status"] == st for k, (st, _) in A.RULES.items()))
pages = next(p for p in site.rglob("pages_ko") if p.is_dir())
found = {}
for f in sorted(pages.glob("*.html")):
    for m in re.finditer(r'ruleNote\(rulesRaw, \[([^\]]*)\]\)', f.read_text(encoding="utf-8")):
        found[f.stem] = re.findall(r'"(\w+)"', m.group(1))
name = {"purchase": "Purchase", "auction": "Court auction", "pubauction": "Public sale", "gap": "Gap investing",
        "jeonse": "Jeonse/rent", "mortgage": "Loan", "presale": "New-home sale", "redev": "Redevelopment"}
print("rule names per screen match the screen code:", all(found[k] == A.SCREENS[v] for k, v in name.items()), f"({len(found)} screens)")


# the site's Korean status labels and sentence opening, written as escapes
KO = {"struct": "\uc870\ubb38 \uad6c\uc870 \ud655\uc778\u00b7\uc218\uce58 \ub3c4\ucd9c",
      "unsure": "\ud655\uc778 \ud544\uc694(\ubd80\ubd84 \ud655\uc778)", "unknown": "\ud655\uc778 \ud544\uc694(\ubbf8\ud655\uc778)"}
OPEN = "\uacc4\uc0b0\uc5d0 \uc4f4 \uaddc\uce59 \uc911 \ud655\uc778\uc774 \ub35c \ub41c \uac12: "


def rule_note_full(ids):  # apply the rule to the full status and source text of the file
    bad = [V[i] for i in ids if i in V and V[i]["status"] != "confirmed"]
    return "" if not bad else OPEN + " \u00b7 ".join(
        f"{o['source'].split(' \u2014 ')[0].split(':')[0]} ({KO[o['status']]})" for o in bad)


def statuses_in(note):    # status codes in a site sentence, in order
    hits = sorted((i, k) for k, t in KO.items() for i in range(len(note)) if note.startswith(f"({t})", i))
    return [k for _, k in hits]


src = (site / "common_kr.js").read_text(encoding="utf-8").splitlines()
start = next(i for i, l in enumerate(src) if l.startswith("export const statusText"))
end = next(i for i in range(start, len(src)) if src[i] == "}")
fn = "\n".join(src[start:end + 1])                                    # statusText and the ruleNote function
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
bad_short = sum(statuses_in(J["notes"][k]) != [A.RULES[i][0] for i in v if i in A.RULES and A.RULES[i][0] != "confirmed"]
                for k, v in enumerate(A.SCREENS.values()))
bad_flag = sum(a != py_flags(FT["rules"], c) for a, c in zip(J["flags"], ctxs))
fired = Counter(i for a in J["flags"] for i in a)
print(f"ruleNote: {len(ids_sets)} sets of rule names, mismatches: {bad_note}\n  ({len(A.SCREENS)} screens rechecked with the constants, mismatches: {bad_short})")
print(f"flags: {len(ctxs)} inputs x {len(FT['rules'])} warning rules, mismatches: {bad_flag}")
print("  most frequent:", fired.most_common(3), "\n  never fired:", [r["id"] for r in FT["rules"] if r["id"] not in fired])
print("  warnings when presale.shortfall = 0:", py_flags(FT["rules"], {"presale": {"shortfall": 0}}))
