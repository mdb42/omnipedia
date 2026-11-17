"""Figures for /library/maximum-entropy-distributions.

1. oil-gaps.svg: the share of the 1,038 gaps of "oil" in Reuters-21578 that exceed g, against the
   geometric distribution with the same mean, on a logarithmic scale.
2. softmax-entropy.svg: the greatest entropy available at each expected score for the characters
   that follow "T" in Tiny Shakespeare (the softmax family), with the three temperatures of the
   article and one competitor marked.

Run with the system python:  python tools/figures/maximum-entropy-distributions.py
Reads tools/experiments/statistics/data/maximum-entropy-distributions.json, written by
tools/experiments/statistics/maximum-entropy-distributions.py (run that first).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'maximum-entropy-distributions'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))

# ---- 1. gaps of oil
counts = dict((int(g), c) for g, c in d['oil']['counts'])
n, theta = d['oil']['n'], d['oil']['theta']
gs = list(range(0, max(counts) + 1))
surv, left = [], n
for g in gs:
    left -= counts.get(g, 0)
    surv.append(left / n)
fig, ax = new(7, 4.0)
keep = [(g, s) for g, s in zip(gs, surv) if s > 0]
ax.step([g for g, _ in keep], [s for _, s in keep], where='post', color=C.series[0])
ax.plot(gs, [(1 - theta) ** g for g in gs], color=C.series[1], ls='--')
ax.set_yscale('log')
ax.set_xlabel('gap g between consecutive stories that contain "oil"')
ax.set_ylabel('share of gaps greater than g')
ax.text(64, 0.012, 'the 1,038 gaps', color=C.series[0], fontsize=11)
ax.text(3, 0.0016, 'geometric distribution\nwith the same mean, 10.39', color=C.series[1], fontsize=11, va='center')
ax.set_xlim(0, 108)
ax.set_ylim(5e-4, 1.2)
if PNG:
    fig.savefig(Path(PNG) / 'oil-gaps.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'oil-gaps.svg')

# ---- 2. softmax
s = d['softmax']
fig, ax = new(7, 4.0)
ax.plot([c[0] for c in s['curve']], [c[1] for c in s['curve']], color=C.series[0])
for T, score, Hh in s['points']:
    ax.plot([score], [Hh], marker='o', color=C.series[0])
    ax.annotate(f'T = {T:g}\n{Hh:.2f} bits', (score, Hh), xytext=(score + 0.12, Hh - 0.62), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
mx, my = s['mix']
ax.plot([mx], [my], marker='s', color=C.series[1])
ax.annotate(f'mixture with the uniform,\nsame expected score: {my:.2f} bits', (mx, my), xytext=(mx - 2.6, my - 1.5),
            color=C.series[1], fontsize=11, arrowprops=dict(arrowstyle='-', color=C.series[1], lw=0.8))
ax.text(-6.6, 1.5, 'greatest entropy\nat each expected score\n(the softmax family)', color=C.series[0], fontsize=11, va='top')
ax.set_xlabel('expected score, E[ln p*] (nats)')
ax.set_ylabel('entropy (bits)')
ax.set_ylim(0, 4.9)
if PNG:
    fig.savefig(Path(PNG) / 'softmax-entropy.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'softmax-entropy.svg')
