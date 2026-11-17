"""Figure for the library article `vector-search-on-disk-and-with-filters`.

filters.svg  recall@10 (top) and distance computations per query (bottom) against the selectivity of
             the filter, for a random filter (left) and a clustered one (right): medians over 30 seeds
             from data/filters-summary.json, written by
             tools/experiments/vectors/vector-search-on-disk-and-with-filters.py

Run: python tools/figures/vector-search-on-disk-and-with-filters.py   (system Python: needs matplotlib)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'vectors' / 'data'
summary = json.loads((DATA / 'filters-summary.json').read_text(encoding='utf-8'))
series = [('pre', 'filter first (scan)', 'o', '-'), ('post-100', 'after, list 100', 's', '--'),
          ('post-2k/s', 'after, list 2k/s', '^', '--'), ('during-a', 'during (a): traverse all', 'D', '-'),
          ('during-b', 'during (b): passing links only', 'v', ':'), ('during-c', 'during (c): two-hop lookup', 'P', ':')]
fig, axes = plt.subplots(2, 2, figsize=(8.6, 6.6), sharex=True)
for jcol, kind in enumerate(('random', 'clustered')):
    sel = sorted(summary[kind], key=float)
    x = [float(s) for s in sel]
    for (name, label, marker, ls), color in zip(series, C.series):
        axes[0, jcol].plot(x, [summary[kind][s][name]['recall'] for s in sel], marker=marker, ls=ls, color=color, label=label)
        axes[1, jcol].plot(x, [summary[kind][s][name]['dist'] for s in sel], marker=marker, ls=ls, color=color, label=label)
    axes[0, jcol].set_title(f'{kind} filter', fontsize=11)
    axes[1, jcol].set_xlabel('selectivity $s$ (share of the vectors that pass)')
    axes[1, jcol].set_yscale('log')
    for ax in axes[:, jcol]:
        ax.set_xscale('log')
        ax.set_xticks(x)
        ax.set_xticklabels([s for s in sel])
        ax.minorticks_off()
axes[0, 0].set_ylabel('recall@10')
axes[1, 0].set_ylabel('distance computations per query')
axes[0, 0].set_ylim(-0.03, 1.03)
axes[0, 1].set_ylim(-0.03, 1.03)
handles, labels = axes[0, 0].get_legend_handles_labels()
fig.legend(handles, labels, loc='lower center', ncol=3, fontsize=9)
fig.tight_layout(rect=(0, 0.09, 1, 1))
save(fig, 'vector-search-on-disk-and-with-filters', 'filters.svg')
