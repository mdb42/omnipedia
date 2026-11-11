"""Figures for /library/generative-ai.

Reads tools/experiments/data-science/data/generative-ai.json
(run tools/experiments/data-science/generative-ai.py first).
Run:  python tools/figures/generative-ai.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'generative-ai'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


SEQ = LinearSegmentedColormap.from_list('seq', [C.bg, C.seq[3], C.seq[7], '#e8f1fd'])
S = np.array(D['samples'])                      # (10, 8, 64)
fig, axs = plt.subplots(10, 8, figsize=(5.2, 6.6))
for c in range(10):
    for j in range(8):
        ax = axs[c, j]
        ax.imshow(S[c, j].reshape(8, 8), cmap=SEQ, vmin=0, vmax=16, interpolation='nearest')
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)
    axs[c, 0].set_ylabel(str(c), rotation=0, labelpad=10, va='center', fontsize=11)
fig.subplots_adjust(wspace=0.08, hspace=0.08)
out(fig, 'generated-digits.svg')
