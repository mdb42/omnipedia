"""Figures for the bernoulli-naive-bayes article (/wiki/bernoulli-naive-bayes).

Run with the system python:  python tools/figures/bernoulli-naive-bayes.py [png_dir]
Reads tools/experiments/reuters/data/reuters_more.json (made by reuters_more.py).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'bernoulli-naive-bayes'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
RM = json.load(open(Path(__file__).resolve().parents[1] / 'experiments/reuters/data/reuters_more.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. Multinomial and Bernoulli as the vocabulary grows (terms chosen by mutual information)
ks = RM['KS'] + [RM['V']]
mult = np.array(RM['curves']['mult-mi'] + [RM['mult_all']])
bern = np.array(RM['curves']['bern-mi'] + [RM['bern_all']])
fig, axs = new(7, 3.5, ncols=2, sharey=True)
for ax, j, title in zip(axs, (0, 1), ('micro-averaged F1', 'macro-averaged F1')):
    ax.plot(ks, mult[:, j], 'o-', color=C.series[0], ms=5)
    ax.plot(ks, bern[:, j], 's--', color=C.series[1], ms=5)
    ax.set_xscale('log')
    ax.set_title(title)
    ax.set_xlabel('features per category')
axs[0].set_ylim(0.35, 0.9)
axs[0].text(14, 0.62, 'multinomial', color=C.series[0], fontsize=10)
axs[0].text(800, 0.70, 'Bernoulli', color=C.series[1], fontsize=10)
axs[1].text(10000, 0.76, 'all\n18,135', color=C.muted, fontsize=9, ha='center')
finish(fig, 'vocabulary-size.svg')

# 2. Calibration: how often the category is right, by the posterior NB reported
bins = RM['calib']['bins']
labels = ['< 10⁻⁶', '10⁻⁶ to\n0.001', '0.001\nto 0.1', '0.1 to\n0.5', '0.5 to\n0.9', '0.9 to\n0.999', '0.999 to\n1 − 10⁻⁶', 'above\n1 − 10⁻⁶']
obs = [b[3] for b in bins]
pred = [b[4] for b in bins]
n = [b[2] for b in bins]
fig, ax = new(7, 3.9)
x = np.arange(len(bins))
ax.bar(x, obs, width=0.6, color=C.series[0], label='observed share in the category')
ax.plot(x, pred, 'D', color=C.series[1], ms=8, label='mean posterior reported by Naive Bayes')
for xi, o, k, pr in zip(x, obs, n, pred):
    clash = o - 0.02 < pr < o + 0.2          # diamond would sit on the label: put the label above it
    ax.text(xi, (pr + 0.05) if clash else o + 0.03, f'{o:.2f}\nn={k:,}', ha='center', va='bottom', fontsize=9, color=C.text)
ax.set_xticks(x, labels, fontsize=9)
ax.set_ylim(0, 1.3)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1])
ax.set_xlabel('posterior probability P(category | story) reported by Naive Bayes')
ax.legend(loc='upper left', fontsize=10)
finish(fig, 'calibration.svg')
