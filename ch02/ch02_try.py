"""2장: 화면 공용 모듈의 시계열 도우미(lastValue·yoy), 매매 화면의 3년 연평균, defaultsFor()의 반올림,
unsoldNational()의 '시도 계 행만 더하기'를 표준 라이브러리로 다시 쓴다. 값은 2026년 9월 화면에 나온 자료를 옮겨 적었다."""

def last_value(months, values):                      # common_kr.js lastValue: 뒤에서부터 빈 칸을 건너뛴다
    for i in range(len(values) - 1, -1, -1):
        if values[i] is not None: return values[i], months[i], i
    return None

def yoy(months, values):                             # 마지막 값과 12칸 앞
    l = last_value(months, values)
    if not l: return None
    prev = values[l[2] - 12] if l[2] - 12 >= 0 else None
    return (l[0] / prev - 1) * 100 if prev else None

def avg3(months, values):                            # purchase.html: 36칸 앞과의 연평균(복리)
    l = last_value(months, values); back = values[l[2] - 36] if l[2] - 36 >= 0 else None
    return (pow(l[0] / back, 1 / 3) - 1) * 100 if back else None

def krw(won):                                        # 화면의 "N억 N,NNN만원" 표기(만원 미만 반올림)
    man = round(won / 1e4); eok, rest = divmod(man, 10000)
    return (f"{eok}억 " if eok else "") + (f"{rest:,}만원" if rest else "원" if eok else "0원")

# 1) 손으로 만든 열: 2022년 6월부터 41달, 달마다 0.3%씩 오르고 마지막 달(2025년 10월)은 아직 발표 전
months = [f"{2022 + (5 + k) // 12}{(5 + k) % 12 + 1:02d}" for k in range(41)]
values = [round(100 * 1.003 ** k, 3) for k in range(40)] + [None]
v, ym, i = last_value(months, values)
print(f"손 예시 열: 마지막 값 {v} ({ym[:4]}년 {int(ym[4:])}월, 칸 {i}), 빈 칸 {values.count(None)}개 건너뜀")
print(f"  1년 변동 {yoy(months, values):+.2f}%, 3년 연평균 {avg3(months, values):+.2f}% (= 1.003^12 - 1 = {(1.003 ** 12 - 1) * 100:.2f}%)")

# 2) 서울 매매가격지수 세 점(2026년 9월, 12개월 전, 36개월 전)
seoul = {"last": 103.091805552936, "m12": 92.2761532422324, "m36": 83.1256832107918}
y1 = (seoul["last"] / seoul["m12"] - 1) * 100; g3 = (pow(seoul["last"] / seoul["m36"], 1 / 3) - 1) * 100
print(f"\n서울: 1년 변동 {y1:+.2f}% / 3년 연평균 {g3:+.1f}%(과거 값, 예측 아님)")

# 3) defaultsFor: 중위가(천원)×1000, 전세 = round(매매가 × 전세가율 / 100), 입력칸은 100만원 단위
for name, med, ratio in (("전국", 329000, 69.2674893000341), ("서울", 1086000, 51.3413743149171)):
    price = med * 1000; jeonse = round(price * ratio / 100)
    P, J = round(price / 1e4 / 100) * 100, round(jeonse / 1e4 / 100) * 100
    print(f"{name}: 매매 {krw(price)}, 전세 {krw(jeonse)} → 입력칸 {P:,} / {J:,} (만원)"
          f" · 설명 줄 전세가율 {J / P * 100:.1f}% (통계 {ratio:.1f}%)")

# 4) 미분양: 시도 '계' 행만 더한다. 광주·전남은 '전남광주>계' 한 줄
unsold = {"서울>계": 996, "경기>계": 13802, "인천>계": 3259, "부산>계": 6928, "대구>계": 3889, "대전>계": 2329, "울산>계": 1728,
          "세종>계": 43, "강원>계": 2743, "충북>계": 1158, "충남>계": 9209, "전북>계": 1611, "경북>계": 5722, "경남>계": 5819,
          "제주>계": 3251, "전남광주>계": 3454, "서울>강남지역": 300, "경기>경부1권>계": 1200}   # 마지막 두 줄은 거르기를 보이려고 넣은 가상의 값
rows = [(k, x) for k, x in unsold.items() if k.endswith(">계") and len(k.split(">")) == 2]
print(f"\n전국 미분양(시도 계 {len(rows)}줄 합) {sum(x for _, x in rows):,}호")
table17 = sum(x for k, x in rows if k != "전남광주>계") + 3454 * 2
print(f"홈 '시도별 한눈에' 미분양 열 17칸을 그대로 더하면 {table17:,}호(광주·전남 3,454호가 두 번)")

# 5) 시장 보드 06: 산 값 × (지금 지수 ÷ 산 달 지수)
buy, i0, i1 = 5e8, 107.491307348004, 101.180855259961
now = buy * i1 / i0
print(f"\n2022년 10월 5억 → 전국 지수로 지금 약 {krw(now)} ({(now / buy - 1) * 100:+.1f}%)")
