# ch13_try.py - 규칙의 확인 상태가 화면 문장이 되는 길: ruleNote 재현
# 상태와 출처 문장은 rules_kr.json(기준일 2026-11-11)에서(긴 부분은 …로 줄임), 화면별 규칙 이름은 각 화면 코드에서 옮겨 적었다.

STATUS_TEXT = {"confirmed": "공식 확인", "struct": "조문 구조 확인·수치 도출",          # common_kr.js
               "unsure": "확인 필요(부분 확인)", "unknown": "확인 필요(미확인)"}
DATA_PAGE_TEXT = {"confirmed": "공식 확인", "struct": "확인 필요(식에서 도출)",          # data.html
                  "unsure": "확인 필요(부분 확인)", "unknown": "확인 필요(미확인)"}
COUNTS = {"confirmed": 53, "struct": 2, "unsure": 1, "unknown": 1}                    # 규칙 57개

RULES = {  # 확인이 덜 된 4개 + 출처 문장에 단서가 붙은 '공식 확인' 3개
    "acqTaxSurcharge": ("struct", "지방세법 §13의2: 표준세율(4%)에 … 가산 — 최종 8%·12%는 식에서 도출"),
    "acqEduRatio": ("struct", "지방교육세(지방세법 §151①1) — 주택은 취득세율의 10%로 도출"),
    "tempTwoHomeDeadlineYears": ("unsure", "일시적 2주택 처분기한: … — 경과조치는 2차 자료"),
    "auctionDiscountPct": ("unknown", "유찰 시 저감률은 법원별(20%·30%) — 공식 수치 미확인, 사용자 입력 기본값"),
    "stressRatePct": ("confirmed", "스트레스 금리: 수도권·규제지역 … — 지방 주담대 0.75%(2026-12-31까지)는 2차 보도만 확인"),
    "acqNongteukPct": ("confirmed", "농어촌특별세 취득세분 85㎡ 초과 0.2% … — 공식 페이지 미확인 — "
                                    "0.2%는 농특세법 §5①6 표로 확인. 중과 시 0.6%·1.0%와 85㎡ 이하 비과세 숫자는 확인 못 함"),
    "onbidDiscountPct": ("confirmed", "유찰 시 공매예정가격 10% 저감(차수별 1주 간격), 50% 한도는 조문 요약만 확인"),
}
SCREENS = {  # 화면이 ruleNote 에 넘기는 규칙 이름
    "매매": ["acqNongteukPct", "propTaxBrackets", "propTaxFmvPct", "localIncomeTaxPct", "acqTaxSurcharge"],
    "경매": ["auctionDiscountPct", "onbidDiscountPct", "localIncomeTaxPct", "acqNongteukPct"],
    "공매": ["onbidDiscountPct"],
    "갭투자": ["acqNongteukPct", "localIncomeTaxPct", "propTaxBrackets"],
    "전월세": ["jeonseConversionCap"],
    "대출": ["dsrLimitPct"],
    "청약": ["presaleScoreAccount", "presaleScoreSpouseAccountMax"],
    "재건축": [],
    "세금 ① 1주택 84㎡": [],
    "세금 ① 1주택 120㎡": ["acqNongteukPct"],
    "세금 ① 2주택 조정": ["acqTaxSurcharge"],
    "세금 ② 보유세": ["propTaxBrackets", "propTaxFmvPct", "propTaxFmvOneHome"],
    "세금 ③ 양도세": ["localIncomeTaxPct", "cgtBasicDeduction"],
}
CLUES = ("미확인", "확인 못 함", "2차", "요약만")


def rule_note(ids, table=STATUS_TEXT):
    bad = [(i, RULES[i]) for i in ids if i in RULES and RULES[i][0] != "confirmed"]
    if not bad:
        return ""
    return "계산에 쓴 규칙 중 확인이 덜 된 값: " + " · ".join(
        f"{src.split(' — ')[0].split(':')[0]} ({table[st]})" for _, (st, src) in bad)


if __name__ == "__main__":
    print(f"규칙 {sum(COUNTS.values())}개: " + ", ".join(f"{STATUS_TEXT[k]} {v}" for k, v in COUNTS.items()))
    print("\n[화면별 문장]")
    for name, ids in SCREENS.items():
        print(f"  {name:16} {rule_note(ids) or '(붙는 문장 없음)'}")
    used = {i for ids in SCREENS.values() for i in ids}
    print("\n[어느 화면도 ruleNote 에 넘기지 않는, 확인이 덜 된 규칙]")
    for k, (st, _) in RULES.items():
        if st != "confirmed" and k not in used:
            print(f"  {k} ({STATUS_TEXT[st]})")
    print("\n['공식 확인'인데 출처 문장에 단서가 있는 규칙]")
    for k, (st, src) in RULES.items():
        if st == "confirmed":
            print(f"  {k}: {[c for c in CLUES if c in src]}")
    print("\n[같은 상태, 다른 문구]")
    for k in STATUS_TEXT:
        if STATUS_TEXT[k] != DATA_PAGE_TEXT[k]:
            print(f"  {k}: 결과 아래 '{STATUS_TEXT[k]}' / 자료 화면 '{DATA_PAGE_TEXT[k]}'")
    print("\n[자료 화면 표기로 바꾸면]")
    print("  매매:", rule_note(SCREENS["매매"], DATA_PAGE_TEXT))
