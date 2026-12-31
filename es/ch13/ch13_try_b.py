# ch13_try_b.py - el evaluador de advertencias flags(), contando o no el 0 como valor
# Las 5 condiciones se copian de flags_kr.json. Los valores de los casos son supuestos.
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


def ok(v):  # ok() de engine.js: solo faltan null/undefined/NaN
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def truthy(v):  # descartado: veracidad de JavaScript (0 es falso)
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
    "compra: DSR 42%, -7.56 pp frente al depósito": {"dsr": {"ratio": 42.0}, "purchase": {"depositBeat": -7.56}},
    "compra: DSR exactamente 40%": {"dsr": {"ratio": 40.0}, "purchase": {"depositBeat": 1.2}},
    "jeonse: implícita 6.5% > tope 4.5%": {"conv": {"implied": 6.5, "cap": 4.5}},
    "jeonse: falta el tope": {"conv": {"implied": 6.5, "cap": None}},
    "vivienda nueva: falta dinero desde el mes 0": {"presale": {"shortfall": 0}},
    "vivienda nueva: falta dinero desde el mes 7": {"presale": {"shortfall": 7}},
    "vivienda nueva: nunca falta (None)": {"presale": {"shortfall": None}},
    "reurbanización: peor neto -KRW 283.29M": {"redev": {"worstNet": -283290000}},
    "reurbanización: peor neto 0": {"redev": {"worstNet": 0}},
    "cálculo fallido (NaN)": {"dsr": {"ratio": float("nan")}},
}

if __name__ == "__main__":
    print("caso\n    con ok() | con veracidad")
    for name, ctx in CASES.items():
        a, b = flags(RULES, ctx), flags(RULES, ctx, truthy)
        mark = "" if a == b else "  <- difiere"
        print(f"{name}\n    {a} | {b}{mark}")
    print("\noperandos {sub} y {path}:")
    ctx = {"loan": {"amount": 5e8, "max": 4.1356e8}}
    print("  exceso (unidades de KRW 10,000) =", value(ctx, {"sub": ["loan.amount", "loan.max"], "mul": 1e-4}))
    print("  si falta el límite =", value({"loan": {"amount": 5e8}}, {"sub": ["loan.amount", "loan.max"]}))
