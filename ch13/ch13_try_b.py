# ch13_try_b.py - 경고 표(flags_kr.json) 평가기 flags() 재현과, 0 을 값으로 볼 때와 아닐 때의 차이
# 규칙 5개의 조건은 flags_kr.json 에서 옮겨 적었다. 사례 값은 가정이다.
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


def ok(v):  # engine.js 의 ok(): null·undefined·NaN 만 '값 없음', 0 은 값
    return v is not None and not (isinstance(v, float) and math.isnan(v))


def truthy(v):  # 버린 방식: 왼쪽 값을 자바스크립트의 참·거짓으로 판정(0 은 거짓)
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
    "매매: DSR 42%, 예금 대비 −7.56%p": {"dsr": {"ratio": 42.0}, "purchase": {"depositBeat": -7.56}},
    "매매: DSR 40% 정확히": {"dsr": {"ratio": 40.0}, "purchase": {"depositBeat": 1.2}},
    "전세: 내재 전환율 6.5% > 상한 4.5%": {"conv": {"implied": 6.5, "cap": 4.5}},
    "전세: 상한 값 없음": {"conv": {"implied": 6.5, "cap": None}},
    "분양: 계약 첫 달(0)부터 부족": {"presale": {"shortfall": 0}},
    "분양: 7개월 차부터 부족": {"presale": {"shortfall": 7}},
    "분양: 부족 없음(None)": {"presale": {"shortfall": None}},
    "재건축: 최악 순이익 −2억 8,329만": {"redev": {"worstNet": -283290000}},
    "재건축: 최악 순이익 0": {"redev": {"worstNet": 0}},
    "계산 실패(NaN)": {"dsr": {"ratio": float("nan")}},
}

if __name__ == "__main__":
    print(f"{'사례':34} {'ok()로 판정':28} 참·거짓으로 판정")
    for name, ctx in CASES.items():
        a, b = flags(RULES, ctx), flags(RULES, ctx, truthy)
        mark = "" if a == b else "  <- 다름"
        print(f"{name:34} {str(a):28} {b}{mark}")
    print("\n{sub}·{path} 피연산자:")
    ctx = {"loan": {"amount": 5e8, "max": 4.1356e8}}
    print("  초과액 (만원) =", value(ctx, {"sub": ["loan.amount", "loan.max"], "mul": 1e-4}))
    print("  한도 값이 없으면 =", value({"loan": {"amount": 5e8}}, {"sub": ["loan.amount", "loan.max"]}))
