"""Numbers for the Library article history-of-data-science.

Every input is a count printed in a historical source; the script only does the arithmetic and
writes the timeline used by tools/figures/history-of-data-science.py.

1. Graunt (1662), Observations upon the Bills of Mortality, ch. 2, paras 12-13 (Hull's 1899
   edition, pp. 349-350): 229,250 deaths of all causes in twenty years, and his estimate that
   "about thirty six per Centum of all quick conceptions died before six years old"; his table
   of survivors, later in the same work, starts from 100 conceptions, 36 dead within six years,
   one alive at 76, with the decades between filled by "mean proportional numbers".
2. Nightingale (1858), Notes on Matters Affecting the Health ... of the British Army, pp. 33-34:
   troops in the Crimea, 1 October 1854 to 31 March 1855, excluding Scutari: 5,359 deaths, 373 from
   wounds, 4,986 from disease, 4,465 of them from zymotic disease (scurvy, cholera, diarrhoea,
   dysentery, fevers). Her text: "near 90 per cent. died from preventible causes alone".
3. Snow (1855), On the Mode of Communication of Cholera, 2nd ed., Table IX: houses supplied and
   cholera deaths in the first seven weeks of the 1854 epidemic, by water company. The printed
   rates per 10,000 houses are 315, 37 and 59; the rates recomputed from the printed counts are
   reported beside them.

Run: python tools/experiments/data-science/history-of-data-science.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import save  # noqa: E402

out = {}

# 1. Graunt
out['graunt'] = {'deaths_20y': 229250, 'pct_dead_before_6': 36, 'life_table_start': 100,
                 'dead_by_6': 36, 'alive_at_76': 1}

# 2. Nightingale
deaths, wounds, disease, zymotic = 5359, 373, 4986, 4465
assert wounds + disease == deaths
ng = {'deaths': deaths, 'wounds': wounds, 'disease': disease, 'zymotic': zymotic,
      'zymotic_share_of_disease': zymotic / disease, 'zymotic_share_of_all': zymotic / deaths,
      'disease_to_wounds': disease / wounds}
out['nightingale'] = ng
print(f"Nightingale: zymotic / disease deaths = {zymotic}/{disease} = {ng['zymotic_share_of_disease']:.3f}; "
      f"of all deaths {ng['zymotic_share_of_all']:.3f}; disease deaths per wound death {ng['disease_to_wounds']:.1f}")

# 3. Snow, Table IX
snow = {}
for name, houses, d, printed in [('Southwark and Vauxhall', 40046, 1263, 315),
                                 ('Lambeth', 26107, 98, 37),
                                 ('Rest of London', 256423, 1422, 59)]:
    rate = d / houses * 10000
    snow[name] = {'houses': houses, 'deaths': d, 'printed_rate': printed, 'recomputed_rate': rate}
    print(f'Snow: {name:24s} {d:5d} deaths / {houses:7d} houses = {rate:6.1f} per 10,000 (printed {printed})')
sv, lb = snow['Southwark and Vauxhall'], snow['Lambeth']
snow['ratio_printed'] = sv['printed_rate'] / lb['printed_rate']
snow['ratio_recomputed'] = sv['recomputed_rate'] / lb['recomputed_rate']
print(f"Snow: ratio Southwark and Vauxhall / Lambeth = {snow['ratio_printed']:.2f} (printed rates), "
      f"{snow['ratio_recomputed']:.2f} (recomputed)")
out['snow'] = snow

# 4. Timeline for the figure: (year, label, row). Each date is cited in the article.
out['timeline'] = [
    (1662, 'Graunt: Bills of Mortality', 0),
    (1855, 'Snow: cholera and water supply', 1),
    (1858, 'Nightingale: army mortality', 0),
    (1962, 'Tukey: "The Future of Data Analysis"', 1),
    (1968, 'Naur: "datalogy"', 0),
    (1974, 'Naur: "data science" (dealing with data)', 1),
    (1993, 'Chambers: "greater statistics"', 0),
    (1997, 'Wu: "Statistics = Data Science?"', 1),
    (2000, 'CRISP-DM 1.0 guide', 0),
    (2001, 'Cleveland: action plan; Breiman: two cultures', 1),
    (2008, 'Patil and Hammerbacher: "data scientist"', 0),
    (2012, 'Davenport and Patil, HBR', 1),
    (2015, 'First U.S. Chief Data Scientist', 0),
    (2017, 'Donoho: "50 Years of Data Science"', 1),
]

# ---- Review pass (Nov 2026): worked problems ------------------------------------------------
# Sources re-read for this pass: Snow (1855) Table IX, p. 86 (archive.org scan b28985266);
# Graunt (1662), 5th ed. 1676 as printed in Hull (1899), vol. 2, ch. XI paras 9-10, pp. 386-387:
# survivors of 100 conceptions at 6, 16, ..., 76 are 64, 40, 25, 16, 10, 6, 3, 1, and 0 at
# "eighty [six]" (Hull's bracket); Nightingale (1858), pp. 33-34.
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402
from fractions import Fraction as F  # noqa: E402
import math  # noqa: E402


def r(x, nd):
    """Round half up from the exact value (Fraction or int)."""
    q = Decimal(1).scaleb(-nd)
    return float((Decimal(x.numerator) / Decimal(x.denominator)).quantize(q, rounding=ROUND_HALF_UP)) \
        if isinstance(x, F) else float(Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP))


rev = {}
# Problem 1: Snow's comparison as a rate ratio with its uncertainty, the excess deaths, and the
# counts the printed 59 would need.
d_sv, h_sv, d_lb, h_lb, d_rl, h_rl = 1263, 40046, 98, 26107, 1422, 256423
rr = F(d_sv, h_sv) / F(d_lb, h_lb)
se_log = math.sqrt(1 / d_sv + 1 / d_lb)          # deaths as Poisson counts, houses fixed
lo, hi = math.exp(math.log(rr) - 1.959964 * se_log), math.exp(math.log(rr) + 1.959964 * se_log)
expected_sv = F(h_sv * d_lb, h_lb)               # S&V deaths at Lambeth's rate
excess = d_sv - expected_sv
deaths_for_59 = F(59 * h_rl, 10000)
houses_for_59 = F(d_rl * 10000, 59)
rr_sv_rest = F(d_sv, h_sv) / F(d_rl, h_rl)
rr_lb_rest = F(d_lb, h_lb) / F(d_rl, h_rl)
rev['snow'] = {'rr': float(rr), 'se_log_rr': se_log, 'ci': (lo, hi), 'expected_sv_at_lambeth_rate': float(expected_sv),
               'excess': float(excess), 'deaths_for_59': float(deaths_for_59), 'houses_for_59': float(houses_for_59),
               'rr_sv_rest': float(rr_sv_rest), 'rr_lb_rest': float(rr_lb_rest)}
print(f'Snow: rate ratio {float(rr):.3f}, SE(log) {se_log:.4f}, 95% CI {lo:.2f} to {hi:.2f}; '
      f'expected S&V deaths at Lambeth rate {float(expected_sv):.1f}, excess {float(excess):.1f}; '
      f'59 needs {float(deaths_for_59):.1f} deaths or {float(houses_for_59):.0f} houses; '
      f'S&V/rest {float(rr_sv_rest):.2f}, Lambeth/rest {float(rr_lb_rest):.2f}')
assert r(rr, 2) == 8.40 and r(F(d_sv * 10000, h_sv), 1) == 315.4 and r(F(d_rl * 10000, h_rl), 1) == 55.5
assert round(se_log, 3) == 0.105 and round(lo, 2) == 6.84 and round(hi, 2) == 10.32
# exact conditional interval: given the 1,361 deaths in the two companies' houses, the number in
# Southwark and Vauxhall houses is binomial with p = RR h_sv / (RR h_sv + h_lb); Clopper-Pearson
# limits for p are transformed to the rate ratio.
from scipy.stats import beta as _beta  # noqa: E402
_n = d_sv + d_lb
_pl = _beta.ppf(0.025, d_sv, _n - d_sv + 1)
_pu = _beta.ppf(0.975, d_sv + 1, _n - d_sv)
ex_lo, ex_hi = _pl / (1 - _pl) * h_lb / h_sv, _pu / (1 - _pu) * h_lb / h_sv
rev['snow']['exact_ci'] = (ex_lo, ex_hi)
print(f'Snow: exact conditional 95% CI {ex_lo:.2f} to {ex_hi:.2f}')
assert round(ex_lo, 2) == 6.84 and round(ex_hi, 2) == 10.43
assert r(expected_sv, 1) == 150.3 and r(excess, 0) == 1113
assert r(deaths_for_59, 0) == 1513 and r(houses_for_59, -3) == 241000
assert r(rr_sv_rest, 2) == 5.69 and r(rr_lb_rest, 2) == 0.68

# Problem 2: is Graunt's survivor table the geometric interpolation he describes?
ages = [0, 6, 16, 26, 36, 46, 56, 66, 76, 86]
graunt = [100, 64, 40, 25, 16, 10, 6, 3, 1, 0]
ratio = (1 / 64) ** (1 / 7)                       # six mean proportionals between 64 and 1
geo = [100] + [64 * ratio ** k for k in range(8)] + [0]
dec_ratios = [F(graunt[i + 1], graunt[i]) for i in range(1, 8)]
g_deaths = [graunt[i] - graunt[i + 1] for i in range(len(graunt) - 1)]
assert g_deaths == [36, 24, 15, 9, 6, 4, 3, 2, 1]   # his column of deaths, p. 386


def e0(s):
    # person-years lived from conception, linear between the tabulated ages, per head of 100
    tot = F(0)
    for i in range(len(ages) - 1):
        tot += (F(s[i]) + F(s[i + 1])) / 2 * (ages[i + 1] - ages[i])
    return tot / 100


e_graunt = e0(graunt)
e_geo = e0([F(x).limit_denominator(10 ** 9) for x in geo])
rev['graunt'] = {'ratio_geometric': ratio, 'geometric': geo, 'decade_ratios': [float(x) for x in dec_ratios],
                 'e0_graunt': float(e_graunt), 'e0_geometric': float(e_geo)}
print('Graunt: geometric ratio %.4f; geometric survivors %s' % (ratio, [round(x, 1) for x in geo[1:9]]))
print('Graunt: his decade ratios %s; expectation from conception %.2f years (geometric %.2f)'
      % ([round(float(x), 3) for x in dec_ratios], float(e_graunt), float(e_geo)))
assert round(ratio, 4) == 0.5520
assert [round(x, 1) for x in geo[1:9]] == [64.0, 35.3, 19.5, 10.8, 5.9, 3.3, 1.8, 1.0]
assert [r(x, 3) for x in dec_ratios] == [0.625, 0.625, 0.64, 0.625, 0.6, 0.5, 0.333]
assert r(64 * F(5, 8) ** 7, 1) == 2.4
assert e_graunt == F(1822, 100) and round(float(e_geo), 2) == 15.88

# Problem 3: Nightingale's denominator.
assert r(F(zymotic, disease), 3) == 0.896 and r(F(zymotic, deaths), 3) == 0.833
assert disease - zymotic == 521 and r(F(disease, wounds), 1) == 13.4
rev['nightingale'] = {'non_zymotic_disease': disease - zymotic}
out['review'] = rev

# ---- Fix round (Dec 2026): asserts for numbers the page states, and a page check ------------
_ratio_printed = F(315, 37)
assert _n == 1361
assert r(F(d_lb * 10000, h_lb), 1) == 37.5
assert r(_ratio_printed, 2) == 8.51 and r(F(snow['ratio_printed']).limit_denominator(10 ** 6), 2) == 8.51
assert int(snow['Southwark and Vauxhall']['recomputed_rate']) == 315 and int(snow['Lambeth']['recomputed_rate']) == 37
assert int(snow['Rest of London']['recomputed_rate']) != 59
print(f'Fix round: deaths in the two companies\' houses {_n}; Lambeth recomputed {r(F(d_lb * 10000, h_lb), 1)}; '
      f'printed-rate ratio {r(_ratio_printed, 2)}')
_page = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'app', 'content', 'library',
                     'history-of-data-science.md')
if os.path.exists(_page):
    _text = open(_page, encoding='utf-8').read()
    _on_page = ['8.40', '6.84 to 10.32', '10.43', '315.4', '37.5', '55.5', '8.51', '1,361', '150.3', '1,113',
                '1{,}513', '241{,}000', '5.69', '0.68', '0.552', '35.3, 19.5, 10.8, 5.9, 3.3 and 1.8',
                '0.625, 0.625, 0.64, 0.625, 0.6, 0.5 and 0.333', '2.4', '1{,}822', '18.22', '15.88',
                '0.896', '0.833', '89.6%', '83.3%', '13.4', '0.105']
    _missing = [v for v in _on_page if v not in _text]
    assert not _missing, _missing
    print(f'Fix round: page check, {len(_on_page)} values found on the page')

save('history-of-data-science', out)
