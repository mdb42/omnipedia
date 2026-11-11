"""Figures for /library/prompt-engineering.

Reads tools/experiments/data-science/data/prompt-engineering.json
(run tools/experiments/data-science/prompt-engineering.py first).
Run:  python tools/figures/prompt-engineering.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'prompt-engineering'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


tok = D['tokens']
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
for ax, t in zip(axs, ['0.5', '1.0', '2.0']):
    row = D['rows'][t]
    p = np.array(row['p'])
    bars = ax.bar(range(5), p, color=C.series[0], width=0.7)
    for i, v in enumerate(p):
        ax.text(i, v + 0.02, f'{v:.2f}', ha='center', fontsize=9, color=C.text)
    ax.set_xticks(range(5))
    ax.set_xticklabels(tok, fontsize=9)
    ax.set_title(f't = {float(t):g}   (entropy {row["entropy"]:.2f} bits)', fontsize=11)
    ax.set_ylim(0, 1.0)
    ax.grid(axis='x', visible=False)
axs[0].set_ylabel('Probability of next token')
fig.tight_layout()
out(fig, 'temperature.svg')
