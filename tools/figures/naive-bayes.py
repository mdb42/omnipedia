"""Figures for the naive-bayes article (/wiki/naive-bayes).

Run with the system python:  python tools/figures/naive-bayes.py [png_dir]
Reads tools/experiments/reuters/data/china_japan.json and reuters_more.json (made by
china_japan.py and reuters_more.py) and writes SVGs to app/static/wiki/naive-bayes/.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'naive-bayes'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = Path(__file__).resolve().parents[1] / 'experiments/reuters/data'
CJ = json.load(open(DATA / 'china_japan.json'))
RM = json.load(open(DATA / 'reuters_more.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. The smoothing constant decides the China/Japan example
a, lo = np.array(CJ['sweep']).T
fig, ax = new(7, 3.6)
ax.axhspan(0, 2.2, color=C.series[0], alpha=0.08, lw=0)
ax.axhspan(-9, 0, color=C.series[1], alpha=0.08, lw=0)
ax.axhline(0, color=C.muted, lw=0.8)
ax.plot(a, lo, color=C.series[0])
ax.axhline(np.log(3), color=C.muted, lw=1, ls=(0, (3, 3)))
ax.text(0.0016, np.log(3) + 0.15, 'large α: only the prior is left (log 3 = 1.10)', ha='left', color=C.muted, fontsize=10)
flip = CJ['alpha_flip']
ax.plot([flip], [0], 'o', color=C.text, ms=7)
ax.annotate(f'decision flips at α = {flip:.2f}', (flip, 0), (0.03, -3.0), color=C.text,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
one = [y for x, y in CJ['sweep'] if abs(x - 1) < 1e-9][0]
ax.plot([1], [one], 's', color=C.series[0], ms=8)
ax.annotate(f'add-one, α = 1: {one:.3f}', (1, one), (1.6, -1.6), color=C.text,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.text(0.00012, 1.4, 'China wins', color=C.text)
ax.text(0.00012, -8.2, 'Japan wins', color=C.text)
ax.set_xscale('log')
ax.set_xlim(1e-4, 10)
ax.set_ylim(-9, 2.2)
ax.set_xlabel('smoothing constant α (log scale)')
ax.set_ylabel('log odds, China : Japan')
finish(fig, 'toy-smoothing.svg')

# 2. Smoothing on Reuters, development split and test
al = np.array([r[0] for r in RM['alpha']])
dev = np.array([r[1] for r in RM['alpha']])
tst = np.array([r[2] for r in RM['alpha']])
fig, axs = new(7, 3.4, ncols=2, sharey=True)
for ax, j, title in zip(axs, (0, 1), ('micro-averaged F1', 'macro-averaged F1')):
    ax.plot(al, dev[:, j], 'o-', color=C.series[0], ms=5)
    ax.plot(al, tst[:, j], 's--', color=C.series[1], ms=5)
    ax.set_xscale('log')
    ax.set_title(title)
    ax.set_xlabel('α (log scale)')
    ax.axvline(1, color=C.muted, lw=0.8, ls=(0, (2, 3)))
axs[0].set_ylim(0.1, 0.95)
axs[0].text(0.0015, dev[0, 0] + 0.04, 'development split', color=C.series[0], fontsize=10)
axs[0].text(0.0015, tst[0, 0] - 0.07, 'test stories', color=C.series[1], fontsize=10)
finish(fig, 'reuters-alpha.svg')

# 3. Linear weights for grain
gw = RM['grain_weights']
top, bot = gw['top'][:10], gw['bottom'][:10]
terms = [t for t, *_ in bot[::-1]] + [t for t, *_ in top[::-1]]
vals = [w for _, w, *_ in bot[::-1]] + [w for _, w, *_ in top[::-1]]
cnts = [f'{p} / {n}' for _, _, p, n in bot[::-1]] + [f'{p} / {n}' for _, _, p, n in top[::-1]]
fig, ax = new(7, 5.6)
y = np.arange(len(terms))
cols = [C.series[1] if v < 0 else C.series[0] for v in vals]
ax.barh(y, vals, color=cols, height=0.7)
for yi, v, t, c in zip(y, vals, terms, cnts):
    ax.text(v + (0.15 if v > 0 else -0.15), yi, f'{t}  ({c})', va='center', ha='left' if v > 0 else 'right', fontsize=10, color=C.text)
ax.axvline(0, color=C.muted, lw=0.8)
ax.set_yticks([])
ax.set_xlim(-9.5, 9.5)
ax.grid(axis='y', visible=False)
ax.set_xlabel('weight log P(t | grain) / P(t | not grain), natural log')
ax.text(-9.3, len(terms) - 0.5, 'term (occurrences in grain / elsewhere)', fontsize=10, color=C.muted)
finish(fig, 'grain-weights.svg')
