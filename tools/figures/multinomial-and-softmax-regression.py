"""Figure for /library/multinomial-and-softmax-regression.

Reads tools/experiments/statistics/data/multinomial-and-softmax-regression.json
(run tools/experiments/statistics/multinomial-and-softmax-regression.py first). System Python.
Run:  python tools/figures/multinomial-and-softmax-regression.py [png_dir]

health-probabilities.svg: the fitted distribution of self-rated health for a woman, stacked, against BMI at
age 50 (left) and against age at BMI 30 (right), from the NHANES fit with age, sex and BMI.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'multinomial-and-softmax-regression'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())
B = np.array(D['B'])                    # 4 inputs x 5 classes, Excellent column zero


def probs(X):
    Z = X @ B
    Z = Z - Z.max(axis=1, keepdims=True)
    E = np.exp(Z)
    return E / E.sum(axis=1, keepdims=True)


def panel(ax, x, X, xlabel, title):
    P = probs(X)
    cum = np.cumsum(P, axis=1)
    lower = np.zeros(len(x))
    colors = [C.series[0], C.series[2], C.series[3], C.series[1], C.series[7]]
    for k, name in enumerate(D['classes']):
        ax.fill_between(x, lower, cum[:, k], color=colors[k], alpha=0.9, linewidth=0)
        ax.plot(x, cum[:, k], color=C.bg, linewidth=1)
        mid = len(x) // 2 if k != 4 else int(len(x) * 0.8)
        y = (lower[mid] + cum[mid, k]) / 2
        if cum[mid, k] - lower[mid] > 0.04:
            ax.text(x[mid], y, name.lower(), ha='center', va='center', color='#0f0f13', fontsize=11)
        lower = cum[:, k]
    ax.set_xlim(x[0], x[-1])
    ax.set_ylim(0, 1)
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    ax.grid(False)


def main():
    fig, axes = plt.subplots(1, 2, figsize=(8.6, 3.9), sharey=True)
    lo, hi = D['bmi_range']
    bmi = np.linspace(round(lo), round(hi), 300)
    X = np.column_stack([np.ones_like(bmi), np.zeros_like(bmi), np.ones_like(bmi), (bmi - 30) / 5])
    panel(axes[0], bmi, X, 'body mass index (kg/m²)', 'woman aged 50')
    age = np.linspace(D['age_range'][0], D['age_range'][1], 300)
    X = np.column_stack([np.ones_like(age), (age - 50) / 10, np.ones_like(age), np.zeros_like(age)])
    panel(axes[1], age, X, 'age (years)', 'woman with BMI 30')
    axes[0].set_ylabel('fitted probability, stacked')
    if PNG:
        fig.savefig(PNG / 'health-probabilities.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, 'health-probabilities.svg')


if __name__ == '__main__':
    main()
