"""Figure for /library/normal-sampling-theory.

Reads tools/experiments/statistics/data/normal-sampling-theory.json
(run tools/experiments/statistics/normal-sampling-theory.py first).
Run:  python tools/figures/normal-sampling-theory.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'normal-sampling-theory'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def mean_and_sd():
    """Sample mean against sample standard deviation for 1,500 samples of 10: a normal population
    (no tilt) and the C-reactive protein population (strong tilt; log axes)."""
    fig, (ax, az) = new(7.4, 3.6, ncols=2)
    nm, ns = np.array(D['normal_mean']), np.array(D['normal_sd'])
    cm, cs = np.array(D['crp_mean']), np.array(D['crp_sd'])
    ax.scatter(nm, ns, s=5, color=C.series[0], alpha=0.55, linewidths=0)
    ax.set_xlabel('sample mean (mm Hg)')
    ax.set_ylabel('sample standard deviation')
    ax.set_title('normal population', fontsize=11)
    keep = cs > 0
    az.scatter(cm[keep], cs[keep], s=5, color=C.series[1], alpha=0.55, linewidths=0)
    az.set_xscale('log')
    az.set_yscale('log')
    az.set_xlabel('sample mean (mg/L, log scale)')
    az.set_title('C-reactive protein', fontsize=11)
    fig.tight_layout()
    out(fig, 'mean-and-sd.svg')


if __name__ == '__main__':
    mean_and_sd()
