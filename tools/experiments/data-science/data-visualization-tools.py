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
