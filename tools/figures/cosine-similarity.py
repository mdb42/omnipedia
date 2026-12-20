"""Figures for the Cosine Similarity article (/library/cosine-similarity).

Run with the system python:  python tools/figures/cosine-similarity.py [png_dir]
Writes SVGs to app/static/wiki/cosine-similarity/. With png_dir, also writes PNG previews.
"""
import math
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Arc

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'cosine-similarity'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def arrow(ax, v, color, label, offset, ls='-', lw=2):
    ax.annotate('', xy=v, xytext=(0, 0),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=lw, linestyle=ls, shrinkA=0, shrinkB=0,
                                mutation_scale=14))
    ax.text(v[0] + offset[0], v[1] + offset[1], label, color=color, fontsize=11, ha='left', va='center')


def geometry():
    q, d, d2 = np.array([1, 1.]), np.array([3, 1.]), np.array([6, 2.])
    cos = q @ d / (np.linalg.norm(q) * np.linalg.norm(d))
    fig, (a, b) = new(7, 3.6, ncols=2, gridspec_kw={'width_ratios': [1.6, 1.2]})
    # left: raw vectors and distances
    arrow(a, d2, C.series[1], "d' = (6, 2), d doubled", (-2.6, 0.38), ls='--', lw=1.6)
    arrow(a, d, C.series[0], 'd = (3, 1)', (0.15, -0.3))
    arrow(a, q, C.series[2], 'q = (1, 1)', (-1.0, 0.45))
    for tip, dist, col, pos in [(d, np.linalg.norm(d - q), C.series[0], (2.0, 1.25)),
                                (d2, np.linalg.norm(d2 - q), C.series[1], (3.3, 1.88))]:
        a.plot([q[0], tip[0]], [q[1], tip[1]], ':', color=col, lw=1.4)
    a.annotate('2.00', xy=(2.0, 1.0), xytext=(1.55, 1.75), color=C.series[0], fontsize=11,
               arrowprops=dict(arrowstyle='-', color=C.series[0], lw=0.8))
    a.text(3.6, 1.72, '5.10', color=C.series[1], fontsize=11)
    a.add_patch(Arc((0, 0), 2.2, 2.2, theta1=math.degrees(math.atan2(1, 3)), theta2=45, color=C.text, lw=1.2))
    a.text(1.12, 0.62, 'θ', color=C.text, fontsize=12)
    a.set_xlim(-0.2, 6.6)
    a.set_ylim(-0.2, 2.6)
    a.set_aspect('equal')
    a.set_xlabel('weight of term 1')
    a.set_ylabel('weight of term 2')
    a.set_title('distances differ, angle is the same', fontsize=11)
    # right: unit circle, normalized vectors
    t = np.linspace(0, math.pi / 2, 200)
    b.plot(np.cos(t), np.sin(t), color=C.muted, lw=1)
    qh, dh = q / np.linalg.norm(q), d / np.linalg.norm(d)
    arrow(b, qh, C.series[2], 'q / |q|', (-0.15, 0.12))
    arrow(b, dh, C.series[0], "d/|d|, and\nalso d'/|d'|", (0.05, -0.02))
    b.plot([qh[0], dh[0]], [qh[1], dh[1]], ':', color=C.text, lw=1.4)
    chord = np.linalg.norm(qh - dh)
    b.text(0.86, 0.52, f'{chord:.3f}', color=C.text, fontsize=11)
    b.add_patch(Arc((0, 0), 0.6, 0.6, theta1=math.degrees(math.atan2(1, 3)), theta2=45, color=C.text, lw=1.2))
    b.text(0.33, 0.21, 'θ', color=C.text, fontsize=12)
    b.set_xlim(-0.05, 1.55)
    b.set_ylim(-0.05, 1.15)
    b.set_aspect('equal')
    b.set_xticks([0, 0.5, 1])
    b.set_yticks([0, 0.5, 1])
    b.set_title('after length normalization', fontsize=11)
    fig.tight_layout(w_pad=1.2)
    print(f'cos {cos:.3f}  chord {chord:.3f}  sqrt(2(1-cos)) {math.sqrt(2 * (1 - cos)):.3f}')
    finish(fig, 'angle-and-distance.svg')


if __name__ == '__main__':
    geometry()
