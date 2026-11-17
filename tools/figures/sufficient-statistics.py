"""Figure for /library/sufficient-statistics.

Reads tools/experiments/statistics/data/sufficient-statistics.json
(run tools/experiments/statistics/sufficient-statistics.py first).
Run:  python tools/figures/sufficient-statistics.py [png_dir]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'sufficient-statistics'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def efficiency():
    fig, ax = new(7.2, 3.8)
    ax.plot(D['lam'], D['eff200'], color=C.series[0])
    x0, y0 = D['at']
    ax.plot([x0], [y0], 'o', color=C.series[1], markersize=7, zorder=3)
    ax.annotate(f'horse kicks: mean {x0:.2f},\nfraction {y0:.3f}', xy=(x0, y0), xytext=(1.6, 0.86),
                color=C.text, fontsize=10, arrowprops=dict(arrowstyle='-', color=C.muted, linewidth=0.8))
    ax.text(4.2, 0.16, 'zeros are rare: the share\nof zeros wastes the data', color=C.text, fontsize=10)
    ax.set_xlim(0, 8)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel('Poisson mean λ')
    ax.set_ylabel('variance of the Rao–Blackwell estimator\n÷ variance of the share of zeros')
    out(fig, 'efficiency-of-share-of-zeros.svg')


efficiency()
