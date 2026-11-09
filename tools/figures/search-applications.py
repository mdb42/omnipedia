"""Figures for /wiki/search-applications.

Run with the system python:  python tools/figures/search-applications.py [png_dir]
The stream and the utility measures come from
tools/experiments/foundations/filtering_utility.py.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'foundations'))
from wikifig import plt, C, new, save  # noqa: E402
from filtering_utility import STREAM, scores  # noqa: E402

SLUG = 'search-applications'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# Utility against threshold: realized T11U (step) and expected utility (step)
thetas = np.linspace(0, 1, 2001)
U = [scores(t)['U'] for t in thetas]
EU = [scores(t)['EU'] for t in thetas]
fig, ax = new(7, 3.9)
ax.plot(thetas, EU, color=C.series[0], lw=2, label='expected utility')
ax.plot(thetas, U, color=C.series[1], lw=2, ls='--', label='realized utility (T11U)')
ax.axvline(1 / 3, color=C.muted, lw=1, ls=':')
ax.text(1 / 3 + 0.01, 0.4, 'threshold 1/3', color=C.text, fontsize=11)
ax.text(0.47, 6.55, 'expected: best at 1/3 (6.29)', color=C.series[0], fontsize=11)
ax.text(0.43, 1.9,'realized: what this\nstream happened to give', color=C.series[1], fontsize=11)
ys = -1.4
for _, p, r in STREAM:
    ax.plot([p], [ys], marker='o' if r else 'x', color=C.series[2] if r else C.muted,
            ms=8 if r else 7, mew=2, ls='none')
ax.text(0.01, ys - 1.15, 'documents by estimate:  o relevant   x not relevant', color=C.text, fontsize=11)
ax.set_xlim(0, 1)
ax.set_ylim(-3.3, 7.5)
ax.set_xlabel('delivery threshold (deliver if estimated P(relevant) > threshold)')
ax.set_ylabel('utility 2R+ minus N+')
finish(fig, 'filtering-utility.svg')
