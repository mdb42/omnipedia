"""Figure for /library/cross-entropy-and-kl-divergence.

two-directions.svg: the reverse divergence D(q_A || p) of the uniform distribution on the k most
frequent characters of the Tiny Shakespeare text from the text's character distribution p, for
k = 1..65, with its minimum marked, and the forward divergence D(p || q_A), which is finite only
at k = 65.

Run with the system python:  python tools/figures/cross-entropy-and-kl-divergence.py
Reads tools/experiments/statistics/data/cross-entropy-and-kl-divergence.json, written by
tools/experiments/statistics/cross-entropy-and-kl-divergence.py (run that first).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'cross-entropy-and-kl-divergence'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))
ks, rev, kb, fwd = d['k'], d['reverse'], d['best_k'], d['forward_k65']

fig, ax = new(7, 4.0)
ax.plot(ks, rev, color=C.series[0], marker='o', ms=3.5, lw=1.6)
ax.plot([kb], [rev[kb - 1]], marker='o', ms=9, mfc='none', mec=C.text, mew=1.4)
ax.annotate(f'minimum: {rev[kb - 1]:.4f} nats at k = {kb}', (kb, rev[kb - 1]), xytext=(kb + 3, 0.12), color=C.text, fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.text(4.5, rev[0], f'k = 1 (the space alone): {rev[0]:.4f}', color=C.series[0], fontsize=11, va='center')
ax.text(64, rev[-1] + 0.07, f'reverse, k = 65: {rev[-1]:.4f}', color=C.series[0], fontsize=11, ha='right', va='bottom')
ax.plot([65], [fwd], marker='s', ms=8, color=C.series[1], ls='none')
ax.annotate(f'forward, finite only at k = 65: {fwd:.4f}', (65, fwd), xytext=(33.5, 0.27), color=C.series[1], fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.set_xlabel('k: the model is uniform on the k most frequent characters')
ax.set_ylabel('divergence (nats)')
ax.set_xlim(0, 67)
ax.set_ylim(0, 2.05)
ax.set_xticks([1, 10, 20, 30, 40, 50, 60, 65])
if PNG:
    fig.savefig(Path(PNG) / 'two-directions.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'two-directions.svg')
