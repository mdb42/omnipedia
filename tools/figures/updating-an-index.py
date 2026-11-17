"""Figures for /library/updating-an-index.

Reads the data written by tools/experiments/query-processing/updating-an-index.py
(data/updating-an-index.json and data/updating-an-index-tradeoff.json); run that script first.
Run with the system Python (matplotlib):  python updating-an-index.py
Set WIKIFIG_PNG=<dir> to also write PNG previews.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'updating-an-index'
DATA = HERE.parent / 'experiments' / 'query-processing' / 'data'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# ---- 1. the trade-off curve at 1,024 flushes
trade = json.loads((DATA / 'updating-an-index-tradeoff.json').read_text(encoding='utf-8'))
fig, ax = new(7, 4.4)
lev = sorted(trade['leveled'], key=lambda p: p[2])
tie = sorted(trade['tiered'], key=lambda p: p[2])
ax.plot([p[2] for p in lev], [p[1] for p in lev], color=C.series[0], marker='o', lw=2)
ax.plot([p[2] for p in tie], [p[1] for p in tie], color=C.series[1], marker='s', lw=2, ls='--')
for r, w, m in trade['leveled']:
    if r in (4, 10, 32):
        ax.annotate(f'r = {r}', (m, w), textcoords='offset points', xytext=(8, 2), color=C.series[0], fontsize=11)
for r, w, m in trade['tiered']:
    if r in (4, 10, 32):
        ax.annotate(f'r = {r}', (m, w), textcoords='offset points', xytext=(0, -17), color=C.series[1], fontsize=11,
                    ha='center')
r2 = [p for p in trade['tiered'] if p[0] == 2][0]
ax.annotate('logarithmic merging\n(r = 2, both families)', (r2[2], r2[1]), textcoords='offset points',
            xytext=(46, 50), color=C.text, fontsize=11, arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.text(4.6, 27, 'leveled: one index per level', color=C.series[0], fontsize=11, va='center')
ax.text(23, 6.5, 'tiered: up to r − 1 indexes per level', color=C.series[1], fontsize=11, va='bottom', ha='center')
ax.set_xlabel('indexes a query consults (mean over 1,024 flushes)')
ax.set_ylabel('writes per posting')
ax.set_xlim(0, 34)
ax.set_ylim(0, 40)
out(fig, 'merge-tradeoff.svg')

# ---- 2. the strategies on Reuters-21578
d = json.loads((DATA / 'updating-an-index.json').read_text(encoding='utf-8'))
x = d['x']
fig, (a1, a2) = new(7, 5.6, nrows=2, sharex=True, gridspec_kw={'height_ratios': [2.0, 1.2]})
fig.subplots_adjust(hspace=0.12)
lines = [('leveled-10', 'leveled, r = 10', C.series[4], '-'),
         ('cascade-2', 'logarithmic, cascade count', C.series[3], ':'),
         ('leveled-4', 'leveled, r = 4', C.series[0], '-'),
         ('tiered-2', 'logarithmic, one pass', C.series[2], '-'),
         ('tiered-4', 'tiered, r = 4', C.series[1], '--'),
         ('tiered-10', 'tiered, r = 10', C.series[6], '--'),
         ('nomerge-2', 'no merge', C.muted, '-.')]
for key, label, color, ls in lines:
    y = [v / 1e6 for v in d['series'][key]]
    a1.plot(x, y, color=color, ls=ls, lw=1.8)
    a1.text(x[-1] + 120, y[-1], f'{label}, {y[-1]:.2f}', color=color, fontsize=10, va='center')
a1.set_ylabel('postings written (millions)')
a1.set_ylim(0, 6.6)
for key, label, color, ls in (('tiered-10', 'tiered, r = 10', C.series[6], '--'), ('tiered-2', 'logarithmic', C.series[2], '-'),
                              ('leveled-4', 'leveled, r = 4', C.series[0], '-')):
    a2.step(x, d['counts'][key], where='post', color=color, ls=ls, lw=1.5)
    a2.text(x[-1] + 120, {'tiered-10': 9, 'tiered-2': 4.4, 'leveled-4': 1.0}[key], label, color=color, fontsize=10,
            va='center')
a2.set_ylabel('on-disk indexes')
a2.set_xlabel('stories indexed')
a2.set_xlim(0, 15800)
a2.set_xticks([0, 2000, 4000, 6000, 8000, 10000])
a2.set_yticks([0, 5, 10, 15])
out(fig, 'merge-strategies-reuters.svg')
