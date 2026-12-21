"""Figures for the k-means-in-practice article (/library/k-means-in-practice).

Run with the system python:  python tools/figures/k-means-in-practice.py [png_dir]
Data: tools/experiments/clustering/reuters_restarts.json (run reuters_restarts.py first).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'k-means-in-practice'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
D = json.load(open(ROOT / 'tools' / 'experiments' / 'clustering' / 'reuters_restarts.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. RSS against NMI for every K = 6 run
fig, ax = new(7, 4.2)
for i, (init, lab, mk) in enumerate([('random', 'random seeds', 'o'), ('kmeans++', 'k-means++', 's')]):
    runs = D['runs'][init]
    ax.scatter([r['rss'] for r in runs], [r['nmi'] for r in runs], s=22, marker=mk, color=C.series[i],
               alpha=0.75, edgecolor='none', label=f'{lab} ({len(runs)} runs)')
rss_all = np.array([r['rss'] for init in D['runs'] for r in D['runs'][init]])
nmi_all = np.array([r['nmi'] for init in D['runs'] for r in D['runs'][init]])
from scipy.stats import mannwhitneyu, spearmanr  # noqa: E402
print('Spearman correlation RSS vs NMI over all runs:', spearmanr(rss_all, nmi_all))
R = {k: np.array([r['rss'] for r in v]) for k, v in D['runs'].items()}
for k, v in R.items():
    print(f'{k}: {len(v)} runs, median RSS {np.median(v):.1f}, min {v.min():.1f}, max {v.max():.1f}')
print('Mann-Whitney random vs k-means++ RSS:', mannwhitneyu(R['random'], R['kmeans++']))
ax.set_xlabel('RSS (lower is tighter)')
ax.set_ylabel('NMI against the six categories')
ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=2, fontsize=11)
finish(fig, 'rss-vs-nmi.svg')

# 2. RSS against K, median and IQR over 30 k-means++ runs
Ks = sorted(int(k) for k in D['byK'])
med, lo, hi = [], [], []
for K in Ks:
    v = [r['rss'] for r in D['byK'][str(K)]]
    med.append(np.median(v)); lo.append(np.percentile(v, 25)); hi.append(np.percentile(v, 75))
best = [min(r['rss'] for r in D['byK'][str(K)]) for K in Ks]
fig, ax = new(7, 3.9)
ax.fill_between(Ks, lo, hi, color=C.series[0], alpha=0.25, lw=0)
ax.plot(Ks, med, color=C.series[0], marker='o', label='median of 30 runs (band: IQR)')
ax.plot(Ks, best, color=C.series[1], marker='s', ls='--', ms=5, label='lowest of 30 runs')
ax.axvline(6, color=C.muted, lw=0.9, ls=(0, (2, 3)))
ax.text(6.4, max(med) * 0.999, 'six categories', color=C.muted, fontsize=11, va='top')
ax.set_xscale('log')
ax.set_xticks(Ks)
ax.set_xticklabels([str(k) for k in Ks])
ax.minorticks_off()
ax.set_xlabel('Number of clusters K (log scale)')
ax.set_ylabel('RSS')
ax.legend(loc='lower left', fontsize=11)
finish(fig, 'rss-by-k.svg')
for K, m, l, h, b in zip(Ks, med, lo, hi, best):
    print(f'K={K}: median {m:.1f} IQR {l:.1f}-{h:.1f} best {b:.1f}')
