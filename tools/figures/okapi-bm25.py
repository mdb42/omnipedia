"""Figures for the okapi-bm25 article (/wiki/okapi-bm25).

Run with the system python:  python tools/figures/okapi-bm25.py [png_dir]
The curves are the BM25 term frequency component tf (k1 + 1) / (tf + k1 (1 - b + b L/Lavg)),
computed here; the worked example's numbers come from tools/experiments/cranfield/bm25_example.py.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'okapi-bm25'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def comp(tf, k1, b=0.75, rel_len=1.0):
    return tf * (k1 + 1) / (tf + k1 * (1 - b + b * rel_len))


# 1. Saturation for several k1, average-length document
tf = np.arange(0, 21)
fig, ax = new(7, 4.2)
ax.plot(tf, tf, color=C.muted, lw=1.2, ls=(0, (2, 3)))
ax.text(5.3, 5.6, 'raw tf', color=C.muted, fontsize=11, rotation=0)
styles = [('0', 0.0, '-', 'o'), ('0.5', 0.5, '--', 's'), ('1.2', 1.2, '-', 'D'), ('2', 2.0, '-.', '^'), ('5', 5.0, ':', 'v')]
for i, (lab, k1, ls, mk) in enumerate(styles):
    y = comp(tf, k1) if k1 > 0 else (tf > 0).astype(float)
    ax.plot(tf, y, color=C.series[i], lw=2, ls=ls, marker=mk, ms=5, markevery=[1, 2, 3, 5, 10, 20])
    ax.text(20.4, y[-1], f'$k_1$ = {lab}', color=C.text, fontsize=11, va='center')
ax.set_xlim(0, 23.5)
ax.set_ylim(0, 6.2)
ax.set_xticks([0, 1, 2, 3, 5, 10, 15, 20])
ax.set_xlabel('Occurrences of the term in the document, tf')
ax.set_ylabel('TF component (multiplies IDF)')
finish(fig, 'tf-saturation.svg')

# 2. Length normalization: the component for tf = 3 against relative length, several b
rl = np.linspace(0.1, 3.0, 300)
fig, ax = new(7, 4.0)
for i, (b, ls) in enumerate([(0.0, '-'), (0.25, '--'), (0.5, '-.'), (0.75, '-'), (1.0, ':')]):
    y = comp(3, 1.2, b, rl)
    ax.plot(rl, y, color=C.series[i], lw=2.4 if b == 0.75 else 2, ls=ls)
    ax.text(3.04, y[-1], f'b = {b:g}', color=C.text, fontsize=11, va='center')
for x in (0.5, 1.0, 2.0):
    ax.plot([x], [comp(3, 1.2, 0.75, x)], 'o', color=C.series[3], ms=7, mec=C.bg, zorder=3)
    ax.text(x + 0.04, comp(3, 1.2, 0.75, x) + 0.06, f'{comp(3, 1.2, 0.75, x):.2f}', fontsize=11, color=C.text)
ax.axvline(1, color=C.muted, lw=0.8, ls=(0, (2, 3)))
ax.text(1.03, 0.75, 'average length:\nevery b gives 1.57', color=C.muted, fontsize=11)
ax.set_xlim(0.1, 3.35)
ax.set_ylim(0.6, 2.2)
ax.set_xlabel('Document length relative to the average, $L_d / L_{avg}$')
ax.set_ylabel('TF component for tf = 3 ($k_1$ = 1.2)')
finish(fig, 'length-normalization.svg')
