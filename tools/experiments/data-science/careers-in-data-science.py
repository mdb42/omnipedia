"""Numbers for the Library article careers-in-data-science. No downloads: every input is a figure
published by the U.S. Bureau of Labor Statistics (BLS), typed in below with its source, and the
script only does the arithmetic and checks it.

Sources, read 23 November 2026:
- Occupational Outlook Handbook (OOH), Data scientists, https://www.bls.gov/ooh/math/data-scientists.htm,
  last modified 27 August 2026 (the 2025-35 edition): 275,600 jobs in 2025, +35% (+95,400) to 2035,
  about 24,800 openings a year, median pay 120,230 dollars (May 2025).
- Earlier editions of the same page, read from the Internet Archive's copies (snapshots of
  31 May 2024, 14 January 2025 and 28 November 2025; pages last modified 17 April 2024, 29 August 2024
  and 28 August 2025):
    2022-32: 168,900 jobs in 2022, +35% (+59,400), 17,700 openings a year;
    2023-33: 202,900 jobs in 2023, +36% (+73,100), 20,800 openings a year;
    2024-34: 245,900 jobs in 2024, +34% (+82,500), 23,400 openings a year.
- Occupational Employment and Wage Statistics (OEWS), May 2025 (released 15 May 2026), SOC 15-2051
  Data scientists, through the BLS public data API (series OEUN0000000000000152051dd): employment
  262,440; annual mean wage 126,800; annual wage percentiles 10th 67,240, 25th 85,660, median 120,230,
  75th 158,880, 90th 199,130. All occupations (00-0000): median 50,980, mean 69,770.
  OEWS "does not include the self-employed" (bls.gov/oes/oes_emp.htm); the Employment Projections
  matrix behind the OOH adds self-employed workers from the Current Population Survey
  (bls.gov/emp/documentation/data-overview.htm, last modified 27 August 2026).

Run: python tools/experiments/data-science/careers-in-data-science.py
"""
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import save  # noqa: E402


def r(x, nd):
    """Round half up from an exact Fraction."""
    q = Decimal(1).scaleb(-nd)
    return float((Decimal(x.numerator) / Decimal(x.denominator)).quantize(q, rounding=ROUND_HALF_UP))


out = {}
print('\n== Review pass (Nov 2026)')

# Problem 1: what the 2025-35 projection says per year.
jobs, change, openings = 275600, 95400, 24800
end = jobs + change
annual = (end / jobs) ** (1 / 10) - 1
growth_per_year = F(change, 10)
replace = openings - growth_per_year
out['projection'] = {'jobs_2025': jobs, 'jobs_2035': end, 'pct': float(F(change, jobs)), 'annual_rate': annual,
                     'growth_openings_per_year': float(growth_per_year), 'replacement_per_year': float(replace),
                     'replacement_share': float(replace / openings)}
print(f'2025-35: {jobs:,} -> {end:,} ({float(F(change, jobs)):.4f}); {annual:.4f} a year compounded; of '
      f'{openings:,} openings a year, {float(growth_per_year):,.0f} from growth and {float(replace):,.0f} '
      f'({float(replace / openings):.3f}) from replacement')
assert end == 371000 and r(F(change, jobs) * 100, 1) == 34.6 and round(annual * 100, 2) == 3.02
assert growth_per_year == 9540 and replace == 15260 and r(replace / openings * 100, 1) == 61.5

# Problem 2: four editions of the projection.
eds = [(2022, 168900, 59400, 35, 17700), (2023, 202900, 73100, 36, 20800),
       (2024, 245900, 82500, 34, 23400), (2025, 275600, 95400, 35, 24800)]
for y, j, c, pct, o in eds:
    assert r(F(c, j) * 100, 0) == pct, (y, F(c, j))
base_growth = [r(F(eds[i + 1][1], eds[i][1]) * 100 - 100, 1) for i in range(3)]
first = eds[0]
path_2025 = first[1] * ((first[1] + first[2]) / first[1]) ** (3 / 10)   # the 2022-32 path, compounded, at 2025
out['editions'] = {'base_growth_pct': base_growth, 'proj_2032_from_2022': first[1] + first[2],
                   'path_2025_from_2022_edition': path_2025, 'actual_2025': jobs,
                   'ratio_actual_to_path': jobs / path_2025}
print(f'base-year estimates grew {base_growth} % from one edition to the next; the 2022-32 edition projected '
      f'{first[1] + first[2]:,} for 2032 and, compounded, {path_2025:,.0f} for 2025, against {jobs:,} '
      f'({jobs / path_2025:.3f} times)')
assert base_growth == [20.1, 21.2, 12.1] and first[1] + first[2] == 228300
assert round(path_2025, -2) == 184900 and round(jobs / path_2025, 2) == 1.49

# Problem 3: two BLS counts and the shape of the pay distribution (OEWS May 2025).
oews_emp, mean, p10, p25, p50, p75, p90 = 262440, 126800, 67240, 85660, 120230, 158880, 199130
gap = jobs - oews_emp
bowley = F(p75 + p25 - 2 * p50, p75 - p25)
out['oews'] = {'employment': oews_emp, 'gap_to_ooh': gap, 'gap_share': float(F(gap, jobs)), 'mean': mean,
               'median': p50, 'p10': p10, 'p25': p25, 'p75': p75, 'p90': p90, 'iqr': p75 - p25,
               'bowley': float(bowley), 'p90_p10': float(F(p90, p10)), 'all_median': 50980, 'all_mean': 69770}
print(f'OOH {jobs:,} vs OEWS {oews_emp:,}: gap {gap:,} ({float(F(gap, jobs)):.3f}); mean {mean:,} > median {p50:,}; '
      f'IQR {p75 - p25:,}; Bowley skewness {float(bowley):.3f}; 90th/10th {float(F(p90, p10)):.2f}; '
      f'upper half of the middle {p75 - p50:,} vs lower {p50 - p25:,}')
assert mean - p50 == 6570 and 2 * p50 == 240460
assert gap == 13160 and r(F(gap, jobs) * 100, 1) == 4.8
assert p75 - p25 == 73220 and p75 - p50 == 38650 and p50 - p25 == 34570
assert r(bowley, 3) == 0.056 and r(F(p90, p10), 2) == 2.96 and r(F(p50, 50980), 2) == 2.36

# Fix round (Dec 2026): the opening's ranges and the comparisons the page states in words.
pcts = [e[3] for e in eds]
growth_exact = [F(eds[i + 1][1], eds[i][1]) * 100 - 100 for i in range(3)]
print(f'fix round: projected change {min(pcts)} to {max(pcts)}% across editions; base-year rises '
      f'{float(min(growth_exact)):.1f} to {float(max(growth_exact)):.1f}%; 2025 estimate {jobs:,} vs 2032 level of the '
      f'2022-32 edition {first[1] + first[2]:,}; openings from turnover {float(replace):,.0f} vs growth {float(growth_per_year):,.0f}')
assert (min(pcts), max(pcts)) == (34, 36)
assert r(min(growth_exact), 0) == 12 and r(max(growth_exact), 0) == 21
assert jobs > first[1] + first[2] and replace > growth_per_year

save('careers-in-data-science', out)
