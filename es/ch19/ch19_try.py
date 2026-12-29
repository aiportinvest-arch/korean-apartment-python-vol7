# ch19_try.py: el estado de las 57 reglas (rules_kr.json, al 2026-11-11), las 31 de la tabla de reglas de la
# pantalla de datos, los dos textos de estado y las reglas de reemplazo del script de actualización
# (refresh_kr.py) y de la franja de fechas (build_site.py), reescritas con la biblioteca estándar.
import sys
sys.stdout.reconfigure(encoding="utf-8")
from collections import Counter

NOT_CONFIRMED = {"acqTaxSurcharge": "struct", "acqEduRatio": "struct", "tempTwoHomeDeadlineYears": "unsure", "auctionDiscountPct": "unknown"}
ALL = 57                                                       # número de reglas; las otras 53 confirmadas
SHOWN = ("acqTaxHousing acqTaxSurcharge acqFirstHome propTaxBrackets propTaxOneHomeBrackets propTaxFmvPct jongbuDeduction "
         "jongbuBracketsGeneral jongbuBrackets3Plus cgtBrackets cgtShortPct cgtSurchargePct cgtExemptPriceLimit ltdGeneral "
         "ltdOneHomeHold localIncomeTaxPct brokerageSale brokerageLease loanLtvPct loanMetroCap dsrLimitPct stressRatePct "
         "jeonseConversionCap auctionDepositPct auctionDiscountPct onbidDepositPct onbidDiscountPct presaleScoreHomeless "
         "presaleScoreDependents presaleScoreAccount redevLevyBrackets").split()    # identificadores, data.html línea 32
status = lambda k: NOT_CONFIRMED.get(k, "confirmed")
# glosa en español del texto de pantalla: common_kr.js línea 80 y data.html línea 30
TEXT_COMMON = {"confirmed": "confirmado oficialmente", "struct": "estructura confirmada, cifra derivada", "unsure": "revisar (confirmado en parte)", "unknown": "revisar (sin confirmar)"}
TEXT_DATA = {"confirmed": "confirmado oficialmente", "struct": "revisar (derivado con fórmula)", "unsure": "revisar (confirmado en parte)", "unknown": "revisar (sin confirmar)"}

all_count = Counter({"confirmed": ALL - len(NOT_CONFIRMED), **Counter(NOT_CONFIRMED.values())})
print("estado de las 57 reglas")
for s in ("confirmed", "struct", "unsure", "unknown"):
    print(f"  {TEXT_COMMON[s]:37s} {all_count[s]:2d} ({all_count[s] / ALL * 100:.0f}%)")
shown = Counter(status(k) for k in SHOWN)
print(f"tabla de reglas de la pantalla de datos: {len(SHOWN)} filas\n  " + ", ".join(f"{s} {shown[s]}" for s in ("confirmed", "struct", "unsure", "unknown")))
print("  reglas sin confirmar que faltan en la tabla:\n  " + ", ".join(f"{k} ({v})" for k, v in NOT_CONFIRMED.items() if k not in SHOWN))
print("  un estado, dos textos:")
for s in TEXT_COMMON:
    if TEXT_COMMON[s] != TEXT_DATA[s]:
        print(f"    {s}: bajo las pantallas '{TEXT_COMMON[s]}'\n            pantalla de datos '{TEXT_DATA[s]}'")

# ---- una actualización (refresh_kr.py líneas 42-54): sin asof o con fecha anterior se conserva el archivo ----
def refresh(served, produced):
    files = {}
    for f, new in produced.items():
        old = served.get(f, "")
        if not new: files[f] = {"ok": False, "error": "sin asof", "kept_previous": f in served}
        elif new < old: files[f] = {"ok": False, "error": f"asof retrocede {old} -> {new}", "kept_previous": True}
        else: served[f] = new; files[f] = {"ok": True, "asof": new, "changed": new != old}
    return {"files": files}                                     # refresh_status_kr.json se reescribe entero (línea 55)
# ---- franja (build_site.py líneas 186-195): valores de construcción, cambiados solo si hay ok y asof ----
def strip(build, status_file):
    out = {}
    for f, v in build.items():
        x = (status_file or {}).get("files", {}).get(f)
        out[f] = x["asof"] if x and x.get("ok") and x.get("asof") else v
    return out
NM = {"kr_rone.json": "R-ONE", "kr_ecos.json": "ECOS", "kr_apply.json": "SubHome"}   # SubHome: Applyhome
build = {"kr_rone.json": "202609", "kr_ecos.json": "202611", "kr_apply.json": "2026-11-06"}   # valores de la copia del sitio
served = dict(build)
line = lambda s: " · ".join(f"{NM[f]} {v}" for f, v in s.items())
show = lambda tag, s: print(f"  {tag}\n    franja  : {line(s)}\n    servidor: {line(served)}")
print("\nfranja de fechas: valor de construcción -> valor mostrado al abrir")
show("sin archivo de estado (copia del sitio)", strip(build, None))
st1 = refresh(served, {"kr_rone.json": "202610", "kr_ecos.json": "202612", "kr_apply.json": "2026-11-20"})
show("actualización 1: las tres bien", strip(build, st1))
st2 = refresh(served, {"kr_rone.json": "202610", "kr_ecos.json": "", "kr_apply.json": "2026-11-13"})
show("actualización 2: ECOS falla, SubHome retrocede", strip(build, st2))
print("  estado tras la actualización 2:")
for f, x in st2["files"].items():
    print(f"    {NM[f]}: {x.get('asof', x.get('error'))}")
