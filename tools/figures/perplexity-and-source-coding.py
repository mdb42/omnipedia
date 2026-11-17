"""Figures for /library/perplexity-and-source-coding.

1. context-length.svg: bits per character of character n-gram models of Tiny Shakespeare by
   context length, on the training text (maximum likelihood counts) and on the validation text
   (add-0.01 smoothing), with the reference levels the article quotes.
2. blocks.svg: bits per symbol of Huffman codes on blocks of the two-symbol source "space or not".

Run with the system python:  python tools/figures/perplexity-and-source-coding.py
Reads tools/experiments/statistics/data/perplexity-and-source-coding.json, written by
tools/experiments/statistics/perplexity-and-source-coding.py (run that first).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'perplexity-and-source-coding'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))

# ---- 1. context length
rows = d['ngram']
ks = [r['k'] for r in rows]
train = [r['train'] for r in rows]
val = [r['val'][2] for r in rows]          # alpha = 0.01
fig, ax = new(7, 4.3)
ax.plot(ks, train, color=C.series[0], marker='o')
ax.plot(ks, val, color=C.series[1], marker='s', ls='--')
ax.text(ks[-1] + 0.12, train[-1], f'training text\n{train[-1]:.2f}', color=C.series[0], fontsize=11, va='center')
ax.text(ks[-1] + 0.12, val[-1], f'validation text\n{val[-1]:.2f}', color=C.series[1], fontsize=11, va='center')
kbest = min(range(len(val)), key=val.__getitem__)
ax.annotate(f'lowest: {val[kbest]:.2f} bits\n(perplexity {2 ** val[kbest]:.1f})', (ks[kbest], val[kbest]),
            xytext=(ks[kbest] - 1.9, val[kbest] + 1.25), color=C.text, fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
for y, lab in ((d['uniform_bits'], f'uniform over 65 characters, {d["uniform_bits"]:.2f}'),
               (d['gpt_bits'], f'Transformer (cited run), {d["gpt_bits"]:.2f}')):
    ax.axhline(y, color=C.muted, lw=1, ls=':')
    ax.text(7.85, y + 0.07, lab, color=C.muted, fontsize=11, ha='right', va='bottom')
ax.set_xlabel('context length (earlier characters the model conditions on)')
ax.set_ylabel('bits per character')
ax.set_xlim(-0.3, 7.9)
ax.set_ylim(0, 6.6)
ax.set_xticks(ks)
ax.grid(axis='x', visible=False)
if PNG:
    fig.savefig(Path(PNG) / 'context-length.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'context-length.svg')

# ---- 2. blocks
blocks = {int(k): v for k, v in d['blocks'].items()}
ns = sorted(blocks)
Hb = d['Hb']
fig, ax = new(7, 3.8)
ax.plot(ns, [Hb + 1 / n for n in ns], color=C.series[1], ls='--', marker='s')
ax.plot(ns, [blocks[n] for n in ns], color=C.series[0], marker='o')
ax.axhline(Hb, color=C.muted, lw=1, ls=':')
ax.text(11.3, Hb - 0.03, f'entropy {Hb:.4f}', color=C.muted, fontsize=11, va='top', ha='right')
ax.text(4.3, 0.93, 'upper bound, entropy + 1/n', color=C.series[1], fontsize=11)
ax.text(1.0, 0.49, 'Huffman code on blocks of n', color=C.series[0], fontsize=11, va='bottom')
ax.set_xlabel('block length n')
ax.set_ylabel('bits per symbol')
ax.set_xticks(ns)
ax.set_xlim(0.6, 11.4)
ax.set_ylim(0.45, 1.7)
ax.grid(axis='x', visible=False)
if PNG:
    fig.savefig(Path(PNG) / 'blocks.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'blocks.svg')
