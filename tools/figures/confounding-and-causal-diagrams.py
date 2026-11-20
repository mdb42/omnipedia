"""Figures for the library article confounding-and-causal-diagrams.

System Python (matplotlib). Reads tools/experiments/statistics/data/confounding-and-causal-diagrams.json and
confounding-and-causal-diagrams-berkson.npz, written by the article's experiment script.

    python tools/figures/confounding-and-causal-diagrams.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, plt, save  # noqa: E402
from netdiagram import blank, edge, node  # noqa: E402

SLUG = 'confounding-and-causal-diagrams'
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'

# ---------------------------------------------------------------- 1. the running diagram and the M-structure
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.3))
ax = axes[0]
blank(ax, (-0.6, 4.6), (-0.9, 3.1))
pos = {'Age': (2.0, 2.5), 'W': (0.3, 0.6), 'B': (2.0, -0.2), 'Y': (3.7, 0.6)}
lab = {'Age': 'Age', 'W': '$W$', 'B': '$B$', 'Y': '$Y$'}
kind = {'Age': C.series[1], 'W': C.series[0], 'B': C.series[2], 'Y': C.series[0]}
for k, (x, y) in pos.items():
    node(ax, x, y, lab[k], kind=kind[k], r=0.36, fs=11)
for a, b in [('Age', 'W'), ('Age', 'Y'), ('W', 'Y'), ('W', 'B'), ('B', 'Y')]:
    edge(ax, pos[a], pos[b], color=C.text)
ax.text(2.0, -0.85, 'B: body mass index', ha='center', fontsize=10, color=C.muted)
ax.text(0.3, 1.25, 'smoking\nhistory', ha='center', fontsize=10, color=C.muted)
ax.text(3.7, 1.2, 'diabetes', ha='center', fontsize=10, color=C.muted)
ax.set_title('The running diagram', fontsize=12)

ax = axes[1]
blank(ax, (-0.6, 4.6), (-0.9, 3.1))
pos = {'U1': (0.6, 2.5), 'U2': (3.4, 2.5), 'M': (2.0, 1.2), 'W': (0.3, -0.2), 'Y': (3.7, -0.2)}
lab = {'U1': '$U_1$', 'U2': '$U_2$', 'M': '$M$', 'W': '$W$', 'Y': '$Y$'}
for k, (x, y) in pos.items():
    unmeasured = k in ('U1', 'U2')
    node(ax, x, y, lab[k], kind=C.muted if unmeasured else (C.series[2] if k == 'M' else C.series[0]),
         r=0.36, fs=11, ls='--' if unmeasured else '-')
for a, b in [('U1', 'W'), ('U1', 'M'), ('U2', 'M'), ('U2', 'Y'), ('W', 'Y')]:
    edge(ax, pos[a], pos[b], color=C.text)
ax.text(2.0, -0.85, 'dashed: unmeasured', ha='center', fontsize=10, color=C.muted)
ax.set_title('The M-structure', fontsize=12)
save(fig, SLUG, 'smoking-and-m.svg')

# ---------------------------------------------------------------- 2. the smoking ratios
d = json.loads((DATA / 'confounding-and-causal-diagrams.json').read_text(encoding='utf-8'))
rows = [
    ('Crude (no adjustment)', d['crude_rr']),
    ('Standardized: former smokers’ ages', d['std_rr']['former']),
    ('Mantel–Haenszel', d['mh_rr']),
    ('Standardized: all adults’ ages', d['std_rr']['all']),
    ('Standardized: never smokers’ ages', d['std_rr']['never']),
    ('Age 60 and over', d['stratum_rr'][2]),
    ('Age 40–59', d['stratum_rr'][1]),
    ('Age 18–39', d['stratum_rr'][0]),
]
fig, ax = new(7.2, 3.6)
ys = np.arange(len(rows))[::-1]
lo, hi = min(d['stratum_rr']), max(d['stratum_rr'])
ax.axvspan(lo, hi, color=C.surface2, zorder=0)
for y, (name, v) in zip(ys, rows):
    col = C.series[1] if name.startswith('Crude') else (C.series[2] if name.startswith('Age') else C.series[0])
    mk = 's' if name.startswith('Age') else 'o'
    ax.plot([1, v], [y, y], color=C.grid, lw=1.2, zorder=1)
    ax.plot([v], [y], marker=mk, color=col, ms=8, zorder=3, ls='none')
    ax.text(v + 0.02, y, f'{v:.3f}', va='center', fontsize=10, color=C.text)
ax.set_yticks(ys)
ax.set_yticklabels([r[0] for r in rows])
ax.set_xlim(1.0, 1.9)
ax.set_xlabel('Risk ratio of diagnosed diabetes, former against never smokers')
ax.text((lo + hi) / 2, len(rows) - 0.45, 'range of the age-specific ratios', ha='center', fontsize=10,
        color=C.muted)
ax.grid(axis='y', visible=False)
ax.set_ylim(-0.6, len(rows) - 0.2)
save(fig, SLUG, 'simpson.svg')

# ---------------------------------------------------------------- 3. Berkson
z = np.load(DATA / 'confounding-and-causal-diagrams-berkson.npz')
x, y, a = z['x'], z['y'], float(z['a'][0])
sel = (x + y) / np.sqrt(2) > a
fig, ax = new(6.0, 4.6)
ax.scatter(x[~sel], y[~sel], s=6, color=C.muted, alpha=0.5, linewidths=0, label='not selected')
ax.scatter(x[sel], y[sel], s=8, color=C.series[1], alpha=0.8, linewidths=0, label='selected (top fifth of the sum)')
c = np.sqrt(2) * a
xx = np.linspace(-4, 4, 50)
ax.plot(xx, c - xx, color=C.text, lw=1.2, ls='--')
for mask, col in ((np.ones_like(sel), C.muted), (sel, C.series[1])):
    b1, b0 = np.polyfit(x[mask], y[mask], 1)
    xs = np.linspace(x[mask].min(), x[mask].max(), 2)
    ax.plot(xs, b0 + b1 * xs, color=col, lw=2)
ax.text(3.1, c - 3.1 + 0.35, f'sum = {c:.3f}', fontsize=10, color=C.text, ha='center')
ax.set_xlim(-4, 4)
ax.set_ylim(-4, 4)
ax.set_aspect('equal')
ax.set_xlabel('first value')
ax.set_ylabel('second value')
ax.legend(loc='lower left', fontsize=10, markerscale=2)
save(fig, SLUG, 'berkson.svg')
