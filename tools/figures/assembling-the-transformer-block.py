"""Figure for the research article assembling-the-transformer-block.

architecture.svg: the finished model of github.com/mdb42/ml-demos gpt_text_model/train_gpt.py,
drawn from its classes (BigramLanguageModel, TransformerBlock, MultiHeadAttention,
SelfAttentionHead, FeedForwardLayer), with tensor shapes and the parameter counts that
tools/experiments/gpt/param_counts.py computes for the final hyperparameters.
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'gpt'))
from fdiag import arrow, blank, box, label  # noqa: E402
from param_counts import block_breakdown, emb, lin, ln, model  # noqa: E402
from wikifig import C, save  # noqa: E402

V, Cd, T, N = 65, 384, 256, 6
bb = block_breakdown()
total, _ = model('5_11')
attn = bb['query, key, value (6 heads)'] + bb['attention output projection']
ff = bb['feedforward expand (C -> 4C)'] + bb['feedforward contract (4C -> C)']

fig, ax = blank(7.0, 9.6, (0, 20), (0, 27.5))
X = 7.0      # main column
W = 9.6      # box width
R = 13.6     # right edge of the parameter column labels


def node(y, text, **kw):
    w, h = box(ax, X, y, kw.pop('w', W), kw.pop('h', 1.3), text, **kw)
    return y + h / 2, y - h / 2


def plus(y):
    ax.add_patch(FancyBboxPatch((X - 0.42, y - 0.42), 0.84, 0.84, boxstyle='circle,pad=0',
                                facecolor=C.surface2, edgecolor=C.text, linewidth=1.2, zorder=2))
    label(ax, X, y + 0.02, '+', size=13, color=C.text)


def params(y, n):
    label(ax, R, y, f'{n:,}', size=10, ha='left')


# input and embeddings
top, bot = node(26.3, 'character indices  idx   (B, T)', w=7.4, face=C.surface, edge=C.muted)
box(ax, 3.2, 23.9, 5.6, 1.6, 'token embedding\nV × C', edge=C.series[0])
box(ax, 9.9, 23.9, 5.6, 1.6, 'position embedding\nT × C', edge=C.series[0])
arrow(ax, (5.0, bot), (3.4, 24.85))
label(ax, 14.2, 25.9, 'arange(T)', size=10)
arrow(ax, (13.6, 25.5), (11.2, 24.85))
plus(21.9)
arrow(ax, (3.4, 23.1), (X - 0.42, 22.0))
arrow(ax, (9.9, 23.1), (X + 0.42, 22.0))
label(ax, R, 24.3, f'{emb(V, Cd):,} (token)', size=10, ha='left')
label(ax, R, 23.5, f'{emb(T, Cd):,} (position)', size=10, ha='left')
label(ax, X - 0.8, 21.0, 'x   (B, T, C)', size=10, ha='right')

# the block
ax.add_patch(FancyBboxPatch((1.2, 6.2), 11.6, 14.0, boxstyle='round,pad=0,rounding_size=0.3',
                            facecolor='none', edgecolor=C.accent, linewidth=1.2, linestyle='--', zorder=0))
label(ax, 1.5, 19.75, f'TransformerBlock, repeated N = {N} times', size=10.5, color=C.accent, ha='left')
arrow(ax, (X, 21.48), (X, 18.95))
t1, b1 = node(18.3, 'LayerNorm  (ln1)', h=1.1)
arrow(ax, (X, b1), (X, 16.75))
t2, b2 = node(15.7, 'multi-head causal self-attention\nH heads of size C/H, projection C→C', h=1.9, edge=C.series[1])
arrow(ax, (X, b2), (X, 13.85))
label(ax, X + 0.35, 14.25, 'dropout', size=10, ha='left')
plus(13.4)
# residual 1
ax.plot([X, 0.6, 0.6, X - 0.42], [19.3, 19.3, 13.4, 13.4], color=C.muted, lw=1.4, zorder=1)
arrow(ax, (1.6, 13.4), (X - 0.42, 13.4))
label(ax, 0.4, 16.4, 'residual', size=10, rotation=90)
params(18.3, 2 * Cd)
params(15.7, attn)

arrow(ax, (X, 12.98), (X, 11.85))
t3, b3 = node(11.3, 'LayerNorm  (ln2)', h=1.1)
arrow(ax, (X, b3), (X, 9.85))
t4, b4 = node(8.9, 'feedforward\nC → 4C → ReLU → C', h=1.8, edge=C.series[2])
arrow(ax, (X, b4), (X, 7.35))
label(ax, X + 0.35, 7.6, 'dropout', size=10, ha='left')
plus(6.9)
ax.plot([X, 0.6, 0.6], [12.3, 12.3, 6.9], color=C.muted, lw=1.4, zorder=1)
arrow(ax, (1.6, 6.9), (X - 0.42, 6.9))
params(11.3, 2 * Cd)
params(8.9, ff)
label(ax, R, 6.9, f'block: {sum(bb.values()):,}', size=10, ha='left', color=C.text)

# output
arrow(ax, (X, 6.48), (X, 5.25))
t5, b5 = node(4.7, 'final LayerNorm', h=1.1)
arrow(ax, (X, b5), (X, 3.3))
t6, b6 = node(2.75, 'LM head  (linear C → V)', h=1.1, edge=C.series[0])
arrow(ax, (X, b6), (X, 1.25))
label(ax, X, 0.7, 'logits (B, T, V) → softmax → next-character probabilities', size=10.5, color=C.text)
params(4.7, ln(Cd))
params(2.75, lin(Cd, V))

label(ax, R, 27.2, 'parameters', size=10.5, ha='left', color=C.text)
label(ax, 19.9, 21.2, f'C = {Cd}, H = {N}\nT = {T}, V = {V}\n\ntotal\n{total:,}', size=10.5,
      ha='right', va='top', color=C.text)

png = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if png:
    fig.savefig(png, dpi=110, facecolor=C.bg)
save(fig, 'assembling-the-transformer-block', 'architecture.svg')
