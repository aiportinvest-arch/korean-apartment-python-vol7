# ch19_try.py: the status of the 57 rules (rules_kr.json, as of 2026-11-11), the 31 on the rule table of the
# data screen, the two sets of status wording, and the overwrite rules of the refresh script (refresh_kr.py)
# and the data-date strip (build_site.py), rewritten with the standard library.
import sys
sys.stdout.reconfigure(encoding="utf-8")
from collections import Counter

NOT_CONFIRMED = {"acqTaxSurcharge": "struct", "acqEduRatio": "struct", "tempTwoHomeDeadlineYears": "unsure", "auctionDiscountPct": "unknown"}
ALL = 57                                                       # number of rules; the other 53 are confirmed
SHOWN = ("acqTaxHousing acqTaxSurcharge acqFirstHome propTaxBrackets propTaxOneHomeBrackets propTaxFmvPct jongbuDeduction "
         "jongbuBracketsGeneral jongbuBrackets3Plus cgtBrackets cgtShortPct cgtSurchargePct cgtExemptPriceLimit ltdGeneral "
         "ltdOneHomeHold localIncomeTaxPct brokerageSale brokerageLease loanLtvPct loanMetroCap dsrLimitPct stressRatePct "
         "jeonseConversionCap auctionDepositPct auctionDiscountPct onbidDepositPct onbidDiscountPct presaleScoreHomeless "
         "presaleScoreDependents presaleScoreAccount redevLevyBrackets").split()    # ids, data.html line 32
status = lambda k: NOT_CONFIRMED.get(k, "confirmed")
# English glosses of the screen wording: common_kr.js line 80 and data.html line 30
TEXT_COMMON = {"confirmed": "officially confirmed", "struct": "structure confirmed, figure derived", "unsure": "needs check (partly confirmed)", "unknown": "needs check (not confirmed)"}
TEXT_DATA = {"confirmed": "officially confirmed", "struct": "needs check (derived by formula)", "unsure": "needs check (partly confirmed)", "unknown": "needs check (not confirmed)"}

all_count = Counter({"confirmed": ALL - len(NOT_CONFIRMED), **Counter(NOT_CONFIRMED.values())})
print("status of the 57 rules")
for s in ("confirmed", "struct", "unsure", "unknown"):
    print(f"  {TEXT_COMMON[s]:36s} {all_count[s]:2d} ({all_count[s] / ALL * 100:.0f}%)")
shown = Counter(status(k) for k in SHOWN)
print(f"rule table of the data screen: {len(SHOWN)} rows\n  " + ", ".join(f"{s} {shown[s]}" for s in ("confirmed", "struct", "unsure", "unknown")))
print("  unconfirmed rules missing from the table:\n  " + ", ".join(f"{k} ({v})" for k, v in NOT_CONFIRMED.items() if k not in SHOWN))
print("  one status, two wordings:")
for s in TEXT_COMMON:
    if TEXT_COMMON[s] != TEXT_DATA[s]:
        print(f"    {s}: line under screens '{TEXT_COMMON[s]}'\n            data screen '{TEXT_DATA[s]}'")

# ---- one refresh (refresh_kr.py lines 42-54): no asof, or one that goes backwards, keeps the file, ok=False ----
def refresh(served, produced):
    files = {}
    for f, new in produced.items():
        old = served.get(f, "")
        if not new: files[f] = {"ok": False, "error": "no asof", "kept_previous": f in served}
        elif new < old: files[f] = {"ok": False, "error": f"asof went backwards {old} -> {new}", "kept_previous": True}
        else: served[f] = new; files[f] = {"ok": True, "asof": new, "changed": new != old}
    return {"files": files}                                     # refresh_status_kr.json is rewritten whole (line 55)
# ---- strip (build_site.py lines 186-195): build values, replaced only where the status file has ok and asof ----
def strip(build, status_file):
    out = {}
    for f, v in build.items():
        x = (status_file or {}).get("files", {}).get(f)
        out[f] = x["asof"] if x and x.get("ok") and x.get("asof") else v
    return out
NM = {"kr_rone.json": "R-ONE", "kr_ecos.json": "ECOS", "kr_apply.json": "SubHome"}   # SubHome: Subscription Home
build = {"kr_rone.json": "202609", "kr_ecos.json": "202611", "kr_apply.json": "2026-11-06"}   # build values of the site copy
served = dict(build)
line = lambda s: " · ".join(f"{NM[f]} {v}" for f, v in s.items())
show = lambda tag, s: print(f"  {tag}\n    strip : {line(s)}\n    server: {line(served)}")
print("\ndata-date strip: build value -> value shown on opening")
show("no status file (the site copy)", strip(build, None))
st1 = refresh(served, {"kr_rone.json": "202610", "kr_ecos.json": "202612", "kr_apply.json": "2026-11-20"})
show("refresh 1: all three succeed", strip(build, st1))
st2 = refresh(served, {"kr_rone.json": "202610", "kr_ecos.json": "", "kr_apply.json": "2026-11-13"})
show("refresh 2: ECOS fails, SubHome goes backwards", strip(build, st2))
print("  status after refresh 2:")
for f, x in st2["files"].items():
    print(f"    {NM[f]}: {x.get('asof', x.get('error'))}")
