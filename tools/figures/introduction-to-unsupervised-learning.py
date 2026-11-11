"""Figures for /library/introduction-to-unsupervised-learning.

Reads tools/experiments/data-science/data/introduction-to-unsupervised-learning.json
(run tools/experiments/data-science/introduction-to-unsupervised-learning.py first).
Run:  python tools/figures/introduction-to-unsupervised-learning.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'introduction-to-unsupervised-learning'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
MK = ['o', '^', 's']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def wine_map():
    m = D['map']
    T, lab, y = np.array(m['T']), np.array(m['lab']), np.array(m['y'])
    od = np.array(m['outlier'])
    fig, (a1, a2) = new(8.6, 4.0, ncols=2, sharey=True)
    for c in range(3):
        k = lab == c
        a1.scatter(T[k, 0], T[k, 1], s=13, color=C.series[c], marker=MK[c], linewidths=0, alpha=0.85,
                   label=f'cluster {c + 1}')
        k = y == c
        a2.scatter(T[k, 0], T[k, 1], s=13, color=C.series[c], marker=MK[c], linewidths=0, alpha=0.85,
                   label=f'cultivar {c + 1}')
    top = np.argsort(-od)[:5]
    a1.scatter(T[top, 0], T[top, 1], s=110, facecolors='none', edgecolors=C.text, linewidths=1.2)
    a1.set_title('k-means clusters (k = 3), found without labels', fontsize=10.5)
    a2.set_title('cultivars, revealed afterwards', fontsize=10.5)
    for a in (a1, a2):
        a.set_xlabel(f'first principal component ({m["pve"][0]:.1%})')
        a.legend(loc='lower left', fontsize=9, framealpha=0.85, facecolor=C.surface, markerscale=1.4)
    a1.set_ylabel(f'second principal component ({m["pve"][1]:.1%})')
    fig.tight_layout()
    out(fig, 'wine-map.svg')


def choose():
    r = D['choose']
    k = [x['k'] for x in r]
    fig, (a1, a2) = new(8.0, 3.2, ncols=2)
    a1.plot(k, [x['wcss'] for x in r], marker='o', color=C.series[0])
    a1.set_xlabel('number of clusters k')
    a1.set_ylabel('within-cluster sum of squares')
    a2.plot(k, [x['sil'] for x in r], marker='o', color=C.series[1])
    a2.set_xlabel('number of clusters k')
    a2.set_ylabel('mean silhouette')
    best = int(np.argmax([x['sil'] for x in r]))
    a2.text(k[best] + 0.2, r[best]['sil'] + 0.004, f'{r[best]["sil"]:.3f} at k = {k[best]}', fontsize=10, color=C.text)
    fig.tight_layout()
    out(fig, 'choosing-k.svg')


wine_map()
choose()
