"""Figures for /library/ndcg.

Run with the system python:  python tools/figures/ndcg.py
The worked example is the article's: system grades 3, 2, 3, 0, 1, 2; all judged documents are
these six, so the ideal ranking is 3, 3, 2, 2, 1, 0. A PNG copy goes to $WIKIFIG_PNG if set.
"""
import math
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'eval_measures'))
from wikifig import plt, C, new, save  # noqa: E402
from measures import dcg  # noqa: E402

SLUG = 'ndcg'
PNG = os.environ.get('WIKIFIG_PNG')
SYS = [3, 2, 3, 0, 1, 2]
IDEAL = sorted(SYS, reverse=True)


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def cumulative():
    ks = list(range(1, 7))
    fig, (a1, a2) = new(width=7.4, height=3.6, ncols=2)
    d = [dcg(SYS, k) for k in ks]; i = [dcg(IDEAL, k) for k in ks]
    a1.plot(ks, i, '--s', color=C.series[1], ms=6)
    a1.plot(ks, d, '-o', color=C.series[0], ms=6)
    a1.fill_between(ks, d, i, color=C.series[1], alpha=0.15, lw=0)
    a1.text(2.6, 7.35, 'IDCG@k (ideal)', color=C.series[1], fontsize=10.5)
    a1.text(3.4, 5.25, 'DCG@k (system)', color=C.series[0], fontsize=10.5, va='top')
    a1.set_xlabel('rank cutoff k'); a1.set_ylabel('cumulative discounted gain')
    a1.set_title('linear gain')
    a1.set_xticks(ks); a1.set_ylim(0, 8.2)
    nl = [a / b for a, b in zip(d, i)]
    ne = [dcg(SYS, k, 'exp') / dcg(IDEAL, k, 'exp') for k in ks]
    a2.plot(ks, nl, '-o', color=C.series[0], ms=6, label='linear gain')
    a2.plot(ks, ne, '--^', color=C.series[2], ms=6, label='exponential gain')
    a2.set_ylim(0.7, 1.03); a2.set_xticks(ks); a2.set_xlim(0.7, 6.8)
    a2.set_xlabel('rank cutoff k'); a2.set_ylabel('nDCG@k')
    a2.legend(loc='lower left', fontsize=10)
    a2.set_title('normalized')
    fig.tight_layout(w_pad=2.0)
    out(fig, 'dcg-by-cutoff.svg')


def discounts():
    i = np.arange(1, 21)
    fig, ax = new(width=7, height=3.8)
    ax.plot(i, 1 / np.log2(i + 1), '-o', color=C.series[0], ms=4, label='1 / log₂(i + 1)  (common form)')
    jk = np.where(i < 2, 1.0, 1 / np.log2(np.maximum(i, 2)))
    ax.plot(i, jk, '--s', color=C.series[1], ms=4, label='Järvelin and Kekäläinen, b = 2')
    ax.plot(i, 0.8 ** (i - 1), ':^', color=C.series[2], ms=4, label='0.8^(i−1)  (patience 0.8)')
    ax.plot(i, 1 / i, '-.v', color=C.series[3], ms=4, label='1 / i')
    ax.set_xlim(0.5, 20.5); ax.set_ylim(0, 1.05)
    ax.set_xticks([1, 2, 3, 5, 10, 15, 20])
    ax.set_xlabel('rank i'); ax.set_ylabel('weight of rank i')
    ax.legend(loc='upper right', fontsize=10)
    out(fig, 'discounts.svg')


if __name__ == '__main__':
    cumulative()
    discounts()
