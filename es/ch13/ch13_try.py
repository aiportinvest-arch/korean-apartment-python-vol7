# ch13_try.py - cómo el estado de comprobación de una regla se vuelve una frase (ruleNote)
# Estados y fuentes vienen de rules_kr.json (revisado el 2026-11-11), en español y
# recortados con …; los nombres de reglas por pantalla se copian del código de cada una.

STATUS_TEXT = {"confirmed": "confirmado oficialmente",                  # common_kr.js
               "struct": "estructura legal revisada, valor derivado",
               "unsure": "requiere revisión (parcialmente confirmado)",
               "unknown": "requiere revisión (sin confirmar)"}
DATA_PAGE_TEXT = dict(STATUS_TEXT,                                       # data.html
                      struct="requiere revisión (derivado de una fórmula)")
COUNTS = {"confirmed": 53, "struct": 2, "unsure": 1, "unknown": 1}                    # 57 reglas

RULES = {  # 4 no confirmadas del todo + 3 'confirmadas' con salvedad
    "acqTaxSurcharge": ("struct", "Ley de Impuestos Locales §13-2: tasa estándar (4%) más … — 8% y 12% finales derivados"),
    "acqEduRatio": ("struct", "Impuesto local de educación (Ley de Impuestos Locales §151) — vivienda: 10% de la tasa, derivado"),
    "tempTwoHomeDeadlineYears": ("unsure", "Plazo de venta para dueños temporales de dos viviendas: … — transición según fuentes secundarias"),
    "auctionDiscountPct": ("unknown", "La rebaja tras una subasta desierta varía según el juzgado (20%, 30%) — sin cifra oficial, la escribe el usuario"),
    "stressRatePct": ("confirmed", "Tasa de estrés: área de la capital y zonas designadas … — 0.75% en el resto: solo fuentes secundarias"),
    "acqNongteukPct": ("confirmed", "Impuesto rural especial de compra, más de 85㎡: 0.2% … — página oficial sin confirmar — "
                                    "0.2% confirmado en la tabla legal; no se pudo confirmar 0.6% ni 1.0%"),
    "onbidDiscountPct": ("confirmed", "Venta pública: rebaja de 10% por ronda desierta, piso de 50% visto solo en resumen"),
}
SCREENS = {  # nombres que cada pantalla pasa a ruleNote
    "Compra": ["acqNongteukPct", "propTaxBrackets", "propTaxFmvPct", "localIncomeTaxPct", "acqTaxSurcharge"],
    "Subasta judicial": ["auctionDiscountPct", "onbidDiscountPct", "localIncomeTaxPct", "acqNongteukPct"],
    "Venta pública": ["onbidDiscountPct"],
    "Inversión gap": ["acqNongteukPct", "localIncomeTaxPct", "propTaxBrackets"],
    "Jeonse/alquiler": ["jeonseConversionCap"],
    "Préstamo": ["dsrLimitPct"],
    "Vivienda nueva": ["presaleScoreAccount", "presaleScoreSpouseAccountMax"],
    "Reurbanización": [],
    "Imp. 1: una vivienda 84㎡": [],
    "Imp. 1: una vivienda 120㎡": ["acqNongteukPct"],
    "Imp. 1: 2.ª vivienda, zona": ["acqTaxSurcharge"],
    "Imp. 2: tenencia": ["propTaxBrackets", "propTaxFmvPct", "propTaxFmvOneHome"],
    "Imp. 3: venta": ["localIncomeTaxPct", "cgtBasicDeduction"],
}
CLUES = ("sin confirmar", "no se pudo confirmar", "secundarias", "solo en resumen")


def rule_note(ids, table=STATUS_TEXT):
    bad = [(i, RULES[i]) for i in ids if i in RULES and RULES[i][0] != "confirmed"]
    if not bad:
        return ""
    return "Valores usados aquí con revisión incompleta: " + " · ".join(
        f"{src.split(' — ')[0].split(':')[0]} ({table[st]})" for _, (st, src) in bad)


if __name__ == "__main__":
    print(f"{sum(COUNTS.values())} reglas:" + "".join(f"\n  {v:>2} {STATUS_TEXT[k]}" for k, v in COUNTS.items()))
    print("\n[frase por pantalla]")
    for name, ids in SCREENS.items():
        print(f"  {name}: {rule_note(ids) or '(sin frase)'}")
    used = {i for ids in SCREENS.values() for i in ids}
    print("\n[reglas poco revisadas que ninguna pantalla pasa a ruleNote]")
    for k, (st, _) in RULES.items():
        if st != "confirmed" and k not in used:
            print(f"  {k} ({STATUS_TEXT[st]})")
    print("\n[reglas 'confirmadas' cuya fuente lleva una salvedad]")
    for k, (st, src) in RULES.items():
        if st == "confirmed":
            print(f"  {k}: {[c for c in CLUES if c in src]}")
    print("\n[mismo estado, distinta redacción]")
    for k in STATUS_TEXT:
        if STATUS_TEXT[k] != DATA_PAGE_TEXT[k]:
            print(f"  {k}:\n    bajo los resultados '{STATUS_TEXT[k]}'\n    pantalla de datos   '{DATA_PAGE_TEXT[k]}'")
    print("\n[con la redacción de la pantalla de datos]")
    print("  Compra:", rule_note(SCREENS["Compra"], DATA_PAGE_TEXT))
