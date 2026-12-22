"""Consistent hashing ring for /library/distributed-crawling. Positions from
tools/experiments/crawling/host_assignment.py (section 3).

Run:  python tools/figures/distributed-crawling.py [png_dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'crawling'))
from wikifig import plt, C, new, save  # noqa: E402
import host_assignment as ha  # noqa: E402

SLUG = 'distributed-crawling'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
HOSTS = ha.FIGURE_HOSTS


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def xy(frac, r=1.0):
    a = math.pi / 2 - 2 * math.pi * frac          # 0 at the top, clockwise
    return r * math.cos(a), r * math.sin(a)


def ring_figure():
    pos, own = ha.ring(["A", "B", "C", "D"], 1, 0)
    pos5, own5 = ha.ring(["A", "B", "C", "D", "E"], 1, 0)
    a4 = ha.assign(HOSTS, (pos, own))
    a5 = ha.assign(HOSTS, (pos5, own5))
    col = {n: C.series[i] for i, n in enumerate("ABCDE")}
    fig, ax = new(7, 5.0)
    ax.set_axis_off()
    ax.set_aspect('equal')
    # arcs: each node owns the arc from the previous node point (exclusive) to its own point
    pts = sorted(zip([p / ha.RING for p in pos], own))
    for i, (p, n) in enumerate(pts):
        prev = pts[i - 1][0] - (1 if i == 0 else 0)
        t = np.linspace(prev, p, 200)
        ax.plot([xy(f)[0] for f in t], [xy(f)[1] for f in t], color=col[n], linewidth=5, solid_capstyle='butt')
    for p, n in pts:
        x, y = xy(p)
        ax.plot([x], [y], 'o', color=col[n], markersize=13, markeredgecolor=C.bg)
        lx, ly = xy(p + (0.012 if n == 'A' else -0.012 if n == 'B' else 0), 0.84)
        ax.text(lx, ly, n, color=col[n], fontsize=13, ha='center', va='center', fontweight='bold')
    pe = [p / ha.RING for p, n in zip(pos5, own5) if n == 'E'][0]
    x, y = xy(pe)
    ax.plot([x], [y], 's', color=col['E'], markersize=12, markerfacecolor='none', markeredgewidth=2)
    lx, ly = xy(pe - 0.012, 0.74)
    ax.text(lx, ly, 'E joins', color=col['E'], fontsize=12, ha='center', va='center')
    for h in HOSTS:
        f = ha.h32(h) / ha.RING
        x, y = xy(f, 1.0)
        ax.plot([x], [y], 'o', color=C.text, markersize=5)
        lx, ly = xy(f, 1.1)
        moved = a4[h] != a5[h]
        lab = f'{h} ({a4[h]}' + (' then E)' if moved else ')')
        ha_ = 'left' if x > 0.2 else ('right' if x < -0.2 else 'center')
        ax.text(lx, ly, lab, fontsize=11, color=C.series[4] if moved else C.text, ha=ha_, va='center')
    ax.annotate('', xy=xy(0.30, 0.55), xytext=xy(0.20, 0.55),
                arrowprops=dict(arrowstyle='-|>', color=C.muted, connectionstyle='arc3,rad=-0.15'))
    ax.text(*xy(0.25, 0.42), 'clockwise', color=C.muted, fontsize=11, ha='center', va='center')
    ax.set_xlim(-1.75, 1.75)
    ax.set_ylim(-1.25, 1.25)
    return fig


if __name__ == '__main__':
    out(ring_figure(), 'consistent-hashing-ring.svg')
