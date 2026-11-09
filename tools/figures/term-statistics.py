"""Figures for /wiki/term-statistics: Zipf and Heaps plots for Reuters-21578.

Run with the system python:  NLTK_DATA_DIR=<dir with corpora/reuters> python tools/figures/term-statistics.py
The numbers match tools/experiments/indexing/reuters_laws.py. A PNG copy of each figure is
written to the directory in WIKIFIG_PNG if that variable is set.
"""
import os
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'indexing'))
from wikifig import plt, C, new, save  # noqa: E402
from reuters_data import documents  # noqa: E402

SLUG = 'term-statistics'
PNG = os.environ.get('WIKIFIG_PNG')


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


docs = documents()
stream = [t for _, toks in docs for t in toks]
T = len(stream)
cf = Counter(stream)
ranked = cf.most_common()
freqs = np.array([c for _, c in ranked], dtype=float)
M = len(freqs)
ranks = np.arange(1, M + 1)

# ---------- Zipf ----------
s_all, i_all = np.polyfit(np.log10(ranks), np.log10(freqs), 1)
mid = (ranks >= 10) & (ranks <= 1000)
s_mid, i_mid = np.polyfit(np.log10(ranks[mid]), np.log10(freqs[mid]), 1)

fig, ax = new(7, 4.6)
ax.loglog(ranks, freqs, 'o', ms=2.2, color=C.series[0], alpha=0.55, markeredgewidth=0, label='_')
x = np.array([1, M])
ax.loglog(x, 10 ** i_all * x ** s_all, '--', color=C.series[1], lw=1.6)
xm = np.array([3, 6000])
ax.loglog(xm, 10 ** i_mid * xm ** s_mid, '-', color=C.series[2], lw=1.8)
ax.loglog(x, freqs[0] / x, ':', color=C.series[3], lw=1.8)
ax.text(2.2e3, 4.0e3 * 0.6, f'fit to ranks 10 to 1,000\nslope {s_mid:.2f}', color=C.series[2], fontsize=11)
ax.text(1.2e3, 1.6, f'fit to all ranks, slope {s_all:.2f}', color=C.series[1], fontsize=11, ha='right')
ax.text(1.5e2, 69277 / 1.5e2 * 0.25, 'ideal Zipf\n$\\mathit{cf}_1 / i$', color=C.series[3], fontsize=11,
        ha='right', va='top')
for w in ('the', 'said', 'oil', 'zinc'):
    r = [i for i, (t, _) in enumerate(ranked, 1) if t == w][0]
    ax.annotate(w, (r, cf[w]), xytext=(6, 6), textcoords='offset points', color=C.text, fontsize=11)
ax.annotate('10,559 terms\noccur once', (M * 0.55, 1), xytext=(-110, 26), textcoords='offset points',
            color=C.text, fontsize=11, arrowprops=dict(arrowstyle='->', color=C.muted, lw=0.8))
ax.set_xlabel('rank $i$ (by collection frequency)')
ax.set_ylabel('collection frequency $\\mathit{cf}_i$')
ax.set_ylim(0.6, 1.2e5)
ax.set_xlim(0.8, 6e4)
out(fig, 'zipf-reuters.svg')

# ---------- Heaps ----------
seen, xs, ys = set(), [], []
for i, tok in enumerate(stream, 1):
    seen.add(tok)
    if i % 1000 == 0:
        xs.append(i)
        ys.append(len(seen))
xs, ys = np.array(xs, float), np.array(ys, float)
b, lk = np.polyfit(np.log10(xs), np.log10(ys), 1)
k = 10 ** lk
cut = xs <= T / 10
b10, lk10 = np.polyfit(np.log10(xs[cut]), np.log10(ys[cut]), 1)
k10 = 10 ** lk10
sh = stream[:]
random.Random(0).shuffle(sh)
seen, ysh = set(), []
for i, tok in enumerate(sh, 1):
    seen.add(tok)
    if i % 1000 == 0:
        ysh.append(len(seen))
ysh = np.array(ysh, float)

fig, (a1, a2) = new(7, 3.6, ncols=2)
fig.subplots_adjust(wspace=0.32)
xx = np.linspace(1000, T, 400)
a1.plot(xs / 1e6, ys / 1e3, color=C.series[0], lw=2.2)
a1.plot(xs / 1e6, ysh / 1e3, color=C.series[4], lw=1.4, ls='-.')
a1.plot(xx / 1e6, k * xx ** b / 1e3, '--', color=C.series[1], lw=1.4)
a1.plot(xx / 1e6, k10 * xx ** b10 / 1e3, ':', color=C.series[3], lw=1.8)
a1.axvline(T / 10 / 1e6, color=C.muted, lw=0.8)
a1.text(T / 10 / 1e6 + 0.02, 2, 'first\n10%', color=C.muted, fontsize=11)
a1.text(1.33, 37.4, 'fit to first 10%,\nextrapolated', color=C.series[3], fontsize=11, ha='right', va='bottom')
a1.text(0.62, 13.0, 'Reuters order\n(fit dashed)', color=C.series[0], fontsize=11, ha='left', va='top')
a1.annotate('tokens\nshuffled', (0.3, 17.6), xytext=(0.03, 30), color=C.series[4], fontsize=11,
            arrowprops=dict(arrowstyle='->', color=C.series[4], lw=0.8))
a1.set_xlabel('tokens $T$ (millions)')
a1.set_ylabel('vocabulary $M$ (thousands)')
a1.set_ylim(0, 41)
a1.set_xlim(0, 1.38)

a2.loglog(xs, ys, color=C.series[0], lw=2.2)
a2.loglog(xx, k * xx ** b, '--', color=C.series[1], lw=1.4)
a2.text(1.1e3, 1.4e4, f'$M = {k:.1f}\\,T^{{{b:.3f}}}$', color=C.series[1], fontsize=11)
a2.set_xlabel('tokens $T$')
a2.set_ylabel('vocabulary $M$')
out(fig, 'heaps-reuters.svg')
print(f'Zipf slopes {s_all:.3f} / {s_mid:.3f}; Heaps k={k:.2f} b={b:.3f}; 10% fit k={k10:.2f} b={b10:.3f}')
