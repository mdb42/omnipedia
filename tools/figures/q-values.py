"""Figure for /library/q-values.

p-histograms.svg: histograms (20 bins of width 0.05) of the 878 two-sided Fisher p-values of the Reuters grain
terms, and of the same tests after the permutation of the grain labels with seed 1; dotted line at the height
of a uniform distribution of 878 p-values, dashed line at Storey's estimate pi_0-hat(0.5) times that height.

Run with the system python:  python tools/figures/q-values.py
Reads tools/experiments/statistics/data/q-values.json, written by tools/experiments/statistics/q-values.py.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'q-values'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))
g, p = d['grain'], d['perm']
m = g['m']
flat = m / 20
pi0 = g['pi0_grid']['0.5']
lefts = [i * 0.05 for i in range(20)]

fig, axes = plt.subplots(1, 2, figsize=(8.6, 4.0), sharey=True)
for ax, counts, title in ((axes[0], g['hist_counts'], 'grain labels'), (axes[1], p['hist_counts_perm1'], 'permuted labels (seed 1)')):
    ax.bar(lefts, counts, width=0.05, align='edge', color=C.series[0], edgecolor=C.bg, linewidth=0.6)
    ax.axhline(flat, color=C.text, ls=':', lw=1.4)
    ax.set_xlim(0, 1)
    ax.set_yscale('log')
    ax.set_ylim(2, 700)
    ax.set_xlabel('p-value')
    ax.set_title(title)
axes[0].axhline(pi0 * flat, color=C.series[1], ls='--', lw=1.6)
axes[0].annotate(f'Storey: {pi0:.3f} x {flat:.1f} = {pi0 * flat:.1f}', (0.62, pi0 * flat), xytext=(0.36, 110), color=C.series[1],
                 fontsize=11, va='center', arrowprops=dict(arrowstyle='-', color=C.series[1], lw=0.8))
axes[0].text(0.52, flat * 1.12, f'uniform: {flat:.1f} per bin', color=C.text, fontsize=11, va='bottom')
axes[0].annotate(f'{g["hist_counts"][0]} p-values at most 0.05', (0.05, g['hist_counts'][0]), xytext=(0.15, 470),
                 color=C.text, fontsize=11, va='center', arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
axes[1].annotate(f'{p["hist_counts_perm1"][-1]} in the last bin', (0.975, p['hist_counts_perm1'][-1]), xytext=(0.35, 250),
                 color=C.text, fontsize=11, va='center', arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
axes[0].set_ylabel('terms per bin (log scale)')
for ax in axes:
    ax.set_yticks([2, 5, 10, 20, 50, 100, 200, 500])
    ax.set_yticklabels(['2', '5', '10', '20', '50', '100', '200', '500'])
    ax.minorticks_off()
fig.tight_layout()
if PNG:
    fig.savefig(Path(PNG) / 'p-histograms.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'p-histograms.svg')
