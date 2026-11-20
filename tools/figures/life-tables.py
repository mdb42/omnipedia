"""Figures for the library article life-tables. Reads tools/experiments/statistics/data/life-tables.json
(written by tools/experiments/statistics/life-tables.py). Run with the system Python (matplotlib)."""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, plt, save

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'life-tables.json').read_text())

m_ours = np.array(D['m_ours'])
m_nchs = np.array(D['m_nchs'])
q_ours = np.array(D['q_ours'])
q_nchs = np.array(D['q_nchs'])

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.0, 3.9))
ages = np.arange(85)
ax1.semilogy(np.arange(101), m_nchs, color=C.series[1], lw=1.8, label='NCHS 2019 table')
ax1.semilogy(ages, m_ours, color=C.series[0], lw=1.2, ls='--', label='WONDER rates')
ax1.hlines(D['M85'], 85, 100, color=C.series[0], lw=1.6, ls='--')
ax1.annotate('one rate\nfor 85+', xy=(93, D['M85']), xytext=(66, 0.3), color=C.series[0], fontsize=10,
             arrowprops=dict(arrowstyle='-', color=C.series[0], lw=0.8))
ax1.text(30, 2.5e-3, 'WONDER\nrates', color=C.series[0], fontsize=10)
ax1.text(52, 2.2e-4, 'NCHS\ntable', color=C.series[1], fontsize=10)
ax1.set_xlabel('age (years)')
ax1.set_ylabel('death rate per person-year')
ax1.set_title('Death rates by age, 2019')
ax1.set_xlim(0, 100)

l_ours = np.array(D['l_ours'])
l_nchs = np.array(D['l_nchs'])
r = l_ours[:86] / l_nchs[:86]
ax2.plot(np.arange(86), r, color=C.series[0], lw=1.8)
ax2.axhline(1.0, color=C.muted, lw=0.8)
ax2.axvspan(66, 85, color=C.surface2, zorder=0)
ax2.text(42, 1.011, 'Medicare\nblend from\nage 66', color=C.muted, fontsize=10)
ax2.set_ylim(0.995, 1.02)
ax2.set_xlim(0, 85)
ax2.set_xlabel('age (years)')
ax2.set_ylabel('ratio of survivors $l_x$')
ax2.set_title('Survivors: WONDER-based over NCHS')
fig.tight_layout()
save(fig, 'life-tables', 'death-rates-2019.svg')
