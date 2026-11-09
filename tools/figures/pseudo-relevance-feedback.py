"""Figures for the pseudo-relevance-feedback article, from
tools/experiments/cranfield/data/prf.json (written by prf_detail.py).

per-query.svg: change in average precision for each of the 225 queries, sorted (left), and
    grouped by how many of the initial top 10 were relevant (right).
grid.svg: MAP over the number of feedback documents k and the number of expansion terms,
    expansion weight 0.5, all queries.

Run: python tools/figures/pseudo-relevance-feedback.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

png = Path(sys.argv[1]) if len(sys.argv) > 1 else None
g = json.loads((HERE.parent / 'experiments' / 'cranfield' / 'data' / 'prf.json').read_text(encoding='utf-8'))
before, after, relk = g['before'], g['after'], g['rel_in_top10']
delta = [a - b for a, b in zip(after, before)]

fig, axes = new(7, 3.7, ncols=2, gridspec_kw={'width_ratios': [1.25, 1]})
ax = axes[0]
d = sorted(delta)
ax.bar(range(len(d)), d, width=1.0, color=[C.series[0] if v > 1e-9 else C.series[1] for v in d])
ax.axhline(0, color=C.muted, linewidth=0.8)
ax.set_xlim(-1, len(d))
ax.grid(axis='x', visible=False)
ax.set_xlabel('queries, sorted by change')
ax.set_ylabel('change in average precision')
harmed = sum(1 for v in d if v < -1e-9)
improved = sum(1 for v in d if v > 1e-9)
ax.text(4, 0.3, f'{harmed} harmed', fontsize=10, color=C.series[1])
ax.text(len(d) * 0.55, -0.3, f'{improved} improved', fontsize=10, color=C.series[0])

ax = axes[1]
rng = np.random.default_rng(3)          # horizontal jitter only, for visibility
groups = [0, 1, 2, 3, 4, 5]
counts = []
for gi in groups:
    ys = [x for x, r in zip(delta, relk) if min(r, 5) == gi]
    xs = gi + rng.uniform(-0.25, 0.25, len(ys))
    ax.scatter(xs, ys, s=10, color=C.series[0], alpha=0.55, edgecolors='none')
    m = sum(ys) / len(ys)
    ax.plot([gi - 0.35, gi + 0.35], [m, m], color=C.series[3], linewidth=2.5)
    counts.append(len(ys))
ax.axhline(0, color=C.muted, linewidth=0.8)
ax.set_xticks(groups)
ax.set_xticklabels([f'{l}\n({c})' for l, c in zip(['0', '1', '2', '3', '4', '5+'], counts)], fontsize=10)
ax.set_xlabel('relevant in initial top 10 (queries)')
ax.set_ylim(-0.5, 0.55)
ax.grid(axis='x', visible=False)
ax.plot([], [], color=C.series[3], linewidth=2.5, label='mean change')
ax.legend(loc='lower right', fontsize=10)
fig.tight_layout()
if png:
    fig.savefig(png / 'prf-per-query.png', dpi=110, facecolor=C.bg)
save(fig, 'pseudo-relevance-feedback', 'per-query.svg')

# grid
M = np.array(g['grid_w05'])
ks, ns = g['grid_k'], g['grid_n']
cmap = LinearSegmentedColormap.from_list('ramp', [C.seq[0], C.seq[-1]])
fig, ax = new(5.2, 3.4)
im = ax.imshow(M, origin='lower', aspect='auto', cmap=cmap)
for i in range(len(ks)):
    for j in range(len(ns)):
        v = M[i, j]
        dark = v > M.min() + 0.6 * (M.max() - M.min())
        ax.text(j, i, f'{v:.3f}', ha='center', va='center', fontsize=10, color='#0f0f13' if dark else C.text)
ax.set_xticks(range(len(ns)))
ax.set_xticklabels(ns)
ax.set_yticks(range(len(ks)))
ax.set_yticklabels(ks)
ax.set_xlabel('expansion terms added')
ax.set_ylabel('feedback documents k')
ax.grid(False)
ax.set_title('MAP with feedback (BM25 alone: 0.307)', fontsize=11)
cb = fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
cb.ax.tick_params(colors=C.muted, labelcolor=C.text, labelsize=10)
cb.outline.set_edgecolor(C.muted)
fig.tight_layout()
if png:
    fig.savefig(png / 'prf-grid.png', dpi=110, facecolor=C.bg)
save(fig, 'pseudo-relevance-feedback', 'grid.svg')
