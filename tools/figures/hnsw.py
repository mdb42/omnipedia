"""Figures for the library article `hnsw`.

layers.svg       the twelve-point example: its three layers, and the search for (9, 10) with ef = 1 and
                 with ef = 3 (data/hnsw-example.json, written by tools/experiments/vectors/hnsw_article.py)
recall-cost.svg  recall@10 against distance computations per query for five indexes on 5,000 GloVe
                 vectors, 30 seeds: medians joined, interquartile ranges as bars
                 (data/hnsw-summary.json, same script)

Run: python tools/figures/hnsw.py     (system Python: needs matplotlib)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'vectors' / 'data'
SLUG = 'hnsw'

# ---- layers.svg --------------------------------------------------------------------------------------
ex = json.loads((DATA / 'hnsw-example.json').read_text(encoding='utf-8'))
P, LV, Q = ex['points'], ex['levels'], ex['query']
fig, axes = plt.subplots(1, 4, figsize=(11.2, 3.5))
titles = ['Layer 2', 'Layer 1', 'Layer 0, search with ef = 1', 'Layer 0, search with ef = 3']
panels = [(2, None), (1, None), (0, 'path_ef1'), (0, 'path_ef3')]
for ax, title, (lc, path) in zip(axes, titles, panels):
    layer = {int(a): nb for a, nb in ex['layers'][lc].items()}
    for i, p in enumerate(P):                       # elements not on this layer: faint
        if i not in layer:
            ax.plot(p[0], p[1], 'o', ms=3, color=C.grid, zorder=1)
    for a, nb in layer.items():
        for b in nb:
            both = a in layer.get(b, [])          # linked in both directions: drawn once, without a head
            if both and a > b:
                continue
            ax.annotate('', xy=P[b], xytext=P[a],
                        arrowprops=dict(arrowstyle='-' if both else '->', color=C.muted, lw=0.9,
                                        shrinkA=5, shrinkB=5, linestyle='-' if both else (0, (3, 2))), zorder=2)
    for a in layer:
        ax.plot(P[a][0], P[a][1], 'o', ms=7, color=C.series[0], zorder=3)
        ax.annotate(str(a), P[a], textcoords='offset points', xytext=(-13, -3) if a == 5 else (6, 5), fontsize=10,
                    color=C.text, zorder=5)
    if lc >= 1 or path:
        ax.plot(Q[0], Q[1], 'x', ms=9, mew=2.5, color=C.series[1], zorder=6)
    if lc == 2:
        ax.annotate('enter point', P[4], textcoords='offset points', xytext=(8, -12), fontsize=9, color=C.muted)
        ax.annotate('query (9, 10)', Q, textcoords='offset points', xytext=(8, -4), fontsize=9, color=C.series[1])
    if lc == 1:                                      # the greedy walk on layer 1: 4 -> 5 -> 7
        for a, b in ((4, 5), (5, 7)):
            ax.annotate('', xy=P[b], xytext=P[a], arrowprops=dict(arrowstyle='->', color=C.series[2], lw=2.2,
                                                                  shrinkA=5, shrinkB=5), zorder=4)
    if path:
        seq = ex[path]
        start = seq.index(7)
        for a, b in zip(seq[start:], seq[start + 1:]):
            ax.annotate('', xy=P[b], xytext=P[a], arrowprops=dict(arrowstyle='->', color=C.series[2], lw=2.2,
                                                                  shrinkA=5, shrinkB=5,
                                                                  connectionstyle='arc3,rad=0.18'), zorder=4)
        end = seq[-1]
        ax.plot(P[end][0], P[end][1], 's', ms=13, mfc='none', mec=C.series[3], mew=2, zorder=4)
        ax.annotate('answer' if end == 10 else 'answer (wrong)', P[end], textcoords='offset points',
                    xytext=(-4, -17) if end == 10 else (-12, 12), fontsize=9, color=C.series[3])
    ax.set_title(title, fontsize=11)
    ax.set_xlim(-1, 23)
    ax.set_ylim(-2, 22.5)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set_color(C.grid)
fig.tight_layout(w_pad=0.6)
save(fig, SLUG, 'layers.svg')

# ---- recall-cost.svg ---------------------------------------------------------------------------------
summary = json.loads((DATA / 'hnsw-summary.json').read_text(encoding='utf-8'))
series = [('base', '$M = 16$, heuristic', 'o', '-'), ('m8', '$M = 8$', 's', '-'), ('m4', '$M = 4$', '^', '-'),
          ('simple', '$M = 16$, the $M$ nearest', 'D', '--'), ('flat', '$M = 16$, one layer', 'v', ':')]
fig, ax = new(7.0, 4.2)
for (name, label, marker, ls), color in zip(series, C.series):
    if name not in summary:
        continue
    efs = sorted(summary[name], key=int)
    x = [summary[name][e]['dist'][1] for e in efs]
    y = [summary[name][e]['recall'][1] for e in efs]
    ax.plot(x, y, marker=marker, ls=ls, color=color, label=label)
    for e in efs:
        d, r = summary[name][e]['dist'], summary[name][e]['recall']
        ax.plot([d[0], d[2]], [r[1], r[1]], color=color, lw=1)
        ax.plot([d[1], d[1]], [r[0], r[2]], color=color, lw=1)
    if name == 'base':
        for e, xx, yy in zip(efs, x, y):
            ax.annotate(f'ef {e}', (xx, yy), textcoords='offset points', xytext=(4, -13), fontsize=9, color=C.muted)
ax.set_xscale('log')
ax.set_xlabel('distance computations per query (of 5,000 for a full scan)')
ax.set_ylabel('recall@10')
ax.legend(loc='lower right', fontsize=9)
save(fig, SLUG, 'recall-cost.svg')
