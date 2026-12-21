"""Figures for the clustering-evaluation article (/library/clustering-evaluation) and, for the second figure,
the chance-adjusted-clustering-measures article that was split out of it.

Run with the system python:  python tools/figures/clustering-evaluation.py [png_dir]
1. The 17-document example of Manning, Raghavan and Schuetze (2008, section 16.3), drawn as
   three clusters of class symbols (layout ours).
2. External measures against K on Reuters, from tools/experiments/clustering/reuters_restarts.json
   (median and interquartile range over 30 k-means++ runs, and over 30 random clusterings with
   the same cluster sizes).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'clustering-evaluation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]


def finish(fig, name, slug=SLUG):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, slug, name)


# 1. the example
clusters = [['x'] * 5 + ['o'], ['x'] + ['o'] * 4 + ['d'], ['x'] * 2 + ['d'] * 3]
style = {'x': ('x', C.series[0], 'x'), 'o': ('o', C.series[1], 'o'), 'd': ('D', C.series[2], '◇')}
fig, ax = new(7, 2.9)
centers = [(1.5, 1.2), (4.5, 1.2), (7.5, 1.2)]
rng = np.random.default_rng(2)
for k, (members, (cx, cy)) in enumerate(zip(clusters, centers)):
    circ = plt.Circle((cx, cy), 1.15, fill=False, color=C.muted, lw=1.2)
    ax.add_patch(circ)
    n = len(members)
    ang = np.linspace(0, 2 * np.pi, n, endpoint=False) + 0.4
    rad = 0.62
    for lab, a in zip(members, ang):
        m, col, _ = style[lab]
        ax.scatter([cx + rad * np.cos(a)], [cy + rad * np.sin(a)], marker=m, s=70 if m != 'x' else 80,
                   color=col if m == 'x' else 'none', edgecolor=col if m != 'x' else None,
                   linewidth=2, zorder=3)
    counts = {s: members.count(s) for s in 'xod'}
    txt = ', '.join(f'{v} {style[s][2]}' for s, v in counts.items() if v)
    ax.text(cx, cy - 1.55, f'cluster {k + 1}: {txt}', ha='center', fontsize=11, color=C.text)
ax.set_xlim(0, 9)
ax.set_ylim(-0.6, 2.5)
ax.set_aspect('equal')
ax.axis('off')
finish(fig, 'example.svg')

# 2. measures against K on Reuters
path = ROOT / 'tools' / 'experiments' / 'clustering' / 'reuters_restarts.json'
if path.exists():
    data = json.load(open(path))
    Ks = sorted(int(k) for k in data['byK'])

    def band(key):
        v = [[r[key] for r in data['byK'][str(K)]] for K in Ks]
        return np.array([[np.percentile(x, p) for p in (50, 25, 75)] for x in v])

    fig, ax = new(7, 4.2)
    spec = [('purity', 'Purity', 0, '-', 'o'), ('nmi', 'NMI', 1, '-', 's'), ('ri', 'Rand index', 2, '-', '^'),
            ('ari', 'Adjusted Rand', 3, '-', 'D')]
    for key, lab, ci, ls, mk in spec:
        b = band(key)
        ax.plot(Ks, b[:, 0], color=C.series[ci], ls=ls, marker=mk, ms=5)
        ax.fill_between(Ks, b[:, 1], b[:, 2], color=C.series[ci], alpha=0.18, lw=0)
        ax.text(Ks[-1] * 1.07, b[-1, 0], lab, color=C.series[ci], fontsize=11, va='center')
        if key in ('purity', 'nmi', 'ari'):
            c = band('chance_' + key)
            ax.plot(Ks, c[:, 0], color=C.series[ci], ls=(0, (2, 2)), lw=1.4)
    ax.set_xscale('log')
    ax.set_xticks(Ks)
    ax.set_xticklabels([str(k) for k in Ks])
    ax.minorticks_off()
    ax.set_xlim(1.8, 120)
    ax.set_ylim(-0.05, 1.0)
    ax.set_xlabel('Number of clusters K (log scale)')
    ax.set_ylabel('Score against the six categories')
    ax.text(2.0, 0.03, 'dotted: random clusterings of the same sizes', fontsize=10, color=C.muted)
    ax.text(9.0, 0.545, 'chance purity 0.52 (the share of earn)', fontsize=10, color=C.series[0])
    # the section this figure illustrates moved to the chance-adjusted-clustering-measures article (Nov 2026)
    finish(fig, 'measures-by-k.svg', slug='chance-adjusted-clustering-measures')
    for key in ('purity', 'nmi', 'ri', 'ari', 'chance_purity', 'chance_nmi', 'chance_ari'):
        b = band(key)
        print(key, ' '.join(f'K={K}:{m:.3f}[{lo:.3f},{hi:.3f}]' for K, (m, lo, hi) in zip(Ks, b)))
else:
    print('no', path, '- run reuters_restarts.py first')
