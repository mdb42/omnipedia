"""Figures for the classification-evaluation article (/wiki/classification-evaluation).

Run with the system python:  python tools/figures/classification-evaluation.py [png_dir]
Reads tools/experiments/reuters/data/reuters_more.json (made by reuters_more.py).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'classification-evaluation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
RM = json.load(open(Path(__file__).resolve().parents[1] / 'experiments/reuters/data/reuters_more.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. Precision, recall and F1 of the grain classifier as the threshold on its log odds moves
pr = RM['pr']['grain']
th, P, R, F = (np.array(pr[k]) for k in ('th', 'P', 'R', 'F'))
keep = (th > -60) & (th < 80)
fig, axs = new(7, 3.6, ncols=2, gridspec_kw={'width_ratios': [1.35, 1]})
ax = axs[0]
ax.plot(th[keep], P[keep], color=C.series[0], lw=1.8)
ax.plot(th[keep], R[keep], color=C.series[1], lw=1.8, ls='--')
ax.plot(th[keep], F[keep], color=C.series[2], lw=1.8, ls='-.')
ax.text(-58, 0.30, 'precision', color=C.series[0], fontsize=10)
ax.text(-58, 1.02, 'recall', color=C.series[1], fontsize=10)
ax.text(52, 0.58, 'F1', color=C.series[2], fontsize=10)
for x, lab, ha, dx in ((0, 'default\n0', 'right', -1.5), (pr['dev_th'], f'from dev\n{pr["dev_th"]:.1f}', 'left', 1.5)):
    ax.axvline(x, color=C.muted, lw=0.9, ls=(0, (2, 3)))
    ax.text(x + dx, 0.06, lab, fontsize=9, color=C.text, ha=ha)
ax.set_ylim(0, 1.1)
ax.set_xlabel('threshold on the log odds')
ax.set_title('category grain, 149 test stories')
ax = axs[1]
ax.plot(R, P, color=C.series[0], lw=1.8)
d = pr['default']; dv = pr['dev']
ax.plot([d[1]], [d[0]], 'o', color=C.text, ms=7)
ax.annotate(f'default\nP {d[0]:.2f}, R {d[1]:.2f}', (d[1], d[0]), (0.25, 0.2), fontsize=9, color=C.text,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.plot([dv[1]], [dv[0]], 's', color=C.text, ms=7)
ax.annotate(f'dev threshold\nP {dv[0]:.2f}, R {dv[1]:.2f}', (dv[1], dv[0]), (0.3, 0.5), fontsize=9, color=C.text,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.set_xlim(0, 1.02); ax.set_ylim(0, 1.05)
ax.set_xlabel('recall'); ax.set_ylabel('precision')
ax.set_title('precision against recall')
fig.subplots_adjust(wspace=0.3)
finish(fig, 'grain-threshold.svg')

# 2. Confusion matrix of the single-label eight-class problem, shaded by share of the true class
cm = RM['cm']
M = np.array(cm['M']); cls = cm['classes']
share = M / M.sum(1, keepdims=True)
fig, ax = new(6.4, 5.6)
ax.imshow(share, cmap=plt.matplotlib.colors.ListedColormap(['#16161e'] + C.seq[::-1][:0] + C.seq), vmin=0, vmax=1)
for i in range(len(cls)):
    for j in range(len(cls)):
        if M[i, j]:
            ax.text(j, i, str(M[i, j]), ha='center', va='center', fontsize=10,
                    color=C.bg if share[i, j] > 0.6 else C.text)
ax.set_xticks(range(len(cls)), cls, rotation=40, ha='right')
ax.set_yticks(range(len(cls)), [f'{c} ({M[i].sum()})' for i, c in enumerate(cls)])
ax.set_xlabel('predicted class')
ax.set_ylabel('true class (test stories)')
ax.grid(False)
for s in ax.spines.values():
    s.set_visible(False)
finish(fig, 'confusion-matrix.svg')
