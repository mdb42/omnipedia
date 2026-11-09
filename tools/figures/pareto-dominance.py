"""Figures for /wiki/pareto-dominance.

Data come from tools/experiments/evolution/pareto_basics.py (the cantilever beam of Deb, 2001,
and Deb's 1999 bimodal problem) and pareto_scan.py (eight hand-picked designs).

    python tools/figures/pareto-dominance.py [png_dir]

With png_dir, also writes PNG previews there.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import pareto_basics as pb  # noqa: E402
import pareto_scan as ps  # noqa: E402

SLUG = 'pareto-dominance'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


BOX = dict(boxstyle='round,pad=0.2', fc=C.bg, ec='none', alpha=0.85)


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


D_MIN = max((32 * pb.P * 200 / (math.pi * pb.S_Y)) ** (1 / 3),
            (64 * pb.P * 200 ** 3 / (3 * pb.E * math.pi * pb.DELTA_MAX)) ** 0.25)
K = pb.deflection(D_MIN, 200) * pb.weight(D_MIN, 200) ** 2   # front: f2 = K / f1^2


def front_curve(n=400):
    d = np.linspace(D_MIN, 50, n)
    return pb.RHO * np.pi * d ** 2 * 200 / 4, 64 * pb.P * 200 ** 3 / (3 * pb.E * np.pi * d ** 4)


# ---------------------------------------------------------------------------
def fig_dominance():
    F = ps.objectives()
    fig, ax1 = new(5.2, 3.9)
    a = F['A']
    xmax, ymax = 1.5, 2.6
    # left: quadrants around A
    ax1.fill_between([a[0], xmax], a[1], ymax, color=C.series[1], alpha=0.22, lw=0)
    ax1.fill_between([0, a[0]], 0, a[1], color=C.series[2], alpha=0.22, lw=0)
    ax1.axvline(a[0], color=C.muted, lw=0.8, ls='--')
    ax1.axhline(a[1], color=C.muted, lw=0.8, ls='--')
    ax1.text(0.82, 2.45, 'dominated\nby A', color=C.text, ha='center', va='top', fontsize=10.5)
    ax1.text(0.245, 0.75, 'would\ndominate A', color=C.text, ha='center', va='center', fontsize=10.5)
    ax1.text(0.245, 2.25, 'incomparable', color=C.muted, ha='center', fontsize=10.5)
    ax1.text(1.0, 0.95, 'incomparable', color=C.muted, ha='center', fontsize=10.5)
    for k, mk, dx, dy, ha in [('A', 'o', 0.04, 0.08, 'left'), ('B', 's', 0.04, 0.06, 'left'),
                              ('C', '^', 0.04, 0.06, 'left')]:
        ax1.plot(*F[k], marker=mk, color=C.text, ms=7, ls='none')
        ax1.text(F[k][0] + dx, F[k][1] + dy, k, color=C.text, ha=ha, fontsize=11, weight='bold')
    ax1.set_xlim(0, xmax)
    ax1.set_ylim(0, ymax)
    ax1.set_xlabel('weight $f_1$ (kg)')
    ax1.set_ylabel('deflection $f_2$ (mm)')
    ax1.set_title('The four regions around A')
    fig.tight_layout()
    out(fig, 'dominance-regions.svg')


def fig_scan():
    F = ps.objectives()
    fig, ax2 = new(5.6, 3.9)
    rows = ps.scan(F)
    nd = [r[0] for r in rows if r[4]]
    fx, fy = front_curve()
    ax2.plot(fx, fy, color=C.series[0], lw=1.6, ls='--')
    ax2.text(0.62, 1.15, 'exact front\n($l$ = 200 mm)', color=C.series[0], fontsize=10.5)
    # staircase of the non-dominated designs (boundary of the region they dominate)
    pts = sorted(F[k] for k in nd)
    sx, sy = [pts[0][0]], [3.5]
    for i, p in enumerate(pts):
        sx += [p[0], p[0]]
        sy += [sy[-1], p[1]]
    sx.append(3.4)
    sy.append(pts[-1][1])
    ax2.plot(sx[1:], sy[1:], color=C.series[1], lw=1.4)
    for k, (w, f) in F.items():
        filled = k in nd
        ax2.plot(w, f, marker='o', ms=7, ls='none', color=C.series[1] if filled else C.muted,
                 mfc=C.series[1] if filled else 'none', mew=1.5)
        off = {'A': (0.06, 0.05), 'B': (0.06, 0.03), 'C': (-0.05, -0.25), 'D': (0.06, 0.05),
               'E': (0.0, 0.12), 'F': (0.04, 0.12), 'G': (0.07, -0.19), 'H': (0.06, 0.05)}[k]
        ax2.text(w + off[0], f + off[1], k, color=C.text, fontsize=11, weight='bold')
    # F's counterpart at l = 200, which dominates it
    fp = (pb.weight(40, 200), pb.deflection(40, 200))
    ax2.plot(*fp, marker='x', ms=8, mew=2, color=C.series[0], ls='none')
    ax2.annotate('', xy=(fp[0] + 0.04, fp[1] + 0.02), xytext=(F['F'][0] - 0.05, F['F'][1] - 0.01),
                 arrowprops=dict(arrowstyle='->', color=C.series[0], lw=1.2))
    ax2.text(fp[0], fp[1] - 0.2, "F'", color=C.series[0], fontsize=11, weight='bold',
             ha='center')
    ax2.set_xlim(0, 3.4)
    ax2.set_ylim(-0.15, 2.6)
    ax2.set_xlabel('weight $f_1$ (kg)')
    ax2.set_ylabel('deflection $f_2$ (mm)')
    ax2.set_title('Eight designs (filled: non-dominated)')
    fig.tight_layout()
    out(fig, 'nondominated-scan.svg')


# ---------------------------------------------------------------------------
def fig_weak():
    fig, ax = new(5.2, 3.8)
    # attainable set: lower-left boundary = vertical edge, convex curve, horizontal edge
    t = np.linspace(0, 1, 200)
    cx = 0.15 + 0.45 * t
    cy = 0.2 + 0.6 * (1 - t) ** 2
    bx = np.concatenate([[0.15], cx, [1.1, 1.1]])
    by = np.concatenate([[1.25], cy, [0.2, 1.25]])
    ax.fill(bx, by, color=C.series[0], alpha=0.16, lw=0)
    ax.text(0.78, 0.85, 'attainable set $Z$', color=C.text, ha='center', fontsize=11)
    ax.plot(cx, cy, color=C.series[1], lw=3)
    ax.plot([0.15, 0.15], [0.8, 1.25], color=C.series[2], lw=2.4, ls=(0, (4, 2)))
    ax.plot([0.6, 1.1], [0.2, 0.2], color=C.series[2], lw=2.4, ls=(0, (4, 2)))
    ax.text(0.40, 0.42, 'Pareto optimal', color=C.series[1], fontsize=11, ha='left')
    ax.text(0.85, 0.09, 'weakly Pareto optimal only', color=C.series[2], fontsize=10.5, ha='center')
    ax.text(0.18, 1.1, 'weakly Pareto\noptimal only', color=C.series[2], fontsize=10.5, ha='left', bbox=BOX)
    # example: a point on the flat edge and the point that dominates it
    ax.plot(0.9, 0.2, marker='s', color=C.text, ms=7)
    ax.plot(0.6, 0.2, marker='o', color=C.text, ms=7)
    ax.annotate('', xy=(0.62, 0.27), xytext=(0.88, 0.27),
                arrowprops=dict(arrowstyle='->', color=C.text, lw=1.2))
    ax.text(0.75, 0.30, 'same $f_2$, lower $f_1$', color=C.text, fontsize=10, ha='center')
    ax.set_xlim(0, 1.2)
    ax.set_ylim(0, 1.3)
    ax.set_xlabel('$f_1$')
    ax.set_ylabel('$f_2$')
    fig.tight_layout()
    out(fig, 'weak-pareto.svg')


# ---------------------------------------------------------------------------
def fig_beam_spaces():
    rng = np.random.default_rng(1)        # same draw as pareto_basics.cantilever()
    n = 10_000
    d = rng.uniform(pb.D_LO, pb.D_HI, n)
    l = rng.uniform(pb.L_LO, pb.L_HI, n)
    f1 = pb.RHO * np.pi * d ** 2 * l / 4.0
    f2 = 64.0 * pb.P * l ** 3 / (3.0 * pb.E * np.pi * d ** 4)
    sig = 32.0 * pb.P * l / (np.pi * d ** 3)
    feas = (sig <= pb.S_Y) & (f2 <= pb.DELTA_MAX)
    F = np.column_stack([f1[feas], f2[feas]])
    nd = pb.nondominated_2d(F)
    print(f'beam-spaces: {feas.sum()} feasible, {len(nd)} non-dominated (expect 4005, 39)')
    dv, lv = d[feas], l[feas]

    fig, (ax1, ax2) = new(7.2, 3.9, ncols=2)
    ax1.scatter(d[~feas], l[~feas], s=1.5, color=C.muted, alpha=0.3, lw=0, rasterized=False)
    ax1.scatter(dv, lv, s=2, color=C.series[0], alpha=0.45, lw=0)
    dd = np.linspace(10, 50, 300)
    l_stress = pb.S_Y * np.pi * dd ** 3 / (32 * pb.P)
    l_defl = (pb.DELTA_MAX * 3 * pb.E * np.pi * dd ** 4 / (64 * pb.P)) ** (1 / 3)
    ax1.plot(dd, l_stress, color=C.series[3], lw=1.6)
    ax1.plot(dd, l_defl, color=C.series[4], lw=1.6, ls='--')
    ax1.text(19.6, 900, 'stress\nlimit', color=C.series[3], fontsize=10.5, ha='left', bbox=BOX)
    ax1.text(29, 780, 'deflection\nlimit', color=C.series[4], fontsize=10.5, ha='left', bbox=BOX)
    ax1.plot([D_MIN, 50], [200, 200], color=C.series[1], lw=4, solid_capstyle='butt')
    ax1.scatter(dv[nd], lv[nd], s=16, color=C.series[1], zorder=3, lw=0)
    ax1.text(34, 260, 'Pareto-optimal set', color=C.series[1], fontsize=10.5, ha='center', bbox=BOX)
    ax1.set_xlim(10, 50)
    ax1.set_ylim(150, 1000)
    ax1.set_xlabel('diameter $d$ (mm)')
    ax1.set_ylabel('length $l$ (mm)')
    ax1.set_title('Decision space')

    ax2.scatter(F[:, 0], F[:, 1], s=2, color=C.series[0], alpha=0.45, lw=0)
    fx, fy = front_curve()
    ax2.plot(fx, fy, color=C.series[1], lw=2)
    ax2.scatter(F[nd, 0], F[nd, 1], s=16, color=C.text, zorder=3, lw=0)
    ideal = (fx.min(), fy.min())
    nadir = (fx.max(), fy.max())
    ax2.plot(*ideal, marker='*', ms=12, color=C.series[2], ls='none', zorder=4)
    ax2.plot(*nadir, marker='X', ms=9, color=C.series[3], ls='none', zorder=4)
    ax2.text(ideal[0] * 1.1, ideal[1] * 0.78, 'ideal', color=C.series[2], fontsize=10.5)
    ax2.text(nadir[0] * 1.1, nadir[1] * 1.05, 'nadir', color=C.series[3], fontsize=10.5)
    ax2.text(0.45, 0.058, 'front\n$f_2 = 0.394/f_1^2$', color=C.series[1], fontsize=10.5)
    ax2.set_xscale('log')
    ax2.set_yscale('log')
    ax2.set_xlim(0.3, 20)
    ax2.set_ylim(0.025, 6)
    ax2.set_xticks([0.5, 1, 2, 5, 10])
    ax2.set_xticklabels(['0.5', '1', '2', '5', '10'])
    ax2.set_yticks([0.05, 0.1, 0.5, 1, 5])
    ax2.set_yticklabels(['0.05', '0.1', '0.5', '1', '5'])
    ax2.minorticks_off()
    ax2.set_xlabel('weight $f_1$ (kg, log scale)')
    ax2.set_ylabel('deflection $f_2$ (mm, log scale)')
    ax2.set_title('Objective space')
    fig.tight_layout()
    out(fig, 'beam-spaces.svg')


# ---------------------------------------------------------------------------
def fig_bimodal():
    fig, (ax1, ax2) = new(7.2, 3.8, ncols=2)
    x = np.linspace(0, 1, 200_001)
    ax1.plot(x, ps.g_vec(x), color=C.series[0], lw=1.6)
    ax1.axhline(1.2, color=C.muted, lw=0.8, ls='--')
    ax1.annotate('global minimum\n$x_2$ = 0.2, $g$ = 0.7057', xy=(0.2, 0.7057), xytext=(0.3, 0.78),
                 color=C.text, fontsize=10.5, arrowprops=dict(arrowstyle='->', color=C.text, lw=1))
    ax1.annotate('local minimum\n$x_2$ = 0.6, $g$ = 1.2', xy=(0.6, 1.2), xytext=(0.55, 1.6),
                 color=C.text, fontsize=10.5, ha='center',
                 arrowprops=dict(arrowstyle='->', color=C.text, lw=1))
    ax1.set_xlim(0, 1)
    ax1.set_ylim(0.6, 2.05)
    ax1.set_xlabel('$x_2$')
    ax1.set_ylabel('$g(x_2)$')
    ax1.set_title('The function $g$')

    x1, x2, g = ps.bimodal_sample()
    valley = g < 1.2
    ax2.scatter(x1[~valley], (g / x1)[~valley], s=4, color=C.muted, alpha=0.5, lw=0)
    ax2.scatter(x1[valley], (g / x1)[valley], s=26, marker='D', color=C.series[2], lw=0, zorder=3)
    t = np.linspace(0.1, 1, 300)
    ax2.plot(t, 1.2 / t, color=C.series[1], lw=1.8, ls='--')
    ax2.plot(t, 0.7057 / t, color=C.series[2], lw=1.8)
    ax2.text(0.62, 2.6, 'local front', color=C.series[1], fontsize=10.5, bbox=BOX)
    ax2.text(0.2, 1.15, 'global front', color=C.series[2], fontsize=10.5)
    ax2.text(0.98, 9.6, '2,000 random points;\ndiamonds: $g$ < 1.2 (10)', color=C.text,
             fontsize=10, ha='right', va='top', bbox=BOX)
    ax2.set_xlim(0.08, 1.02)
    ax2.set_ylim(0, 10)
    ax2.set_xlabel('$f_1 = x_1$')
    ax2.set_ylabel('$f_2 = g(x_2)/x_1$')
    ax2.set_title('Objective space')
    fig.tight_layout()
    out(fig, 'bimodal.svg')


if __name__ == '__main__':
    fig_dominance()
    fig_scan()
    fig_weak()
    fig_beam_spaces()
    fig_bimodal()
