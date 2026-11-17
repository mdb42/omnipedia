"""Figure for /library/laws-of-large-numbers.

Reads tools/experiments/statistics/data/laws-of-large-numbers.json
(run tools/experiments/statistics/laws-of-large-numbers.py first).
Run:  python tools/figures/laws-of-large-numbers.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'laws-of-large-numbers'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def running_means():
    n = np.array(D['thin'])
    fig, axes = new(7.4, 3.6, ncols=3)
    panels = [('sbp', 'Blood pressures', D['mu'], (106, 147), 'mean 126.36'),
              ('pareto', 'Pareto, infinite variance', 3.0, (1, 7), 'mean 3'),
              ('cauchy', 'Cauchy, no mean', 0.0, (-8, 8), 'center 0')]
    for ax, (key, title, center, ylim, label) in zip(axes, panels):
        ax.axhline(center, color=C.text, linewidth=1, linestyle='--')
        for i, path in enumerate(D['paths'][key]):
            ax.plot(n, np.clip(path, ylim[0], ylim[1]), color=C.series[i], linewidth=1.1)
        ax.set_xscale('log')
        ax.set_xlim(1, 10_000)
        ax.set_ylim(*ylim)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel('draws n')
        ax.text(0.97, 0.04, label + ' (dashed)', transform=ax.transAxes, ha='right', color=C.text, fontsize=10)
    axes[0].set_ylabel('running mean')
    fig.tight_layout()
    out(fig, 'running-means.svg')


running_means()
