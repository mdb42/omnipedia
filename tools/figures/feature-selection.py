"""Figures for the feature-selection article (/wiki/feature-selection).

Run with the system python:  python tools/figures/feature-selection.py [png_dir]
Reads tools/experiments/reuters/data/reuters_more.json (made by reuters_more.py).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'feature-selection'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
RM = json.load(open(Path(__file__).resolve().parents[1] / 'experiments/reuters/data/reuters_more.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. F1 against the number of features, for each selection measure
ks = RM['KS']
spec = [('mult-mi', 'mutual information', 'o-'), ('mult-chi2', 'χ²', 's-'),
        ('mult-freq', 'frequency', '^-'), ('mult-mi+', 'MI, positive only', 'D--')]
fig, axs = new(7, 6.4, nrows=2, sharex=True)
for ax, j, title in zip(axs, (0, 1), ('micro-averaged F1', 'macro-averaged F1')):
    for i, (key, lab, st) in enumerate(spec):
        ax.plot(ks, np.array(RM['curves'][key])[:, j], st, color=C.series[i], ms=5, label=lab, lw=1.8)
    ax.axhline(RM['mult_all'][j], color=C.muted, lw=1, ls=(0, (3, 3)))
    ax.text(10, RM['mult_all'][j] + 0.008, f'all 18,135 terms: {RM["mult_all"][j]:.3f}', color=C.muted, fontsize=10)
    ax.set_title(title)
    ax.set_xscale('log')
axs[0].set_ylim(0.65, 0.86)
axs[1].set_ylim(0.52, 0.78)
axs[1].set_xlabel('features per category (log scale)')
fig.legend(*axs[0].get_legend_handles_labels(), loc='upper center', ncols=4, fontsize=10, bbox_to_anchor=(0.5, 1.0))
fig.subplots_adjust(top=0.9)
finish(fig, 'selection-curves.svg')

# 2. What each measure prefers: score against document frequency for every term, category grain
g = RM['grain_scatter']
df = np.array(g['df']); mi = np.array(g['mi']); x2 = np.array(g['chi2']); vocab = g['vocab']
fig, axs = new(7, 3.7, ncols=2)
for ax, s, name, col in ((axs[0], mi, 'mutual information (bits)', C.series[0]), (axs[1], x2, 'χ²', C.series[1])):
    order = np.lexsort((np.arange(len(s)), -s))
    top = np.zeros(len(s), bool); top[order[:50]] = True
    ax.scatter(df[~top], s[~top], s=4, color=C.muted, alpha=0.35, lw=0)
    ax.scatter(df[top], s[top], s=22, color=col, lw=0, label='top 50')
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.set_xlabel('training stories containing the term')
    ax.set_title(name)
    med = np.median(df[top])
    ax.axvline(med, color=col, lw=1, ls=(0, (3, 3)))
    ax.text(med * 1.15, s[top].min() * 0.25 if name == 'χ²' else 2e-6, f'median {med:.0f}', color=C.text, fontsize=10)
    for t in ('wheat', 'lt', 'barlei', 'from'):
        i = vocab.index(t)
        ax.annotate(t, (df[i], s[i]), (6, -2), textcoords='offset points', fontsize=10, color=C.text)
axs[0].set_ylim(1e-7, 0.5)
axs[1].set_ylim(1e-3, 1e4)
fig.subplots_adjust(wspace=0.32)
finish(fig, 'scores-by-df.svg')
