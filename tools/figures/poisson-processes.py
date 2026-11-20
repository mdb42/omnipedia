"""Figure for the library article `poisson-processes`: the earthquake catalog against the Poisson process.

Reads tools/experiments/statistics/data/usgs-m6-1975-2024.csv (USGS ComCat, magnitude 6 and over,
1975-2024; see build_usgs_earthquakes.py). System Python (matplotlib, NumPy, SciPy). Writes
app/static/wiki/poisson-processes/earthquake-tests.svg.

Left: events per calendar year for magnitude 6 and over and 7 and over, each with the band in which a
Poisson count with the observed mean falls with probability 0.95 (2.5% and 97.5% quantiles).
Right: the share of gaps between successive magnitude-7 events shorter than x days, against the
exponential distribution with the observed rate, for gaps up to 10 days.
"""
import csv
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy import stats

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'usgs-m6-1975-2024.csv'

rows = list(csv.DictReader(DATA.read_text(encoding='ascii').splitlines()))
ep = np.array([int(r['epoch']) for r in rows], dtype=np.int64)
mag = np.array([float(r['mag']) for r in rows])
YEARS = [int(datetime(y, 1, 1, tzinfo=timezone.utc).timestamp()) for y in range(1975, 2026)]
T0, T1 = YEARS[0], YEARS[-1]
yrs = np.arange(1975, 2025)

fig, (a1, a2) = new(width=7.4, height=3.6, ncols=2)
for k, (sel, label) in enumerate(((mag >= 6, 'magnitude 6+'), (mag >= 7, 'magnitude 7+'))):
    yc = np.histogram(ep[sel], bins=YEARS)[0]
    m = yc.mean()
    lo, hi = stats.poisson.ppf(0.025, m), stats.poisson.ppf(0.975, m)
    col = C.series[k]
    a1.fill_between([1974.5, 2024.5], lo, hi, color=col, alpha=0.18, linewidth=0)
    a1.plot(yrs, yc, color=col, marker='o' if k else 's', markersize=3, linewidth=1)
    a1.text(1976, hi * 1.25, label, color=col, ha='left', va='bottom', fontsize=10)
a1.set_yscale('log')
a1.set_ylim(4, 600)
a1.set_xlim(1974, 2025)
a1.set_xlabel('year')
a1.set_ylabel('events in the year')
a1.set_title('Counts per year and Poisson 95% bands', fontsize=11)

sel = mag >= 7
d = (ep[sel] - T0) / 86400
gaps = np.diff(d)
rate = sel.sum() / ((T1 - T0) / 86400)
x = np.linspace(0, 10, 401)
emp = np.array([(gaps < v).mean() for v in x])
a2.plot(x, emp, color=C.series[1], linewidth=1.6, drawstyle='steps-post')
a2.plot(x, 1 - np.exp(-rate * x), color=C.muted, linewidth=1.2, linestyle='--')
a2.text(6.2, emp[-1] + 0.003, 'observed gaps', color=C.series[1], fontsize=10, va='bottom')
a2.text(6.2, 1 - np.exp(-rate * 6.2) - 0.012, 'exponential', color=C.muted, fontsize=10, va='top')
a2.set_xlim(0, 10)
a2.set_ylim(0, 0.42)
a2.set_xlabel('gap shorter than (days)')
a2.set_ylabel('share of gaps')
a2.set_title('Magnitude 7+: short gaps', fontsize=11)
fig.tight_layout()
save(fig, 'poisson-processes', 'earthquake-tests.svg')
