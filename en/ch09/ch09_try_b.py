"""Chapter 9 supplement: a few rows of the Onbid statistics by property use that the public sale screen reads
(full year 2025, property seized and sold by KAMCO), to see how the 'average winning ratio' (mean of the ratios
per property) differs from the 'ratio of totals' (sum of winning prices / sum of appraisals).
Values are rows of the site file kr_onbid_stats.json (as of October 2026), copied unchanged."""
from decimal import Decimal, ROUND_HALF_UP


def p1(v):
    """Round to one decimal as the screen (toLocaleString) does (62.55 -> 62.6)."""
    return str(Decimal(str(v)).quantize(Decimal("0.1"), ROUND_HALF_UP))

# use: (lots, bids, sold, sold %, bids per sale, avg ratio to appraisal %, avg ratio to minimum %,
#       sum of appraisals, sum of minimums, sum of winning prices)
ROWS = {
    "All":                      (14314, 18122, 8793, 61.43, 2.06, 57.09, 111.23, 1790438884914, 614570872000, 675571821005),
    "Residential buildings":    (2770, 4149, 1564, 56.46, 2.65, 64.26, 110.67, 405262074841, 221314694000, 237695480474),
    "Apartment":                (852, 2025, 523, 61.38, 3.87, 76.44, 107.32, 163084656350, 123066149000, 130587145676),
    "Row and multiplex":        (682, 777, 375, 54.99, 2.07, 60.74, 112.55, 83221262000, 34342671000, 37875387471),
    "Detached and multi-unit":  (414, 471, 279, 67.39, 1.69, 55.62, 111.35, 69108373736, 27721428000, 29997919960),
    "Retail and business":      (77, 43, 31, 40.26, 1.39, 48.54, 106.88, 2892100000, 586456000, 669899730),
    "Building land":            (857, 1360, 655, 76.43, 2.08, 62.55, 111.08, 376295635208, 93682293000, 103001942096),
}

print("| Use | Sold | Average ratio | Ratio of totals | Minimums/appraisals | Sold % check | Bids per sale check |")
print("|---|---:|---:|---:|---:|---:|---:|")
for name, (listed, bids, won, rate, comp, avg_a, avg_l, a_sum, l_sum, w_sum) in ROWS.items():
    tag = " (small sample)" if won < 30 else ""  # same rule as line 59 of pubauction.html
    print(f"| {name} | {won:,}{tag} | {p1(avg_a)}% | {w_sum / a_sum * 100:.1f}% | {l_sum / a_sum * 100:.1f}% "
          f"| {won / listed * 100:.2f}% | {bids / won:.2f} |")

tot = ROWS["All"]
print(f"\nAll: average winning ratio {tot[5]:.2f}%, but winning prices / appraisals = {tot[9] / tot[7] * 100:.2f}%")
print(f"All: average ratio to minimum {tot[6]:.2f}% / winning prices / minimums = {tot[9] / tot[8] * 100:.2f}%")
print("-> The lower the ratio at which large properties sell, the further the ratio of totals falls below the average.")

# One dot of the diagonal chart = (minimums/appraisals, average winning ratio): the axes are defined differently.
apt = ROWS["Apartment"]
x, y = apt[8] / apt[7] * 100, apt[5]
print(f"\nApartment dot: x = {x:.1f}% (ratio of totals), y = {p1(y)}% (mean per property) -> same definition: y = {apt[9] / apt[7] * 100:.1f}%")

# Three made-up properties reproduce the gap between the two ratios (example values)
items = [(10e8, 4.0e8), (2e8, 1.6e8), (1e8, 0.9e8)]   # (appraisal, winning price)
avg = sum(w / a for a, w in items) / len(items) * 100
agg = sum(w for _, w in items) / sum(a for a, _ in items) * 100
print(f"\n[3 example properties] ratios {[round(w / a * 100) for a, w in items]}% -> average {avg:.1f}%, ratio of totals {agg:.1f}%")
