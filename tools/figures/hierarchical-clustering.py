"""Figures for the hierarchical-clustering article (/library/hierarchical-clustering) and, for the inversion
figure, the hac-linkage-properties article that was split out of it (/library/hac-linkage-properties).

Run with the system python:  python tools/figures/hierarchical-clustering.py [png_dir]
The six-point example matches tools/experiments/clustering/hac_toy.py; merge heights come
from scipy.cluster.hierarchy.linkage, which that script checks against a direct implementation.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import linkage, dendrogram, fcluster

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'hierarchical-clustering'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
NAMES = list('abcdef')
POS = np.array([0.0, 1.0, 2.5, 4.5, 5.7, 9.5])
MARKERS = ['o', 's', '^', 'D']


def finish(fig, name, slug=SLUG):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, slug, name)


def draw_dendro(ax, L, title, cut=None, labels=NAMES, ymax=None):
    d = dendrogram(L, labels=labels, ax=ax, link_color_func=lambda k: C.series[0], no_labels=False)
    ax.set_title(title, fontsize=11, loc='left')
    ax.grid(axis='x', visible=False)
    ax.tick_params(axis='x', labelsize=12, colors=C.text, length=0)
    ax.tick_params(axis='y', labelsize=10)
    if ymax:
        ax.set_ylim(0, ymax)
    # merge heights written on the merge lines
    for xs, ys in zip(d['icoord'], d['dcoord']):
        ax.text(xs[1] + 0.27 * (xs[2] - xs[1]), ys[1] + 0.12, f'{ys[1]:g}' if abs(ys[1] - round(ys[1], 1)) < 1e-9 else f'{ys[1]:.2f}',
                ha='center', va='bottom', fontsize=10, color=C.text)
    if cut is not None:
        ax.axhline(cut, color=C.series[1], lw=1.2, ls=(0, (4, 3)))
    return d


# 1. the six points on a line and three dendrograms
fig = plt.figure(figsize=(7.2, 5.6))
gs = fig.add_gridspec(2, 3, height_ratios=[0.5, 3], hspace=0.45, wspace=0.25)
axl = fig.add_subplot(gs[0, :])
axl.axhline(0, color=C.muted, lw=1)
axl.scatter(POS, np.zeros_like(POS), s=50, color=C.series[0], zorder=3)
for n, x in zip(NAMES, POS):
    axl.text(x, 0.35, n, ha='center', fontsize=12, color=C.text)
    axl.text(x, -0.75, f'{x:g}', ha='center', fontsize=10, color=C.muted)
axl.set_xlim(-0.5, 10)
axl.set_ylim(-1, 1)
axl.axis('off')
cuts = {}
for i, (m, title) in enumerate([('single', 'Single link'), ('complete', 'Complete link'), ('average', 'Average link')]):
    ax = fig.add_subplot(gs[1, i])
    L = linkage(POS[:, None], m)
    cut = (L[-1, 2] + L[-2, 2]) / 2      # between the last two merges: two clusters
    lab = fcluster(L, 2, 'maxclust')
    cuts[m] = ['{' + ''.join(n for n, l in zip(NAMES, lab) if l == c) + '}' for c in sorted(set(lab))]
    draw_dendro(ax, L, title + '\nK = 2: ' + ' '.join(sorted(cuts[m], key=len)), cut=cut, ymax=10.6)
    if i == 0:
        ax.set_ylabel('Merge distance')
print('K=2 cuts', cuts)
finish(fig, 'dendrograms.svg')

# 2. chaining: two blobs joined by a thin chain of points
rng = np.random.default_rng(4)
blob1 = rng.normal([0, 0], 0.55, size=(25, 2))
blob2 = rng.normal([6.5, 0.4], 0.55, size=(25, 2))
chain = np.column_stack([np.linspace(1.2, 5.3, 9), 0.2 + rng.normal(0, 0.08, 9)])
far = np.array([[3.2, 3.6], [3.7, 3.4]])
X = np.vstack([blob1, blob2, chain, far])
fig, axes = plt.subplots(1, 3, figsize=(7.4, 3.1), sharey=True)
for ax, (m, title) in zip(axes, [('single', 'Single link'), ('complete', 'Complete link'), ('average', 'Average link')]):
    lab = fcluster(linkage(X, m), 2, 'maxclust')
    sizes = sorted(np.bincount(lab)[1:], reverse=True)
    order = sorted(set(lab), key=lambda c: -np.sum(lab == c))
    for j, c in enumerate(order):
        msk = lab == c
        ax.scatter(X[msk, 0], X[msk, 1], s=22, marker=MARKERS[j], color=C.series[j], edgecolor='none')
    ax.set_title(f'{title}\nclusters of {sizes[0]} and {sizes[1]}', fontsize=11, loc='left')
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlim(-2, 8.3)
    ax.set_ylim(-2, 4.4)
    print(m, 'sizes', sizes)
fig.subplots_adjust(wspace=0.06)
finish(fig, 'chaining.svg')

# 3. a centroid-linkage inversion
P = np.array([[0, 0], [4, 0], [2, 3.6]])
L = linkage(P, 'centroid')
print('centroid heights', L[:, 2])
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 3.0), gridspec_kw=dict(width_ratios=[1.25, 1]))
ax1.scatter(P[:, 0], P[:, 1], s=55, color=C.series[0], zorder=3)
for n, p, off in zip(['d1', 'd2', 'd3'], P, [(-0.15, -0.55), (-0.15, -0.55), (0.2, 0.05)]):
    ax1.text(p[0] + off[0], p[1] + off[1], n, fontsize=12, color=C.text)
ax1.plot([0, 4], [0, 0], color=C.series[1], lw=1.5)
ax1.text(0.2, 0.18, 'distance 4', fontsize=11, color=C.series[1])
ax1.scatter([2], [0], s=90, marker='X', color=C.series[2], edgecolor=C.text, zorder=4)
ax1.plot([2, 2], [0, 3.6], color=C.series[2], lw=1.5, ls=(0, (3, 2)))
ax1.text(2.15, 1.6, 'centroid to d3:\n3.6', fontsize=11, color=C.series[2])
ax1.plot([0, 2], [0, 3.6], color=C.muted, lw=0.8)
ax1.text(0.05, 2.0, '4.12', fontsize=10, color=C.muted)
ax1.set_xlim(-0.8, 4.8)
ax1.set_ylim(-1, 4.3)
ax1.set_aspect('equal')
ax1.set_xticks([])
ax1.set_yticks([])
for sp in ax1.spines.values():
    sp.set_visible(False)
# dendrogram drawn by hand so the crossing is visible
ax2.plot([0, 0, 1, 1], [0, 4, 4, 0], color=C.series[0], lw=2)
ax2.plot([0.5, 0.5, 2, 2], [4, 3.6, 3.6, 0], color=C.series[2], lw=2)
ax2.text(-0.05, 4.1, '1st: 4.0', ha='left', fontsize=10, color=C.text)
ax2.text(2.08, 3.66, '2nd: 3.6', ha='left', fontsize=10, color=C.text)
ax2.set_xticks([0, 1, 2])
ax2.set_xticklabels(['d1', 'd2', 'd3'], fontsize=12, color=C.text)
ax2.set_xlim(-0.4, 2.9)
ax2.set_ylim(0, 4.6)
ax2.set_ylabel('Merge distance')
ax2.grid(axis='x', visible=False)
fig.subplots_adjust(wspace=0.25)
finish(fig, 'inversion.svg', slug='hac-linkage-properties')   # the inversion section moved to that article (Nov 2026)
