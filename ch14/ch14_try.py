"""14장 직접 해 볼 것: 공통 틀(사이드바 순서·언어 단추·바닥글 나누기)과
시장 터미널의 숫자 형식·칸 색·범위 팬(재표본)을 표준 라이브러리로 다시 쓴다.
메뉴 표와 문장은 build_site.py, 함수는 terminal.js 를 옮겨 적은 것이다. 지수 값은 가정으로 만든 값이다."""
import math, sys

MENU = [("시장", ["map", "board", "region", "seoul", "gyeonggi"]),
        ("판단", ["purchase", "mortgage", "jeonse", "tax"]),
        ("투자", ["gap", "auction", "pubauction", "presale", "redev"]),
        ("근거", ["data", "method", "limits"])]
KO_ONLY = {"region", "purchase", "jeonse", "tax", "gap", "auction", "pubauction", "presale", "redev", "seoul", "gyeonggi"}
DISC = ("의사결정을 돕는 시나리오 계산 도구입니다. 금융·세무·법률·부동산 자문이 아니며 가격·금리·수익을 "
        "예측하지 않습니다. 세금·대출·청약 규칙은 자주 바뀌므로 실행 전 해당 기관과 전문가에게 확인하십시오.")

def group_of(pid):
    return next((g for g, it in MENU if pid in it), None)

def side_order(pid):                      # build_site.py side(): 지금 묶음을 맨 위로
    cg = group_of(pid)
    return [g for g, _ in MENU if g == cg] + [g for g, _ in MENU if g != cg]

def lang_target(pid, o):                  # 그 언어판이 없으면 그 언어의 홈
    has = o == "ko" or pid not in KO_ONLY
    return f"{pid}@{o}" if has else f"home@{o}"

def split_disc(disc, lang):               # footer(): 첫 문장만 굵게
    sep = ". " if lang != "ko" else "다. "
    first, _, rest = disc.partition(sep)
    return (first + sep if rest else disc), rest

def sp(x, d=1, suf="%"):                  # terminal.js sp(): 부호 + 천 단위 + 자릿수
    if x is None: return "—"
    s = "+" if x > 0 else "−" if x < 0 else ""
    return s + f"{abs(x):,.{d}f}" + suf

def heat_bg(x, cap):                      # terminal.js heatBg(): 4%~34% 섞기
    if x is None: return "var(--card)"
    a = min(1, abs(x) / cap)
    return f"{'up' if x >= 0 else 'down'} {math.floor(4 + a * 30 + 0.5)}%"   # Math.round 와 같게

M32 = 0xFFFFFFFF
def i32(v): v &= M32; return v - (1 << 32) if v & 0x80000000 else v
def imul(a, b): return i32((a & M32) * (b & M32))
def rng(seed):                            # terminal.js rng(): mulberry32
    st = [i32(seed)]
    def nxt():
        s = i32(st[0] + 0x6D2B79F5); st[0] = s
        x = imul(s ^ ((s & M32) >> 15), 1 | s)
        x = i32(i32(x + imul(x ^ ((x & M32) >> 7), 61 | x)) ^ x)
        return ((x ^ ((x & M32) >> 14)) & M32) / 4294967296
    return nxt

def resample_paths(hist, h, n=400, seed=7):
    v = [x for x in hist if x is not None]
    ch = [math.log(v[i] / v[i - 1]) for i in range(1, len(v))]
    r, out = rng(seed), []
    for _ in range(n):
        p = [v[-1]]
        for i in range(h): p.append(p[i] * math.exp(ch[math.floor(r() * len(ch))]))
        out.append(p)
    return out

def quant(arr, p):
    s = sorted(a for a in arr if a is not None)
    i = (len(s) - 1) * p; lo = math.floor(i)
    return s[lo] + (s[math.ceil(i)] - s[lo]) * (i - lo)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for pid in ("home", "purchase", "auction", "seoul", "limits"):
        print(f"{pid:9s} 사이드바 {side_order(pid) if group_of(pid) else '없음(전체 폭)'}  EN 단추 → {lang_target(pid, 'en')}")
    b, rest = split_disc(DISC, "ko")
    print("\n굵게:", b, "\n보통:", rest[:34] + "…")
    print("영어판:", split_disc("This is a scenario tool. It is not advice.", "en"))
    print("\nsp:", sp(3.774, 2), sp(-0.004, 2), sp(0.0, 2), sp(1234.5, 1, "건"))
    print("heatBg(cap .6):", [heat_bg(v, .6) for v in (0.82, 0.30, 0.0, -0.29, -0.61)])
    r = rng(5); print("rng(5) 첫 세 값:", [round(r(), 6) for _ in range(3)])
    idx = [100.0, 99.2, 98.1, 97.6, 97.5, 97.9, 98.3, 98.2, 98.6, 99.1, 99.8, 100.4, 101.2]   # 가정한 월 지수 13개
    paths = resample_paths(idx, 12, 500, 5)
    q = [quant([p[-1] for p in paths], x) for x in (.05, .25, .5, .75, .95)]
    print("12개월 뒤 끝값 5·25·50·75·95%:", [round(x, 2) for x in q])
    print(f"90% 띠 {q[0]:.1f}~{q[4]:.1f} (지금 {idx[-1]})")
