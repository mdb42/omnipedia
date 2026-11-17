"""Figure for /library/differential-entropy.

quantized.svg, two panels. Left: the 5,247 NHANES systolic pressures in bins of 4 mm Hg, as a
density, with the normal density of the same mean and variance. Right: entropy of the binned values
plus log2 of the bin width, for the data and for that normal density, by bin width.

Run with the system python (NumPy, pandas, matplotlib):  python tools/figures/differential-entropy.py
Reads tools/experiments/statistics/data/differential-entropy.json, written by
tools/experiments/statistics/differential-entropy.py (run that first), and loads the pressures with
tools/experiments/applied-statistics/statdata.py.
"""
import json
import math
import os
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'applied-statistics'))
from wikifig import plt, C, new, save  # noqa: E402,F401
import statdata as sd  # noqa: E402

SLUG = 'differential-entropy'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))
x = sd.nhanes_adults().sbp.to_numpy()
n = len(x)
mean = math.fsum(x.tolist()) / n
sdev = math.sqrt(math.fsum((v - mean) ** 2 for v in x.tolist()) / n)

fig, (ax1, ax2) = new(7.6, 3.9, ncols=2, gridspec_kw={'wspace': 0.32})
c = Counter(np.floor(x / 4).astype(int).tolist())
ks = sorted(c)
ax1.bar([4 * k + 2 for k in ks], [c[k] / n / 4 for k in ks], width=4, color=C.series[0], edgecolor=C.bg, linewidth=0.4)
g = np.linspace(60, 245, 400)
ax1.plot(g, np.exp(-0.5 * ((g - mean) / sdev) ** 2) / (sdev * math.sqrt(2 * math.pi)), color=C.series[1], ls='--')
ax1.text(151, 0.0195, 'normal density,\nsame mean\nand variance', color=C.series[1], fontsize=11, va='top')
ax1.text(176, 0.0062, 'pressures in\n4 mm Hg bins', color=C.series[0], fontsize=11, va='bottom')
ax1.set_xlabel('systolic pressure (mm Hg)')
ax1.set_ylabel('density (per mm Hg)')
ax1.set_xlim(60, 245)
ax1.grid(axis='x', visible=False)

rows = d['sbp']
ds = [r['delta'] for r in rows]
ax2.plot(ds, [r['sumnormal'] for r in rows], color=C.series[1], marker='s', ls='--')
ax2.plot(ds, [r['sum'] for r in rows], color=C.series[0], marker='o')
ax2.axhline(d['sbp_gauss'], color=C.muted, lw=1, ls=':')
ax2.text(1.0, d['sbp_gauss'] - 0.015, f'h of the normal, {d["sbp_gauss"]:.2f} bits', color=C.muted, fontsize=11, va='top')
ax2.text(1.0, 6.41, 'normal density, binned', color=C.series[1], fontsize=11)
ax2.text(2.6, 6.2, 'the 5,247 pressures', color=C.series[0], fontsize=11)
ax2.set_xscale('log', base=2)
ax2.set_xticks(ds)
ax2.set_xticklabels([str(v) for v in ds])
ax2.set_xlabel('bin width Δ (mm Hg)')
ax2.set_ylabel('H of binned values + log₂ Δ (bits)')
ax2.set_ylim(6.1, 6.56)
ax2.grid(axis='x', visible=False)
if PNG:
    fig.savefig(Path(PNG) / 'quantized.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'quantized.svg')
