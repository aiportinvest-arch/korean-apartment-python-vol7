# ch13_try_b.py - the warning-table evaluator flags(), with 0 counted as a value or not
# The 5 rule conditions are copied from flags_kr.json. Case values are assumptions.
import math
import sys

sys.stdout.reconfigure(encoding="utf-8")

RULES = [
    {"id": "dsr_over", "when": [["dsr.ratio", ">", 40]]},
    {"id": "purchase_below_deposit", "when": [["purchase.depositBeat", "<", 0]]},
    {"id": "jeonse_conv_over_cap", "when": [["conv.implied", ">", "conv.cap"]]},
    {"id": "presale_shortfall", "when": [["presale.shortfall", ">=", 0]]},
    {"id": "redev_negative", "when": [["redev.worstNet", "<", 0]]},
]
CMP = {"<": lambda a, b: a < b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
       ">=": lambda a, b: a >= b, "==": lambda a, b: a == b, "!=": lambda a, b: a != b}


def ok(v):  # engine.js ok(): only null/undefined/NaN are missing
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def truthy(v):  # rejected: JavaScript truthiness (0 is false)
    return bool(v) and ok(v)


def get(ctx, path):
    o = ctx
    for k in path.split("."):
        o = o.get(k) if isinstance(o, dict) else None
    return o


def value(ctx, op):
    if isinstance(op, (int, float, bool)):
        return op
    if isinstance(op, str):
        return get(ctx, op)
    if "sub" in op:
        a, b = value(ctx, op["sub"][0]), value(ctx, op["sub"][1])
        return (a - b) * op.get("mul", 1) if ok(a) and ok(b) else None
    v = get(ctx, op["path"])
    return v * op.get("mul", 1) if ok(v) else None


def flags(rules, ctx, has=ok):
    out = []
    for r in rules:
        if all(has(x := value(ctx, a)) and ok(y := value(ctx, b)) and CMP[o](x, y) for a, o, b in r["when"]):
            out.append(r["id"])
    return out


CASES = {
    "purchase: DSR 42%, -7.56 pp vs deposit": {"dsr": {"ratio": 42.0}, "purchase": {"depositBeat": -7.56}},
    "purchase: DSR exactly 40%": {"dsr": {"ratio": 40.0}, "purchase": {"depositBeat": 1.2}},
    "jeonse: implied 6.5% > cap 4.5%": {"conv": {"implied": 6.5, "cap": 4.5}},
    "jeonse: cap missing": {"conv": {"implied": 6.5, "cap": None}},
    "new home: short from month 0": {"presale": {"shortfall": 0}},
    "new home: short from month 7": {"presale": {"shortfall": 7}},
    "new home: never short (None)": {"presale": {"shortfall": None}},
    "redev: worst net -KRW 283.29M": {"redev": {"worstNet": -283290000}},
    "redev: worst net 0": {"redev": {"worstNet": 0}},
    "calculation failed (NaN)": {"dsr": {"ratio": float("nan")}},
}

if __name__ == "__main__":
    print("case\n    with ok() | with truthiness")
    for name, ctx in CASES.items():
        a, b = flags(RULES, ctx), flags(RULES, ctx, truthy)
        mark = "" if a == b else "  <- differs"
        print(f"{name}\n    {a} | {b}{mark}")
    print("\n{sub} and {path} operands:")
    ctx = {"loan": {"amount": 5e8, "max": 4.1356e8}}
    print("  excess (KRW 10,000 units) =", value(ctx, {"sub": ["loan.amount", "loan.max"], "mul": 1e-4}))
    print("  if the limit is missing =", value({"loan": {"amount": 5e8}}, {"sub": ["loan.amount", "loan.max"]}))
