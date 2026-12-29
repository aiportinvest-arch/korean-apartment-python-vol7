# ch13_try.py - how a rule's check status becomes a sentence on screen (ruleNote)
# Status and source sentences come from rules_kr.json (checked 2026-11-11), translated and
# cut with …; the rule names per screen are copied from each screen's code.

STATUS_TEXT = {"confirmed": "officially confirmed",                     # common_kr.js
               "struct": "statute structure checked, value derived",
               "unsure": "needs checking (partly confirmed)",
               "unknown": "needs checking (unconfirmed)"}
DATA_PAGE_TEXT = dict(STATUS_TEXT,                                       # data.html
                      struct="needs checking (derived from formula)")
COUNTS = {"confirmed": 53, "struct": 2, "unsure": 1, "unknown": 1}                    # 57 rules

RULES = {  # 4 not fully confirmed + 3 'confirmed' ones with a caveat
    "acqTaxSurcharge": ("struct", "Local Tax Act §13-2: standard rate (4%) plus … — final 8% and 12% derived"),
    "acqEduRatio": ("struct", "Local education tax (Local Tax Act §151) — homes: derived as 10% of the rate"),
    "tempTwoHomeDeadlineYears": ("unsure", "Deadline to sell for temporary two-home owners: … — transition rule from secondary material"),
    "auctionDiscountPct": ("unknown", "Price cut after a failed auction differs by court (20%, 30%) — no official figure, user input"),
    "stressRatePct": ("confirmed", "Stress rate: capital region and designated zones … — 0.75% elsewhere: secondary reports only"),
    "acqNongteukPct": ("confirmed", "Rural special tax on purchase, over 85㎡: 0.2% … — official page unconfirmed — "
                                    "0.2% confirmed in the statute table; could not confirm 0.6%, 1.0%"),
    "onbidDiscountPct": ("confirmed", "Public sale price cut 10% per failed round, 50% floor seen in summary only"),
}
SCREENS = {  # rule names each screen passes to ruleNote
    "Purchase": ["acqNongteukPct", "propTaxBrackets", "propTaxFmvPct", "localIncomeTaxPct", "acqTaxSurcharge"],
    "Court auction": ["auctionDiscountPct", "onbidDiscountPct", "localIncomeTaxPct", "acqNongteukPct"],
    "Public sale": ["onbidDiscountPct"],
    "Gap investing": ["acqNongteukPct", "localIncomeTaxPct", "propTaxBrackets"],
    "Jeonse/rent": ["jeonseConversionCap"],
    "Loan": ["dsrLimitPct"],
    "New-home sale": ["presaleScoreAccount", "presaleScoreSpouseAccountMax"],
    "Redevelopment": [],
    "Tax 1: one home 84㎡": [],
    "Tax 1: one home 120㎡": ["acqNongteukPct"],
    "Tax 1: 2nd home, zone": ["acqTaxSurcharge"],
    "Tax 2: holding": ["propTaxBrackets", "propTaxFmvPct", "propTaxFmvOneHome"],
    "Tax 3: sale": ["localIncomeTaxPct", "cgtBasicDeduction"],
}
CLUES = ("unconfirmed", "could not confirm", "secondary", "summary only")


def rule_note(ids, table=STATUS_TEXT):
    bad = [(i, RULES[i]) for i in ids if i in RULES and RULES[i][0] != "confirmed"]
    if not bad:
        return ""
    return "Values used here that are less fully checked: " + " · ".join(
        f"{src.split(' — ')[0].split(':')[0]} ({table[st]})" for _, (st, src) in bad)


if __name__ == "__main__":
    print(f"{sum(COUNTS.values())} rules:" + "".join(f"\n  {v:>2} {STATUS_TEXT[k]}" for k, v in COUNTS.items()))
    print("\n[sentence per screen]")
    for name, ids in SCREENS.items():
        print(f"  {name}: {rule_note(ids) or '(no sentence)'}")
    used = {i for ids in SCREENS.values() for i in ids}
    print("\n[less-checked rules that no screen passes to ruleNote]")
    for k, (st, _) in RULES.items():
        if st != "confirmed" and k not in used:
            print(f"  {k} ({STATUS_TEXT[st]})")
    print("\n['confirmed' rules whose source sentence carries a caveat]")
    for k, (st, src) in RULES.items():
        if st == "confirmed":
            print(f"  {k}: {[c for c in CLUES if c in src]}")
    print("\n[same status, different wording]")
    for k in STATUS_TEXT:
        if STATUS_TEXT[k] != DATA_PAGE_TEXT[k]:
            print(f"  {k}:\n    under results '{STATUS_TEXT[k]}'\n    data screen   '{DATA_PAGE_TEXT[k]}'")
    print("\n[with the data screen wording]")
    print("  Purchase:", rule_note(SCREENS["Purchase"], DATA_PAGE_TEXT))
