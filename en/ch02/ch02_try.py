"""Chapter 2: the time-series helpers of the shared screen module (lastValue, yoy), the 3-year average of the purchase screen,
the rounding in defaultsFor() and the 'province total rows only' sum of unsoldNational(), rewritten with the standard library.
Values are copied from the data shown on the September 2026 screens."""

def last_value(months, values):                      # common_kr.js lastValue: skip empty cells from the end
    for i in range(len(values) - 1, -1, -1):
        if values[i] is not None: return values[i], months[i], i
    return None

def yoy(months, values):                             # last value against 12 cells earlier
    l = last_value(months, values)
    if not l: return None
    prev = values[l[2] - 12] if l[2] - 12 >= 0 else None
    return (l[0] / prev - 1) * 100 if prev else None

def avg3(months, values):                            # purchase.html: compound annual rate against 36 cells earlier
    l = last_value(months, values); back = values[l[2] - 36] if l[2] - 36 >= 0 else None
    return (pow(l[0] / back, 1 / 3) - 1) * 100 if back else None

def krw(won):                                        # the screen rounds to units of KRW 10,000; shown here in millions
    man = round(won / 1e4)
    return "KRW " + f"{man / 100:,.2f}".rstrip("0").rstrip(".") + " million"

# 1) Hand-made column: 41 months from June 2022, up 0.3% a month, last month (October 2025) not yet published
months = [f"{2022 + (5 + k) // 12}{(5 + k) % 12 + 1:02d}" for k in range(41)]
values = [round(100 * 1.003 ** k, 3) for k in range(40)] + [None]
v, ym, i = last_value(months, values)
print(f"Hand-made column: last value {v} ({ym[:4]}-{ym[4:]}, cell {i}), {values.count(None)} empty cell skipped")
print(f"  1-year change {yoy(months, values):+.2f}%, 3-year average {avg3(months, values):+.2f}% (= 1.003^12 - 1 = {(1.003 ** 12 - 1) * 100:.2f}%)")

# 2) Three points of the Seoul sale price index (September 2026, 12 months earlier, 36 months earlier)
seoul = {"last": 103.091805552936, "m12": 92.2761532422324, "m36": 83.1256832107918}
y1 = (seoul["last"] / seoul["m12"] - 1) * 100; g3 = (pow(seoul["last"] / seoul["m36"], 1 / 3) - 1) * 100
print(f"\nSeoul: 1-year change {y1:+.2f}% / 3-year average {g3:+.1f}% (past value, not a forecast)")

# 3) defaultsFor: median price (KRW thousand) x 1000, jeonse = round(price x ratio / 100), input boxes in KRW 1 million steps
for name, med, ratio in (("Nationwide", 329000, 69.2674893000341), ("Seoul", 1086000, 51.3413743149171)):
    price = med * 1000; jeonse = round(price * ratio / 100)
    P, J = round(price / 1e4 / 100) * 100, round(jeonse / 1e4 / 100) * 100
    print(f"{name}: price {krw(price)}, jeonse {krw(jeonse)} -> input boxes {P:,} / {J:,} (KRW 10,000)"
          f" · ratio on the note line {J / P * 100:.1f}% (statistic {ratio:.1f}%)")

# 4) Unsold homes: add only the province total rows. Gwangju and Jeonnam share one row
unsold = {"Seoul>total": 996, "Gyeonggi>total": 13802, "Incheon>total": 3259, "Busan>total": 6928, "Daegu>total": 3889, "Daejeon>total": 2329, "Ulsan>total": 1728,
          "Sejong>total": 43, "Gangwon>total": 2743, "Chungbuk>total": 1158, "Chungnam>total": 9209, "Jeonbuk>total": 1611, "Gyeongbuk>total": 5722, "Gyeongnam>total": 5819,
          "Jeju>total": 3251, "Jeonnam-Gwangju>total": 3454, "Seoul>Gangnam area": 300, "Gyeonggi>Gyeongbu1>total": 1200}   # the last two rows are made-up values to show the filter
rows = [(k, x) for k, x in unsold.items() if k.endswith(">total") and len(k.split(">")) == 2]
print(f"\nNationwide unsold homes (sum of {len(rows)} province total rows) {sum(x for _, x in rows):,}")
table17 = sum(x for k, x in rows if k != "Jeonnam-Gwangju>total") + 3454 * 2
print(f"Adding the 17 cells of the home 'by province' unsold column as they are: {table17:,} (Gwangju and Jeonnam 3,454 counted twice)")

# 5) Market board panel 06: purchase price x (index now / index in the purchase month)
buy, i0, i1 = 5e8, 107.491307348004, 101.180855259961
now = buy * i1 / i0
print(f"\nKRW 500 million in October 2022 -> by the nationwide index, now about {krw(now)} ({(now / buy - 1) * 100:+.1f}%)")
