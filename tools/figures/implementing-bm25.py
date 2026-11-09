"""Figure for the implementing-bm25 article: MAP of BM25 on all 225 Cranfield queries over a grid
of k1 and b, from tools/experiments/cranfield/data/bm25_grid.json (written by bm25_impl.py).

Run: python tools/figures/implementing-bm25.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

png = Path(sys.argv[1]) if len(sys.argv) > 1 else None
g = json.loads((HERE.parent / 'experiments' / 'cranfield' / 'data' / 'bm25_grid.json').read_text(encoding='utf-8'))
k1s, bs = g['k1'], g['b']
M = np.array(g['map'])

cmap = LinearSegmentedColormap.from_list('ramp', [C.seq[0], C.seq[-1]])
fig, ax = new(7, 4.6)
im = ax.imshow(M, origin='lower', aspect='auto', cmap=cmap, vmin=M.min(), vmax=M.max())
for i in range(len(k1s)):
    for j in range(len(bs)):
        v = M[i, j]
        dark = v > M.min() + 0.6 * (M.max() - M.min())
        ax.text(j, i, f"{v:.3f}"[1:], ha='center', va='center', fontsize=9,
                color='#0f0f13' if dark else C.text)
di, dj = k1s.index(1.2), bs.index(0.75)
ax.add_patch(plt.Rectangle((dj - 0.5, di - 0.5), 1, 1, fill=False, edgecolor=C.series[1], linewidth=2.2))
bi, bj = np.unravel_index(np.argmax(M), M.shape)
ax.add_patch(plt.Rectangle((bj - 0.5, bi - 0.5), 1, 1, fill=False, edgecolor=C.series[3], linewidth=2.2,
                           linestyle='--'))
ax.set_xticks(range(len(bs)))
ax.set_xticklabels([f"{b:g}" for b in bs])
ax.set_yticks(range(len(k1s)))
ax.set_yticklabels([f"{k:g}" for k in k1s])
ax.set_xlabel('b (length normalization)')
ax.set_ylabel('k1 (saturation)')
ax.grid(False)
ax.set_title('MAP on 225 Cranfield queries (solid box: default; dashed: best in grid)', fontsize=11)
cb = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
cb.ax.tick_params(colors=C.muted, labelcolor=C.text, labelsize=10)
cb.outline.set_edgecolor(C.muted)
fig.tight_layout()
if png:
    fig.savefig(png / 'bm25-grid.png', dpi=110, facecolor=C.bg)
save(fig, 'implementing-bm25', 'parameter-grid.svg')
