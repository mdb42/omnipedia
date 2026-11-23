"""Numbers for the Library article data-visualization-tools.

1. The data for the grammar-of-graphics figure: counts of the four blood pressure categories of
   the 2017 ACC/AHA guideline among NHANES 2017-2018 adults aged 40 to 59 (exploredata.adults(),
   descdata.bp_category), the same counts as in data-visualization-best-practices.
2. File sizes of one scatter plot of 5,247 points (systolic pressure against age) saved by
   matplotlib as vector SVG, as SVG with the points rasterized, and as PNG, to show what the
   choice of output format costs. Sizes depend slightly on the matplotlib version; the script
   prints the version it ran with.
Deterministic. Writes data/data-visualization-tools.json.

Run: python tools/experiments/data-science/data-visualization-tools.py
"""
import io
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dsdata import jsonable, save  # noqa: E402
import exploredata as ed  # noqa: E402

out = {}
A = ed.adults().dropna(subset=['sbp', 'dbp'])
m = ((A.age >= 40) & (A.age <= 59)).to_numpy()
cat = ed.descdata.bp_category(A.sbp, A.dbp)[m]
cnt = np.bincount(cat, minlength=4)
print('== 1. Ages 40-59, BP categories:', dict(zip(ed.descdata.BPCAT, cnt.tolist())), 'n', int(cnt.sum()),
      'shares', np.round(cnt / cnt.sum(), 4).tolist())
out['bp'] = dict(names=ed.descdata.BPCAT, counts=cnt)

print('== 2. One scatter plot, three formats')
import matplotlib  # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
P = ed.adults()[['age', 'sbp']].dropna()
sizes = {}
for name, kw in (('svg', dict(format='svg')), ('svg, points rasterized', dict(format='svg', dpi=150)),
                 ('png, 150 dpi', dict(format='png', dpi=150))):
    plt.rcParams['svg.hashsalt'] = 'omnipedia'
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.scatter(P.age, P.sbp, s=4, alpha=0.3, rasterized='rasterized' in name)
    buf = io.BytesIO()
    fig.savefig(buf, metadata={'Date': None} if 'svg' in name else None, **kw)
    plt.close(fig)
    sizes[name] = len(buf.getvalue())
    print(f'  {name:24s} {sizes[name] / 1024:8.1f} KB')
print(f'  points {len(P)}; matplotlib {matplotlib.__version__}')
out['sizes'] = sizes
save('data-visualization-tools', jsonable(out))

# ------------------------------------------------------------------ review pass
print('\n== Review pass (Nov 2026)')
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rh(x, nd):
    q = Decimal(1).scaleb(-nd)
    return float(Decimal(repr(float(x))).quantize(q, rounding=ROUND_HALF_UP))


# Numbers on the page, asserted (matplotlib version printed above).
print(f'  matplotlib {matplotlib.__version__}')
assert len(P) == 5247 and int(cnt.sum()) == 1578
if matplotlib.__version__ == '3.10.1':
    assert rh(sizes['svg'] / 1024, 0) == 763 and rh(sizes['png, 150 dpi'] / 1024, 0) == 120
    assert rh(sizes['svg, points rasterized'] / 1024, 0) == 107

# Worked problem 1: how the file size grows with the number of points.
ns = [0, 1000, 2000, 4000, 5247]
grow = {}
for name, kw in (('svg', dict(format='svg')), ('svg, points rasterized', dict(format='svg', dpi=150))):
    row = []
    for k in ns:
        plt.rcParams['svg.hashsalt'] = 'omnipedia'
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.scatter(P.age[:k], P.sbp[:k], s=4, alpha=0.3, rasterized='rasterized' in name)
        ax.set_xlim(15, 82)
        ax.set_ylim(65, 245)
        buf = io.BytesIO()
        fig.savefig(buf, metadata={'Date': None}, **kw)
        plt.close(fig)
        row.append(len(buf.getvalue()))
    grow[name] = row
    print(f'  WP1: {name:24s} bytes at n = {ns}: {row}')
v = grow['svg']
slope = (v[-1] - v[0]) / ns[-1]
# linearity: each increment per point within 1% of the overall slope
incs = [(v[i + 1] - v[i]) / (ns[i + 1] - ns[i]) for i in range(len(ns) - 1)]
print(f'    vector SVG: {slope:.1f} bytes per point overall; per-step {[round(x, 1) for x in incs]}')
assert all(abs(x / slope - 1) < 0.01 for x in incs)
r_ = grow['svg, points rasterized']
print(f'    rasterized: from {r_[0]} to {r_[-1]} bytes')
wp1 = dict(slope=rh(slope, 0), empty=rh(v[0] / 1024, 0), r0=rh(r_[0] / 1024, 0), r1=rh(r_[-1] / 1024, 0))
print('    rounded', wp1)

# Worked problem 2: a statistic computed before or after a log transformation.
crp = ed.adults().crp.dropna().to_numpy()
m_raw = crp.mean()
m_log = np.log10(crp).mean()
print(f'  WP2: mean CRP {m_raw:.3f} mg/L, log10 of it {np.log10(m_raw):.3f}; mean of log10 CRP {m_log:.3f}, '
      f'back-transformed {10 ** m_log:.3f} mg/L')
# location-scale invariance of the mean and the median, and its failure for the log
x0 = crp[:50]
for f_, nm in ((np.mean, 'mean'), (np.median, 'median')):
    assert abs(f_(x0 + 3.0) - (f_(x0) + 3.0)) < 1e-9 and abs(f_(2.5 * x0) - 2.5 * f_(x0)) < 1e-9
wp2 = (rh(m_raw, 3), rh(np.log10(m_raw), 3), rh(m_log, 3), rh(10 ** m_log, 2))
print('    rounded', wp2)

# Worked problem 3: what area shows in a pie, a bullseye and a coxcomb (ages 40 to 59).
s = cnt / cnt.sum()
ang = 360 * s
C = np.cumsum(s)
bull = np.diff(np.concatenate([[0], C ** 2]))          # ring areas with radius = cumulative share, normal innermost
cox = s ** 2 / (s ** 2).sum()                           # equal angles, radius proportional to the share
print('  WP3: shares', np.round(s, 4).tolist(), 'pie angles', np.round(ang, 1).tolist())
print('    bullseye area shares', np.round(bull, 4).tolist(), '; coxcomb area shares', np.round(cox, 4).tolist())
assert abs(bull.sum() - 1) < 1e-12 and abs(cox.sum() - 1) < 1e-12
# with the radius proportional to the square root of the share, the coxcomb's areas are the shares again
assert np.allclose(np.sqrt(s) ** 2 / (np.sqrt(s) ** 2).sum(), s)
wp3 = dict(ang=[rh(a_, 1) for a_ in ang], bull=[rh(b_, 3) for b_ in bull], cox=[rh(c_, 3) for c_ in cox])
print('    rounded', wp3)
assert wp1 == {'slope': 146.0, 'empty': 14.0, 'r0': 14.0, 'r1': 109.0}
assert [rh(x, 1) for x in incs] == [146.2, 145.5, 145.5, 145.6]
assert wp2 == (4.17, 0.62, 0.312, 2.05)
assert wp3 == {'ang': [129.6, 52.2, 93.3, 84.9], 'bull': [0.13, 0.126, 0.329, 0.416],
               'cox': [0.474, 0.077, 0.246, 0.203]}
assert rh(cox.max() / cox.min(), 1) == 6.2 and rh(s.max() / s.min(), 1) == 2.5
print('  review-pass asserts passed')

print('== Review corrections (Nov 2026)')
last_step = (r_[-1] - r_[-2]) / (ns[-1] - ns[-2])
print(f'  rasterized file, last step: {last_step:.2f} bytes a point')
assert rh(last_step, 1) == 9.6
print('  correction asserts passed')
