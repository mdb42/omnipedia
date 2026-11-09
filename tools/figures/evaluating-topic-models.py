"""Figures for the Evaluating Topic Models article (/wiki/evaluating-topic-models).

Run with the system python:  python tools/figures/evaluating-topic-models.py [png_dir]
The values in by-k.svg are the output of tools/experiments/topics/reuters_perplexity.py
(document completion and scikit-learn's figure) and reuters_lda.py (mean NPMI), rerun in
November 2026 with identical results. npmi-pairs.svg reads reuters_lda20_topics.json,
written by reuters_coherence_hand.py.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'evaluating-topic-models'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


K = [5, 10, 20, 40, 80]
completion = [1516.5, 1338.5, 1174.1, 1095.7, 1066.0]
sklearn = [2157.7, 2240.3, 2375.6, 2915.7, 4318.6]
npmi = [0.203, 0.242, 0.251, 0.208, 0.122]

fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.4))
a1.plot(K, completion, 'o-', color=C.series[0])
a1.plot(K, sklearn, 's--', color=C.series[1])
a1.set_xscale('log'); a1.set_xticks(K); a1.set_xticklabels(K); a1.minorticks_off()
a1.annotate('scikit-learn\'s\nreported figure', (40, sklearn[3]), xytext=(-70, 10), textcoords='offset points', color=C.series[1], fontsize=10)
a1.annotate('document\ncompletion', (40, completion[3]), xytext=(-30, 14), textcoords='offset points', color=C.series[0], fontsize=10)
a1.set_xlabel('number of topics $K$'); a1.set_ylabel('held-out perplexity')
a1.set_ylim(0, 4600)
a2.plot(K, npmi, 'D-', color=C.series[2])
a2.set_xscale('log'); a2.set_xticks(K); a2.set_xticklabels(K); a2.minorticks_off()
a2.annotate('peak at 20', (20, 0.251), xytext=(6, 6), textcoords='offset points', fontsize=10, color=C.series[2])
a2.set_xlabel('number of topics $K$'); a2.set_ylabel('mean NPMI, top ten words')
a2.set_ylim(0.1, 0.27)
fig.tight_layout()
finish(fig, 'by-k.svg')

data = json.load(open(HERE.parent / 'experiments' / 'topics' / 'reuters_lda20_topics.json'))
good = next(t for t in data['topics'] if t['words'][:2] == ['oil', 'gas'])
bad = next(t for t in data['topics'] if 'guilders' in t['words'][:5])
fig, axes = plt.subplots(2, 1, figsize=(6.2, 11.0), gridspec_kw={'hspace': 0.55})
for ax, t, name in ((axes[0], good, 'Energy production'), (axes[1], bad, 'Incoherent topic')):
    M = np.array(t['npmi10'])
    mask = np.triu(np.ones_like(M, bool))
    show = np.where(mask, np.nan, M)
    im = ax.imshow(show, cmap='RdBu', vmin=-1, vmax=1)
    ax.grid(False)
    w = t['words'][:10]
    ax.set_xticks(range(10)); ax.set_xticklabels(w, rotation=45, ha='right', fontsize=11)
    ax.set_yticks(range(10)); ax.set_yticklabels(w, fontsize=11)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(f"{name}\nmean NPMI {t['npmi_mean']:.3f}".replace('-', '−'), fontsize=11)
    for i in range(10):
        for j in range(i):
            v = M[i, j]
            ax.text(j, i, '−1' if v == -1 else f'{v:.1f}'.replace('-', '−'), ha='center', va='center', fontsize=10,
                    color='#ffffff' if abs(v) > 0.55 else '#0f0f13')
cb = fig.colorbar(im, ax=axes, shrink=0.5, pad=0.03)
cb.set_label('NPMI of the pair', color=C.text)
cb.outline.set_visible(False)
finish(fig, 'npmi-pairs.svg')
