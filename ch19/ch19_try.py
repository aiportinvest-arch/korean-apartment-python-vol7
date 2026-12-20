# ch19_try.py — 규칙표(rules_kr.json, 기준일 2026-11-11) 57개의 확인 상태, 자료·갱신 화면 규칙 표에 오르는 31개,
# 상태 문구 두 벌, 그리고 갱신 스크립트(refresh_kr.py)와 '자료 기준' 띠(build_site.py)의 덮어쓰기를 표준 라이브러리로 다시 쓴다.
import sys
sys.stdout.reconfigure(encoding="utf-8")
from collections import Counter

NOT_CONFIRMED = {"acqTaxSurcharge": "struct", "acqEduRatio": "struct", "tempTwoHomeDeadlineYears": "unsure", "auctionDiscountPct": "unknown"}
ALL = 57                                                       # 규칙 수. 나머지 53개는 confirmed
SHOWN = ("acqTaxHousing acqTaxSurcharge acqFirstHome propTaxBrackets propTaxOneHomeBrackets propTaxFmvPct jongbuDeduction "
         "jongbuBracketsGeneral jongbuBrackets3Plus cgtBrackets cgtShortPct cgtSurchargePct cgtExemptPriceLimit ltdGeneral "
         "ltdOneHomeHold localIncomeTaxPct brokerageSale brokerageLease loanLtvPct loanMetroCap dsrLimitPct stressRatePct "
         "jeonseConversionCap auctionDepositPct auctionDiscountPct onbidDepositPct onbidDiscountPct presaleScoreHomeless "
         "presaleScoreDependents presaleScoreAccount redevLevyBrackets").split()    # data.html 32행의 ids
status = lambda k: NOT_CONFIRMED.get(k, "confirmed")
TEXT_COMMON = {"confirmed": "공식 확인", "struct": "조문 구조 확인·수치 도출", "unsure": "확인 필요(부분 확인)", "unknown": "확인 필요(미확인)"}  # common_kr.js 80행
TEXT_DATA = {"confirmed": "공식 확인", "struct": "확인 필요(식에서 도출)", "unsure": "확인 필요(부분 확인)", "unknown": "확인 필요(미확인)"}    # data.html 30행

all_count = Counter({"confirmed": ALL - len(NOT_CONFIRMED), **Counter(NOT_CONFIRMED.values())})
print("규칙 57개의 확인 상태")
for s in ("confirmed", "struct", "unsure", "unknown"):
    print(f"  {TEXT_COMMON[s]:16s} {all_count[s]:2d}개 ({all_count[s] / ALL * 100:.0f}%)")
shown = Counter(status(k) for k in SHOWN)
print(f"자료·갱신 화면 규칙 표: {len(SHOWN)}개 = " + ", ".join(f"{TEXT_DATA[s]} {shown[s]}" for s in ("confirmed", "struct", "unsure", "unknown")))
print("  표에 없는 확인 전 규칙: " + ", ".join(f"{k}({TEXT_COMMON[v]})" for k, v in NOT_CONFIRMED.items() if k not in SHOWN))
print("  같은 상태의 문구가 다른 곳: " + "; ".join(f"{s}: 화면 아래 줄 '{TEXT_COMMON[s]}' / 자료 화면 '{TEXT_DATA[s]}'"
                                         for s in TEXT_COMMON if TEXT_COMMON[s] != TEXT_DATA[s]))

# ---- 갱신 한 번(refresh_kr.py 42~54행): 새 asof 가 없거나 거꾸로 가면 교체하지 않고 ok=False ----
def refresh(served, produced):
    files = {}
    for f, new in produced.items():
        old = served.get(f, "")
        if not new: files[f] = {"ok": False, "error": "no asof", "kept_previous": f in served}
        elif new < old: files[f] = {"ok": False, "error": f"asof went backwards {old} -> {new}", "kept_previous": True}
        else: served[f] = new; files[f] = {"ok": True, "asof": new, "changed": new != old}
    return {"files": files}                                     # refresh_status_kr.json 은 매번 통째로 덮어쓴다(55행)
# ---- 띠(build_site.py 186~195행): 빌드 때 값을 찍고, 열릴 때 상태 파일에서 ok 이고 asof 가 있으면만 바꾼다 ----
def strip(build, status_file):
    out = {}
    for f, v in build.items():
        x = (status_file or {}).get("files", {}).get(f)
        out[f] = x["asof"] if x and x.get("ok") and x.get("asof") else v
    return out
NM = {"kr_rone.json": "R-ONE", "kr_ecos.json": "ECOS", "kr_apply.json": "청약홈"}
build = {"kr_rone.json": "202609", "kr_ecos.json": "202611", "kr_apply.json": "2026-11-06"}   # 지금 사이트 사본의 빌드 값
served = dict(build)
show = lambda tag, s: print(f"  {tag:34s} " + " · ".join(f"{NM[f]} {v}" for f, v in s.items()) + f"   (서버 자료: {' · '.join(served[f] for f in NM)})")
print("\n자료 기준 띠: 빌드 값 → 열릴 때 보이는 값")
show("상태 파일 없음(지금 사본)", strip(build, None))
st1 = refresh(served, {"kr_rone.json": "202610", "kr_ecos.json": "202612", "kr_apply.json": "2026-11-20"})
show("1회 갱신: 셋 다 성공", strip(build, st1))
st2 = refresh(served, {"kr_rone.json": "202610", "kr_ecos.json": "", "kr_apply.json": "2026-11-13"})
show("2회 갱신: ECOS 실패, 청약홈 거꾸로", strip(build, st2))
print("  2회 상태: " + "; ".join(f"{NM[f]} {x.get('asof', x.get('error'))}" for f, x in st2["files"].items()))
