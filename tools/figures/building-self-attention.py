"""Figures for the research article building-self-attention.

masking.svg: the T x T weight matrices of the "mathematical trick" steps in
github.com/mdb42/ml-demos gpt_text_model (train_gpt_3_2.py and train_gpt_3_3.py), for T = 8:
the lower-triangular mask after masked_fill(-inf), and the softmax of it, which equals the
row-normalized lower-triangular matrix of step 3_2 (checked below).
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, save  # noqa: E402

T = 8
tril = np.tril(np.ones((T, T)))
avg = tril / tril.sum(axis=1, keepdims=True)                 # step 3_2
masked = np.where(tril == 0, -np.inf, 0.0)                     # the lecture: zeros, -inf above the diagonal (step 3_3 masks ones instead; same softmax)
soft = np.exp(masked - masked.max(axis=1, keepdims=True))
soft = soft / soft.sum(axis=1, keepdims=True)                  # F.softmax(W, dim=-1)
assert np.allclose(soft, avg)
assert np.allclose(avg.sum(axis=1), 1)

fig, axes = new(7.0, 3.9, ncols=2)
for ax, title in zip(axes, ['After masked_fill: 0 or −∞', 'After softmax: averaging weights']):
    ax.set_xlim(-0.5, T - 0.5)
    ax.set_ylim(T - 0.5, -0.5)
    ax.set_aspect('equal')
    ax.grid(False)
    ax.set_xticks(range(T))
    ax.set_yticks(range(T))
    ax.tick_params(length=0, labelsize=10)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlabel('position attended to (j)', fontsize=11)
    ax.set_title(title, fontsize=12, pad=8)
axes[0].set_ylabel('position attending (i)', fontsize=11)

for i in range(T):
    for j in range(T):
        future = j > i
        for k, ax in enumerate(axes):
            if future:
                face = C.surface
            elif k == 0:
                face = C.seq[2]
            else:
                face = C.seq[min(9, int(avg[i, j] * 9))]   # brighter = larger weight
            ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=face, edgecolor=C.grid, linewidth=0.8))
            if k == 0:
                txt, col = ('−∞', C.muted) if future else ('0', C.text)
            else:
                txt = '0' if future else ('1' if i == 0 else f'{avg[i, j]:.2f}'.lstrip('0'))
                col = C.muted if future else ('#0f0f13' if avg[i, j] > 0.7 else C.text)
            ax.text(j, i, txt, ha='center', va='center', fontsize=10 if k else 11, color=col)

fig.tight_layout(w_pad=2.0)
png = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if png:
    fig.savefig(png, dpi=110, facecolor=C.bg)
save(fig, 'building-self-attention', 'masking.svg')
