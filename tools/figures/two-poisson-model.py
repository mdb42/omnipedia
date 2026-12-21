"""Figures for the two-poisson-model article (/library/two-poisson-model).

Run with the system python:  python tools/figures/two-poisson-model.py [png_dir]
Reads tools/experiments/cranfield/data/twopois_eliteness.json (made by twopois_eliteness.py).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'two-poisson-model'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
EX = json.load(open(ROOT / 'tools/experiments/cranfield/data/twopois_eliteness.json'))
NAMES = {'flutter': 'flutter', 'shock': 'shock', 'heat': 'heat', 'boundari': 'boundary'}


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def pois(k, lam):
    return math.exp(-lam) * lam ** k / math.factorial(k)


# 1. flutter: observed counts, single Poisson, and the two components of the mixture
f = EX['flutter']
n = sum(c for _, c in f['counts'])
obs = dict(f['counts'])
K = np.arange(0, 15)
lam = sum(k * c for k, c in f['counts']) / n
fig, ax = new(7, 4.2)
ax.bar(K, [obs.get(int(k), 0) for k in K], width=0.7, color=C.seq[2], label='observed documents')
single = [n * pois(int(k), lam) for k in K]
elite = [n * f['pi'] * pois(int(k), f['l1']) for k in K]
non = [n * (1 - f['pi']) * pois(int(k), f['l2']) for k in K]
ax.plot(K, single, color=C.series[1], ls='--', marker='s', ms=5, label=f'single Poisson, λ = {lam:.2f}')
ax.plot(K, non, color=C.series[2], ls=':', marker='v', ms=5, label=f'non-elite part, {1 - f["pi"]:.1%} of documents, λ = {f["l2"]:.3f}')
ax.plot(K, elite, color=C.series[3], ls='-', marker='o', ms=5, label=f'elite part, {f["pi"]:.1%} of documents, λ = {f["l1"]:.2f}')
ax.set_yscale('symlog', linthresh=1)
ax.set_ylim(0, 3000)
ax.set_yticks([0, 1, 10, 100, 1000])
ax.set_yticklabels(['0', '1', '10', '100', '1,000'])
ax.set_xticks(K)
ax.set_xlabel('Occurrences of flutter in the document')
ax.set_ylabel('Documents (log scale above 1)')
ax.legend(loc='upper right', fontsize=10.5)
finish(fig, 'flutter-mixture.svg')

marks = ['o', 's', 'D', '^']
lss = ['-', '--', '-.', ':']

# 2. The 2-Poisson weight against BM25's saturation, both as a fraction of the maximum
fig, ax = new(7, 4.0)
tf = np.arange(0, 11)
for i, t in enumerate(['flutter', 'shock', 'heat', 'boundari']):
    w = np.array(EX[t]['w'][:11]) / EX[t]['wlim_exact']
    ax.plot(tf, w, color=C.series[i], marker=marks[i], ls=lss[i], ms=6, label=f'2-Poisson weight, {NAMES[t]}')
for k1, col in ((1.2, C.text), (0.3, C.muted)):
    ax.plot(tf, tf / (tf + k1), color=col, lw=1.6, ls=(0, (4, 2)) if k1 == 1.2 else (0, (1, 2)))
    ax.text(10.2, 10 / (10 + k1), f'tf/(tf + {k1})', color=col, fontsize=11, va='center')
ax.set_xlim(0, 12.2)
ax.set_ylim(-0.03, 1.08)
ax.set_xlabel('Occurrences of the term in the document, tf')
ax.set_ylabel('Weight as a fraction of its maximum')
ax.legend(loc='lower right', fontsize=10.5, bbox_to_anchor=(0.86, 0.02))
finish(fig, 'eliteness-weight.svg')
