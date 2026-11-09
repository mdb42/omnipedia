"""Figures for /wiki/hypervolume-and-generational-distance.

Fronts and indicator values come from tools/experiments/evolution/indicators.py and
indicators_worked.py.

    python tools/figures/hypervolume-and-generational-distance.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import indicators as ind  # noqa: E402
import indicators_worked as iw  # noqa: E402

SLUG = 'hypervolume-and-generational-distance'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
BOX = dict(boxstyle='round,pad=0.2', fc=C.bg, ec='none', alpha=0.85)


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


def staircase(ax, pts, ref, color, alpha=0.3, edge=True):
    """Shade the region dominated by pts and bounded by ref; return its area."""
    pts = sorted(map(tuple, np.asarray(pts, dtype=float)))
    xs, ys = [], []
    prev = ref[1]
    for f1, f2 in pts:
        if f1 < ref[0] and f2 < prev:
            xs += [f1, f1]
            ys += [prev, f2]
            prev = f2
    xs += [ref[0], ref[0]]
    ys += [prev, ref[1]]
    ax.fill(xs, ys, color=color, alpha=alpha, lw=0)
    if edge:
        ax.plot(xs + [xs[0]], ys + [ys[0]], color=color, lw=1.2)
    return ind.hypervolume_2d(pts, ref)


def true_front(ax, **kw):
    kw.setdefault('color', C.muted)
    kw.setdefault('lw', 1.0)
    kw.setdefault('ls', '--')
    ax.plot([0, 1], [1, 0], **kw)


def unit_axes(ax, lim=(-0.05, 1.18)):
    ax.set_xlim(*lim)
    ax.set_ylim(*lim)
    ax.set_aspect('equal')


# ---------------------------------------------------------------------------
def fig_strips():
    A = ind.FRONTS['A even']
    r = ind.HV_REF
    fig, ax = new(6.6, 4.9)
    rows = iw.strips(A, r)
    shades = [C.series[0], C.series[2]]
    for k, (f1, f2, w, h, a) in enumerate(rows):
        ax.add_patch(Rectangle((f1, f2), w, h, facecolor=shades[k % 2], alpha=0.35, lw=0))
        ax.text(1.14, f2 + h / 2, f'{w:.1f} × {h:.1f} = {a:.2f}', ha='left', va='center',
                color=C.text, fontsize=10.5)
    # one point's own box, outlined, to show that the union is of boxes reaching to r
    ax.add_patch(Rectangle((0.4, 0.6), 0.7, 0.5, fill=False, ec=C.series[3], lw=1.6, ls='--'))
    ax.text(0.42, 0.63, 'box of (0.4, 0.6)', color=C.series[3], fontsize=10.5, va='bottom',
            bbox=BOX)
    true_front(ax)
    ax.plot(A[:, 0], A[:, 1], 'o', color=C.series[1], ms=8, zorder=4)
    ax.plot(*r, marker='X', color=C.text, ms=10, zorder=4)
    ax.text(r[0] - 0.02, r[1] + 0.035, 'r = (1.1, 1.1)', color=C.text, ha='right', fontsize=10.5)
    ax.set_xlim(-0.05, 1.62)
    ax.set_ylim(-0.05, 1.2)
    ax.set_aspect('equal')
    ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.set_xlabel('$f_1$')
    ax.set_ylabel('$f_2$')
    ax.set_title('HV(A) = 0.11 + 0.18 + 0.14 + 0.10 + 0.06 + 0.02 = 0.61', fontsize=11)
    fig.tight_layout()
    out(fig, 'hypervolume-strips.svg')


# ---------------------------------------------------------------------------
def fig_four():
    fig, axes = new(7.0, 7.0, nrows=2, ncols=2)
    names = [('A even', 'A, even'), ('B clustered', 'B, clustered'),
             ('C shifted', 'C, shifted'), ('D uneven', 'D, uneven')]
    for ax, (key, label), col in zip(axes.flat, names, C.series[:4]):
        pts = ind.FRONTS[key]
        hv = staircase(ax, pts, ind.HV_REF, col)
        true_front(ax)
        ax.plot(pts[:, 0], pts[:, 1], 'o', color=col, ms=7, mec=C.bg, mew=0.6, zorder=4)
        ax.plot(*ind.HV_REF, marker='X', color=C.text, ms=8)
        unit_axes(ax, (-0.05, 1.2))
        ax.set_title(f'{label}: HV = {hv:.3f}', fontsize=11.5)
        ax.set_xticks([0, 0.5, 1])
        ax.set_yticks([0, 0.5, 1])
    for ax in axes[1]:
        ax.set_xlabel('$f_1$')
    for ax in axes[:, 0]:
        ax.set_ylabel('$f_2$')
    fig.tight_layout()
    out(fig, 'four-fronts.svg')


# ---------------------------------------------------------------------------
def fig_reference():
    P = ind.on_front([0, 1 / 3, 2 / 3, 1])
    Q = ind.on_front([0.125, 0.375, 0.625, 0.875])
    fig = plt.figure(figsize=(7.0, 6.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.1, 0.9])
    for k, (S, name, col) in enumerate([(P, 'P', C.series[0]), (Q, 'Q', C.series[1])]):
        ax = fig.add_subplot(gs[0, k])
        hv13 = staircase(ax, S, (1.3, 1.3), col, alpha=0.18, edge=False)
        hv10 = staircase(ax, S, (1.0, 1.0), col, alpha=0.45, edge=False)
        ax.plot([0, 1.3, 1.3], [1.3, 1.3, 0], color=C.text, lw=0.9, ls=':')
        ax.plot([0, 1.0, 1.0], [1.0, 1.0, 0], color=C.text, lw=0.9, ls=':')
        ax.plot(S[:, 0], S[:, 1], 'o', color=col, ms=7, mec=C.bg, mew=0.6, zorder=4)
        ax.text(1.0, 1.02, 'r = 1.0', color=C.text, fontsize=10, ha='right', va='bottom')
        ax.text(1.3, 1.32, 'r = 1.3', color=C.text, fontsize=10, ha='right', va='bottom')
        if name == 'P':
            ax.annotate('end-point boxes:\nempty at r = 1.0', xy=(0.15, 1.15), xytext=(-0.02, 0.02),
                        color=C.text, fontsize=10, ha='left',
                        arrowprops=dict(arrowstyle='->', color=C.text, lw=1))
        ax.set_xlim(-0.05, 1.45)
        ax.set_ylim(-0.05, 1.45)
        ax.set_aspect('equal')
        ax.set_xticks([0, 0.5, 1])
        ax.set_yticks([0, 0.5, 1])
        ax.set_xlabel('$f_1$')
        if k == 0:
            ax.set_ylabel('$f_2$')
        ax.set_title(f'{name}: {hv10:.4f} at r = 1.0, {hv13:.4f} at r = 1.3', fontsize=10.5)
    ax = fig.add_subplot(gs[1, :])
    r = np.linspace(1.0, 2.0, 201)
    diff = r / 4 - 59 / 192
    ax.plot(r, diff, color=C.series[2], lw=2)
    ax.axhline(0, color=C.muted, lw=0.9)
    ax.plot(59 / 48, 0, 'o', color=C.text, ms=7)
    ax.text(59 / 48 + 0.02, -0.03, 'r = 59/48 ≈ 1.229', color=C.text, fontsize=10.5, va='top')
    ax.text(1.02, 0.03, 'Q larger', color=C.series[1], fontsize=10.5, va='bottom')
    ax.text(1.98, 0.17, 'P larger', color=C.series[0], fontsize=10.5, ha='right', va='top')
    ax.set_xlim(1.0, 2.0)
    ax.set_xlabel('reference point (r, r)')
    ax.set_ylabel('HV(P) − HV(Q)')
    fig.tight_layout()
    out(fig, 'reference-point.svg')


# ---------------------------------------------------------------------------
def fig_gd_igd():
    Z = ind.REF_SET
    fig, (a1, a2) = new(7.4, 3.9, ncols=2, gridspec_kw=dict(width_ratios=[1, 1.15]))
    Cs = ind.FRONTS['C shifted']
    true_front(a1, color=C.series[0], ls='-', lw=1.6)
    for p in Cs:
        j = np.linalg.norm(Z - p, axis=1).argmin()
        a1.plot([p[0], Z[j, 0]], [p[1], Z[j, 1]], color=C.text, lw=1.3)
    a1.plot(Cs[:, 0], Cs[:, 1], 'o', color=C.series[2], ms=7, zorder=4)
    a1.text(0.55, 0.85, 'six segments,\neach 0.141', color=C.text, fontsize=10.5, bbox=BOX)
    unit_axes(a1)
    a1.set_xlabel('$f_1$')
    a1.set_ylabel('$f_2$')
    a1.set_title('GD(C): from each point to Z', fontsize=11)

    for key, label, col, mk in [('A even', 'A', C.series[0], '-'),
                                ('B clustered', 'B', C.series[1], '-'),
                                ('C shifted', 'C', C.series[2], '--')]:
        S = ind.FRONTS[key]
        dz = np.linalg.norm(Z[:, None, :] - S[None, :, :], axis=2).min(axis=1)
        a2.plot(Z[:, 0], dz, color=col, lw=1.8, ls=mk)
        a2.axhline(dz.mean(), color=col, lw=0.9, ls=':')
        a2.text(1.02, dz.mean(), f'{label}: {dz.mean():.3f}', color=col, fontsize=10.5,
                va='center', ha='left')
    a2.set_xlim(0, 1)
    a2.set_ylim(0, 0.6)
    a2.set_xlabel('$f_1$ of the reference point')
    a2.set_ylabel('distance to the nearest point')
    a2.set_title('IGD: distance from each reference point', fontsize=11)
    fig.tight_layout()
    out(fig, 'gd-and-igd.svg')


# ---------------------------------------------------------------------------
def fig_noncompliance():
    Z = np.array([[1.0, 0.0], [0.0, 10.0]])
    a, b, d = np.array([2.0, 5.0]), np.array([3.0, 9.0]), np.array([2.0, 1.0])
    fig, (a1, a2) = new(7.2, 4.2, ncols=2)
    for ax in (a1, a2):
        ax.plot(Z[:, 0], Z[:, 1], 's', color=C.series[0], ms=8, zorder=4)
        ax.text(0.85, 0.35, '(1, 0)', color=C.series[0], fontsize=10.5, ha='right')
        ax.text(0.15, 10.15, '(0, 10)', color=C.series[0], fontsize=10.5)
        ax.set_xlim(-0.3, 4)
        ax.set_ylim(-0.5, 11.6)
        ax.set_xlabel('$f_1$')
    # GD: A' = (2, 5) dominates B' = (3, 9) yet is farther from Z
    a1.fill_between([a[0], 4], a[1], 11, color=C.series[1], alpha=0.15, lw=0)
    a1.text(3.9, 5.3, "dominated\nby A'", color=C.series[1], fontsize=10, ha='right', va='bottom')
    for p, z, col, name, lab in [(a, Z[0], C.series[1], "A'", '5.099'),
                                 (b, Z[1], C.series[3], "B'", '3.162')]:
        a1.plot([p[0], z[0]], [p[1], z[1]], color=col, lw=1.4)
        a1.plot(*p, 'o', color=col, ms=8, zorder=4)
        a1.text(p[0] + 0.12, p[1] - 0.1, name, color=col, fontsize=11, weight='bold', va='top')
        mid = (p + z) / 2
        a1.text(mid[0] + 0.1, mid[1], lab, color=col, fontsize=10.5, bbox=BOX)
    a1.set_ylabel('$f_2$')
    a1.set_title("GD prefers the dominated B'", fontsize=11)

    # IGD vs IGD+ for D' = (2, 1), measured from z = (0, 10)
    z = Z[1]
    a2.plot([z[0], d[0]], [z[1], d[1]], color=C.series[4], lw=1.4)
    a2.text(0.35, 5.5, 'Euclidean\n9.220', color=C.series[4], fontsize=10.5, bbox=BOX)
    a2.plot([z[0], d[0]], [z[1] + 0.7, z[1] + 0.7], color=C.series[2], lw=2.4)
    a2.text(2.1, 10.7, '$d^+$ = 2', color=C.series[2], fontsize=10.5, ha='left', va='center')
    a2.plot([Z[0, 0], d[0]], [Z[0, 1], d[1]], color=C.series[2], lw=2.0, ls='--')
    a2.text(2.2, 0.3, '$d^+$ = $\\sqrt{2}$', color=C.series[2], fontsize=10.5)
    a2.plot(*d, 'o', color=C.series[4], ms=8, zorder=4)
    a2.text(d[0] + 0.12, d[1] + 0.2, "D' = (2, 1)", color=C.series[4], fontsize=11, weight='bold')
    a2.plot(*a, 'o', color=C.series[1], ms=7, mfc='none', mew=1.5)
    a2.text(a[0] + 0.12, a[1], "A'", color=C.series[1], fontsize=11, weight='bold')
    a2.set_title("IGD+ counts only the excess", fontsize=11)
    fig.tight_layout()
    out(fig, 'gd-igd-noncompliance.svg')


if __name__ == '__main__':
    fig_strips()
    fig_four()
    fig_reference()
    fig_gd_igd()
    fig_noncompliance()
