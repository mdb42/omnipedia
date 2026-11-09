"""Figures for the probability-for-information-retrieval article.

Run with the system python:  python tools/figures/probability-for-information-retrieval.py [png_dir]
Numbers match tools/experiments/cranfield/probability_primer.py.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'probability-for-information-retrieval'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def posterior(prior, lr):
    o = prior / (1 - prior) * lr
    return o / (1 + o)


# 1. Posterior against prior for three likelihood ratios
prior = np.logspace(-4, -0.0005, 400)
fig, ax = new(7, 4.0)
for i, (lr, ls, lab) in enumerate([(6, ':', 'term 2 alone (LR 6)'), (16, '--', 'term 1 alone (LR 16)'),
                                   (96, '-', 'both terms (LR 16 × 6 = 96)')]):
    ax.plot(prior, posterior(prior, lr), color=C.series[i], ls=ls, lw=2, label=lab)
ax.plot(prior, prior, color=C.muted, lw=1, ls=(0, (2, 3)))
ax.text(0.13, 0.04, 'no evidence:\nposterior = prior', color=C.muted, fontsize=11)
ax.axvline(0.01, color=C.muted, lw=0.8)
for lr, col in ((16, C.series[1]), (96, C.series[2])):
    y = posterior(0.01, lr)
    ax.plot([0.01], [y], 'o', color=col, ms=8, mec=C.bg, zorder=3)
    ax.text(0.0115, y + 0.03, f'{y:.3f}', color=C.text, fontsize=11)
ax.set_xscale('log')
ax.set_xlim(1e-4, 1)
ax.set_ylim(0, 1.02)
ax.set_xticks([1e-4, 1e-3, 1e-2, 1e-1, 1])
ax.set_xticklabels(['0.0001', '0.001', '0.01', '0.1', '1'])
ax.set_xlabel('Prior probability of relevance P(R = 1)')
ax.set_ylabel('Posterior P(R = 1 | evidence)')
ax.legend(loc='upper left', fontsize=10.5)
finish(fig, 'posterior-vs-prior.svg')

# 2. Evidence adds on the log-odds scale
lo0 = math.log(0.01 / 0.99)
steps = [('prior', lo0), ('+ log 16', math.log(16)), ('+ log 6', math.log(6))]
fig, ax = new(7, 2.6)
ax.axhline(0, color=C.muted, lw=1)
pos = lo0
ax.plot([pos], [0], 'o', color=C.series[0], ms=9, zorder=3)
ax.text(pos, 0.35, f'prior\n{pos:.2f}', ha='center', va='bottom', fontsize=11, color=C.text)
for i, (lab, d) in enumerate(steps[1:], 1):
    ax.annotate('', (pos + d, -0.25 * i), (pos, -0.25 * i),
                arrowprops=dict(arrowstyle='-|>', color=C.series[i], lw=2.2, mutation_scale=14))
    ax.text(pos + d / 2, -0.25 * i - 0.1, f'{lab} = +{d:.2f}', ha='center', va='top', fontsize=11, color=C.text)
    pos += d
    ax.plot([pos], [0], 'o', color=C.series[i], ms=9, zorder=3)
    prob = math.exp(pos) / (1 + math.exp(pos))
    ax.text(pos, 0.35, f'{pos:.2f}\np = {prob:.3f}', ha='center', va='bottom', fontsize=11, color=C.text)
ax.axvline(0, color=C.muted, lw=0.8, ls=(0, (2, 3)))
ax.text(0.08, -0.85, 'log odds 0\n(p = 0.5)', color=C.muted, fontsize=11, va='center')
ax.set_xlim(-5.2, 1.3)
ax.set_ylim(-1.05, 1.15)
ax.set_yticks([])
ax.spines['left'].set_visible(False)
ax.grid(False)
ax.set_xlabel('Log odds of relevance (natural log)')
finish(fig, 'log-odds-line.svg')
