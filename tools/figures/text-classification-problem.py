"""Figure for the text-classification-problem article (/wiki/text-classification-problem).

Run with the system python:  python tools/figures/text-classification-problem.py [png_dir]
Reads tools/experiments/reuters/data/reuters_more.json (made by reuters_more.py).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'text-classification-problem'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
RM = json.load(open(Path(__file__).resolve().parents[1] / 'experiments/reuters/data/reuters_more.json'))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


sizes = RM['stats']['sizes']
cats = list(sizes)[::-1]
tr = np.array([sizes[c][0] for c in cats]); te = np.array([sizes[c][1] for c in cats])
fig, ax = new(7, 4.2)
y = np.arange(len(cats))
ax.barh(y + 0.19, tr, height=0.36, color=C.series[0], label='training stories (of 7,769)')
ax.barh(y - 0.19, te, height=0.36, color=C.series[1], label='test stories (of 3,019)')
for yi, a, b in zip(y, tr, te):
    ax.text(a + 25, yi + 0.19, f'{a:,}', va='center', fontsize=9, color=C.text)
    ax.text(b + 25, yi - 0.19, f'{b:,}', va='center', fontsize=9, color=C.text)
ax.set_yticks(y, cats)
ax.grid(axis='y', visible=False)
ax.set_xlim(0, 3300)
ax.set_xlabel('stories labeled with the category')
ax.legend(loc='lower right', fontsize=10)
finish(fig, 'reuters-categories.svg')
