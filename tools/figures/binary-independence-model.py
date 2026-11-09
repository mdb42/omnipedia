"""Figures for the binary-independence-model article (/wiki/binary-independence-model).

Run with the system python:  python tools/figures/binary-independence-model.py [png_dir]
Reads tools/experiments/cranfield/data/bim_example.json (made by bim_example.py) and writes
SVGs to app/static/wiki/binary-independence-model/.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'binary-independence-model'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
EX = json.load(open(ROOT / 'tools/experiments/cranfield/data/bim_example.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. The no-relevance weight against document frequency: three forms of IDF
N = EX['N']
df = np.arange(1, N)
frac = df / N
fig, ax = new(7, 4.0)
ax.plot(frac, np.log(N / df), color=C.series[0], lw=2, label='log N/df')
ax.plot(frac, np.log((N - df + .5) / (df + .5)), color=C.series[1], lw=2, ls='--',
        label='RSJ with no judgments: log (N − df + ½)/(df + ½)')
ax.plot(frac, np.log(1 + (N - df + .5) / (df + .5)), color=C.series[2], lw=2.6, ls=(0, (1, 2.5)),
        label='Lucene: log(1 + (N − df + ½)/(df + ½)),\nalmost on top of log N/df', zorder=3)
ax.axhline(0, color=C.muted, lw=0.8)
ax.axvline(0.5, color=C.muted, lw=0.8, ls=(0, (2, 3)))
ax.text(0.52, -1.3, 'df = N/2: the RSJ\nweight crosses zero', color=C.muted, fontsize=11, va='top')
for r in EX['rows']:
    x = r['df'] / N
    ax.plot([x], [r['c_none']], 'o', color=C.series[1], ms=7, mec=C.bg, mew=1)
    dy = {'panel': 0.35, 'flutter': -0.55, 'studi': 0.3, 'experiment': 0.3}[r['term']]
    dx = {'panel': 0.012, 'flutter': 0.012, 'studi': 0.012, 'experiment': 0.012}[r['term']]
    ax.text(x + dx, r['c_none'] + dy, r['term'], fontsize=11, color=C.text)
ax.set_xlim(0, 1)
ax.set_ylim(-3.2, 5.2)
ax.set_xlabel('Fraction of the collection containing the term, df/N  (N = 1,400)')
ax.set_ylabel('Term weight (natural log)')
ax.legend(loc='upper right', fontsize=10.5, bbox_to_anchor=(1.0, 1.02))
finish(fig, 'idf-forms.svg')

# 2. The four query terms' weights with and without relevance judgments
rows = EX['rows']
fig, ax = new(7, 3.7)
y = np.arange(len(rows))[::-1]
for yi, r in zip(y, rows):
    ax.plot([r['c_none'], r['c_rel']], [yi, yi], color=C.muted, lw=1.2, zorder=1)
    ax.plot([r['c_none']], [yi], 'o', color=C.series[0], ms=9, zorder=2)
    ax.plot([r['c_rel']], [yi], 's', color=C.series[1], ms=9, zorder=2)
    lab_none = f"{r['c_none']:.2f}"
    lab_rel = f"{r['c_rel']:.2f}"
    left, right = sorted([(r['c_none'], lab_none), (r['c_rel'], lab_rel)])
    ax.text(left[0] - 0.18, yi + 0.18, left[1], ha='right', va='bottom', fontsize=11, color=C.text)
    ax.text(right[0] + 0.18, yi + 0.18, right[1], ha='left', va='bottom', fontsize=11, color=C.text)
ax.set_yticks(y)
ax.set_yticklabels([f"{r['term']}  (s = {r['s']} of {r['S']}, df = {r['df']})" for r in rows])
ax.set_xlim(-0.3, 7.6)
ax.set_ylim(-0.6, len(rows) - 0.2)
ax.set_xlabel('Term weight $c_t$ (natural log)')
ax.plot([], [], 'o', color=C.series[0], ms=8, label='no judgments ($p_t$ = 0.5)')
ax.plot([], [], 's', color=C.series[1], ms=8, label='with the 9 judged relevant documents')
ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=10.5)
ax.grid(axis='y', visible=False)
finish(fig, 'weights-query-185.svg')
