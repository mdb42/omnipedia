"""Figures for the library article censoring-and-survival-functions. Reads
tools/experiments/statistics/data/censoring-and-survival-functions.json (written by
tools/experiments/statistics/censoring-and-survival-functions.py). Run with the system Python (matplotlib)."""
import json
from pathlib import Path

import numpy as np

from wikifig import C, plt, save

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' /
                'censoring-and-survival-functions.json').read_text())

# Figure 1: NHANES 2017-2018, three answers from the same data
fig, ax = plt.subplots(figsize=(7.0, 3.9))
t = np.array(D['t'])
ax.fill_between(t, D['lo'], D['hi'], step='post', color=C.surface2, zorder=0)
ax.step(t, D['hi'], where='post', color=C.series[1], lw=1.6)
ax.step(t, D['km'], where='post', color=C.series[0], lw=2.0)
ax.step(t, D['lo'], where='post', color=C.series[3], lw=1.4)
ax.step(t, D['asevent'], where='post', color=C.series[2], lw=1.6, ls='--')
ax.text(0.5, 1.04, 'deaths so far over everyone (upper bound)', color=C.series[1], fontsize=10)
ax.annotate('product-limit estimate\n(independent censoring)', xy=(30, D['km'][30]), xytext=(16, 0.84),
            color=C.series[0], fontsize=10, arrowprops=dict(arrowstyle='-', color=C.series[0], lw=0.8))
ax.text(4, 0.12, 'censoring counted as death (dashed)', color=C.series[2], fontsize=10)
ax.annotate('sharp lower bound', xy=(31, D['lo'][31]), xytext=(29, 0.50), color=C.series[3], fontsize=10,
            arrowprops=dict(arrowstyle='-', color=C.series[3], lw=0.8))
ax.text(22, 0.64, 'every value consistent\nwith the data', color=C.muted, fontsize=10)
ax.set_xlim(0, 37)
ax.set_ylim(0, 1.12)
ax.set_xlabel('months since the examination')
ax.set_ylabel('estimated probability alive')
ax.set_title('NHANES 2017-2018 adults, followed to December 31, 2019')
fig.tight_layout()
save(fig, 'censoring-and-survival-functions', 'nhanes-2017-bounds.svg')

# Figure 2: Tsiatis's example
fig, ax = plt.subplots(figsize=(7.0, 3.6))
ts = np.array(D['ts_t'])
ax.plot(ts, D['ts_net'], color=C.series[0], lw=2.0)
ax.plot(ts, D['ts_ind'], color=C.series[1], lw=2.0, ls='--')
ax.text(14, 0.30, 'true survival of $T$: $e^{-0.1t}$', color=C.series[0], fontsize=10)
ax.annotate('answer under independence: $e^{-0.1t - 0.01t^2}$', xy=(8, float(np.exp(-0.8 - 0.64))),
            xytext=(10.5, 0.55), color=C.series[1], fontsize=10,
            arrowprops=dict(arrowstyle='-', color=C.series[1], lw=0.8))
ax.set_xlim(0, 30)
ax.set_ylim(0, 1.02)
ax.set_xlabel('time')
ax.set_ylabel('probability $T > t$')
ax.set_title('Same observable data, two survival functions')
fig.tight_layout()
save(fig, 'censoring-and-survival-functions', 'tsiatis-example.svg')
