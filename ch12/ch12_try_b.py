# ch12_try_b.py - 미국판 팔 때 세금: §121 공제, 장기 양도세 쌓기, 감가상각 환수, NIIT
# tax_us.js saleTax 의 계산 순서를 표준 라이브러리로 옮겼다. 값은 2026 세무연도, 사례는 가정이다.

ORDINARY = {"mfj": [(24800, 10), (100800, 12), (211400, 22), (403550, 24), (512450, 32), (768700, 35), (None, 37)],
            "single": [(12400, 10), (50400, 12), (105700, 22), (201775, 24), (256225, 32), (640600, 35), (None, 37)]}
LTCG = {"mfj": [(98900, 0), (613700, 15), (None, 20)], "single": [(49450, 0), (545500, 15), (None, 20)]}
SEC121 = {"mfj": 500000, "single": 250000}
NIIT_TH = {"mfj": 250000, "single": 200000}
NIIT_RATE, RECAP_MAX, DEP_YEARS = 3.8, 25, 27.5


def bracket_tax(brackets, x):
    tax, lo = 0.0, 0
    for hi, rate in brackets:
        top = float("inf") if hi is None else hi
        if x > lo:
            tax += (min(x, top) - lo) * rate / 100
        if x <= top:
            break
        lo = top
    return tax


def stacked(brackets, base, add):
    return bracket_tax(brackets, max(0, base) + max(0, add)) - bracket_tax(brackets, max(0, base))


def sale_tax(sale, sell_cost, basis, dep=0, income=0, filing="mfj", primary=False):
    gain = sale - sell_cost - (basis - dep)
    if gain <= 0:
        return dict(gain=gain, recapture=0, excluded=0, ltcg=0, recap_tax=0, ltcg_tax=0, niit=0, total=0)
    recapture = min(dep, gain)
    other = gain - recapture
    excluded = min(other, SEC121[filing]) if primary else 0
    ltcg = other - excluded
    ob = ORDINARY[filing]
    top24 = ob[3][0]
    xcap = max(income, min(top24, income + recapture))
    recap_tax = (bracket_tax(ob, xcap) - bracket_tax(ob, income)) + (income + recapture - xcap) * RECAP_MAX / 100
    ltcg_tax = stacked(LTCG[filing], income + recapture, ltcg)
    taxable = recapture + ltcg
    niit = min(taxable, max(0, income + taxable - NIIT_TH[filing])) * NIIT_RATE / 100
    return dict(gain=gain, recapture=recapture, excluded=excluded, ltcg=ltcg,
                recap_tax=recap_tax, ltcg_tax=ltcg_tax, niit=niit, total=recap_tax + ltcg_tax + niit)


def usd(x):
    return f"${x:,.0f}"


if __name__ == "__main__":
    print("[살던 집 매도] $600,000에 사서 $900,000에 매도, 매도 비용 0 (가정)")
    for filing, income in (("mfj", 150000), ("single", 100000), ("single", 180000), ("single", 30000)):
        t = sale_tax(900000, 0, 600000, income=income, filing=filing, primary=True)
        print(f"  {filing:6} 다른 과세소득 {usd(income):>9}: 공제 {usd(t['excluded'])}, 과세 {usd(t['ltcg'])},"
              f" 양도세 {usd(t['ltcg_tax'])}, NIIT {usd(t['niit'])}, 합계 {usd(t['total'])}")
    t = sale_tax(900000, 54000, 600000, income=150000, filing="mfj", primary=True)
    print(f"  매도 비용 6% 반영(부부): 차익 {usd(t['gain'])}, 합계 {usd(t['total'])}")

    print("\n[임대 10년 뒤 매도] 가격 $600,000, 토지 20%, 마감 비용 $9,000, 연 4.14% 상승, 매도 비용 6%")
    building = 600000 * 0.8 + 9000
    dep_yr = building / DEP_YEARS
    sale = 600000 * 1.0414 ** 10
    print(f"  건물 기준액 {usd(building)}, 연 감가상각 {usd(dep_yr)}, 10년 {usd(dep_yr * 10)}, 매도가 {usd(sale)}")
    t = sale_tax(sale, sale * 0.06, 609000, dep=dep_yr * 10, income=150000, filing="mfj")
    for k in ("gain", "recapture", "ltcg", "recap_tax", "ltcg_tax", "niit", "total"):
        print(f"  {k:10} {usd(t[k])}")
    print(f"  환수분 실효세율 {t['recap_tax'] / t['recapture'] * 100:.1f}% (상한 {RECAP_MAX}%)")
    draft = 480000 / DEP_YEARS
    print(f"  토지만 빼고 마감 비용을 넣지 않으면: 연 {usd(draft)}, 10년 {usd(draft * 10)},"
          f" 25% 상한 {usd(draft * 10 * 0.25)}")
    for income in (0, 300000, 500000):
        t = sale_tax(sale, sale * 0.06, 609000, dep=dep_yr * 10, income=income, filing="mfj")
        print(f"  다른 과세소득 {usd(income):>9}: 환수 {usd(t['recap_tax'])},"
              f" 양도 {usd(t['ltcg_tax'])}, NIIT {usd(t['niit'])}, 합계 {usd(t['total'])}")
