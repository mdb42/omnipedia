"""Figures for Strengths and Limits of the Vector Space Model (/library/vector-space-model-limits).

Run with the system python:  python tools/figures/vector-space-model-limits.py [png_dir]
Writes SVGs to app/static/wiki/vector-space-model-limits/. With png_dir, also PNG previews.
Vectors from tools/experiments/vsm/running_example.py (ntc weights, Rocchio 1, 0.75, 0.15).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'vsm'))
from wikifig import plt, C, new, save  # noqa: E402
import running_example as rx  # noqa: E402

SLUG = 'vector-space-model-limits'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def rocchio_plane():
    V = {d: rx.weigh(c, 'ntc') for d, c in rx.DOCS.items()}
    q0 = rx.weigh(rx.QUERY, 'ntc')
    qm = rx.rocchio(q0, [V['d1'], V['d3']], [V['d2']])
    cen = {t: (V['d1'].get(t, 0) + V['d3'].get(t, 0)) / 2 for t in rx.TERMS}

    def xy(v):
        return v.get('insurance', 0.0), v.get('auto', 0.0)

    fig, ax = new(7, 4.4)

    def arrow(v, col, ls='-', lw=2):
        ax.annotate('', xy=xy(v), xytext=(0, 0),
                    arrowprops=dict(arrowstyle='-|>', color=col, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0,
                                    mutation_scale=14))

    arrow(q0, C.series[0])
    arrow(qm, C.series[3])
    for d, mk in [('d1', 'o'), ('d3', 'o'), ('d2', 'X')]:
        x, y = xy(V[d])
        ax.plot([x], [y], mk, color=C.series[2] if d != 'd2' else C.series[1], ms=8, zorder=3)
    x, y = xy(cen)
    ax.plot([x], [y], 'P', color=C.series[2], ms=9, zorder=3)
    ax.text(0.68 + 0.03, 0.0 + 0.05, 'd1 (relevant)', color=C.series[2], fontsize=11)
    ax.text(0.551 + 0.03, 0.827, 'd3 (relevant)', color=C.series[2], fontsize=11, va='center')
    ax.text(0.0 + 0.04, 0.408, 'd2 (not relevant)', color=C.series[1], fontsize=11, va='center')
    ax.text(x + 0.03, y + 0.04, 'centroid of\nrelevant', color=C.series[2], fontsize=11)
    ax.text(0.862 - 0.02, -0.075, '$\\vec q_0$', color=C.series[0], fontsize=12, ha='center')
    qx, qy = xy(qm)
    ax.text(qx + 0.03, qy, '$\\vec q_m$', color=C.series[3], fontsize=12, va='center')
    ax.set_xlim(-0.05, 1.55)
    ax.set_ylim(-0.12, 0.95)
    ax.set_aspect('equal')
    ax.set_xlabel('weight of insurance')
    ax.set_ylabel('weight of auto')
    print('q0', xy(q0), 'qm', xy(qm), 'centroid', xy(cen))
    finish(fig, 'rocchio-plane.svg')


if __name__ == '__main__':
    rocchio_plane()
