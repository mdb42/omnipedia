"""Figures for /wiki/weighted-sum-and-epsilon-constraint.

The sweep figure re-solves the scalarized problems with solve() from
tools/experiments/evolution/scalarization.py; worked values come from scalarization_beam.py.

    python tools/figures/weighted-sum-and-epsilon-constraint.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import scalarization as sc  # noqa: E402
import scalarization_beam as sb  # noqa: E402

SLUG = 'weighted-sum-and-epsilon-constraint'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
BOX = dict(boxstyle='round,pad=0.2', fc=C.bg, ec='none', alpha=0.85)
T = np.linspace(0, 1, 801)
ZDT1 = 1 - np.sqrt(T)
ZDT2 = 1 - T ** 2


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


def attainable(ax, f2):
    """Shade the attainable region above a front (g >= 1 lifts every point above it)."""
    ax.fill_between(T, f2, 1.25, color=C.series[0], alpha=0.12, lw=0)


def square(ax, lim=1.2):
    ax.set_xlim(0, lim)
    ax.set_ylim(0, lim)
    ax.set_aspect('equal')
    ax.set_xlabel('$f_1$')
    ax.set_ylabel('$f_2$')


def level_line(ax, w, c, **kw):
    x = np.linspace(-0.2, 1.4, 2)
    ax.plot(x, (c - w * x) / (1 - w), **kw)


# ---------------------------------------------------------------------------
def fig_geometry():
    fig, (a1, a2) = new(7.2, 3.9, ncols=2)
    # convex: ZDT1, w = 0.5, lines slide toward the origin until they touch at (0.25, 0.5)
    attainable(a1, ZDT1)
    a1.plot(T, ZDT1, color=C.series[0], lw=2.2)
    for c, a in [(0.75, 0.45), (0.55, 0.65)]:
        level_line(a1, 0.5, c, color=C.muted, lw=1.1, ls='--', alpha=a)
    level_line(a1, 0.5, 0.375, color=C.series[1], lw=1.8)
    a1.plot(0.25, 0.5, 'o', color=C.series[1], ms=8, zorder=4)
    a1.annotate('', xy=(0.47, 0.47), xytext=(0.72, 0.72),
                arrowprops=dict(arrowstyle='->', color=C.text, lw=1.3))
    a1.text(0.74, 0.76, 'slide toward\nthe origin', color=C.text, fontsize=10.5, bbox=BOX)
    a1.text(0.03, 0.2, 'touches at\n(0.25, 0.5)', color=C.series[1], fontsize=10.5, bbox=BOX)
    a1.text(0.55, 0.42, 'ZDT1 front', color=C.series[0], fontsize=10.5, bbox=BOX)
    square(a1)
    a1.set_title('Convex front, $w$ = 0.5')

    # nonconvex: ZDT2, the chord at w = 0.5 touches both ends; w = 0.3 touches only (1, 0)
    attainable(a2, ZDT2)
    a2.fill_between(T, 1 - T, ZDT2, color=C.series[3], alpha=0.22, lw=0)
    a2.plot(T, ZDT2, color=C.series[0], lw=2.2)
    a2.plot(T[1:-1], ZDT2[1:-1], color=C.series[3], lw=2.2, ls=(0, (3, 2)))
    level_line(a2, 0.5, 0.5, color=C.series[1], lw=1.8)
    level_line(a2, 0.3, 0.3, color=C.series[2], lw=1.6, ls='-.')
    a2.plot([0, 1], [1, 0], 'o', color=C.series[1], ms=8, zorder=4)
    a2.text(0.06, 0.56, '$w$ = 0.5', color=C.series[1], fontsize=10.5,
            bbox=BOX)
    a2.text(0.3, 0.34, '$w$ = 0.3', color=C.series[2], fontsize=10.5, bbox=BOX)
    a2.text(0.62, 0.98, 'interior of the\nfront: never reached', color=C.series[3],
            fontsize=10.5, bbox=BOX)
    square(a2)
    a2.set_title('Nonconvex front')
    fig.tight_layout()
    out(fig, 'weighted-sum-geometry.svg')


# ---------------------------------------------------------------------------
def fig_eps_tcheb():
    fig, a1 = new(4.2, 3.9)
    # epsilon-constraint on ZDT2, eps = 0.5
    attainable(a1, ZDT2)
    a1.plot(T, ZDT2, color=C.series[0], lw=2.2)
    a1.axvspan(0.5, 1.2, color=C.muted, alpha=0.18, lw=0)
    a1.axvline(0.5, color=C.series[3], lw=1.6)
    a1.annotate('', xy=(0.5, 0.78), xytext=(0.5, 1.12),
                arrowprops=dict(arrowstyle='->', color=C.text, lw=1.3))
    a1.plot(0.5, 0.75, 'o', color=C.series[1], ms=8, zorder=4)
    a1.text(0.53, 0.62, '(0.5, 0.75)', color=C.series[1], fontsize=10.5, bbox=BOX)
    a1.text(0.85, 0.25, 'cut off:\n$f_1 > \\varepsilon$', color=C.text, fontsize=10.5, ha='center',
            bbox=BOX)
    a1.text(0.06, 0.3, 'minimize $f_2$\nwith $f_1 \\leq$ 0.5', color=C.text, fontsize=10.5, bbox=BOX)
    square(a1)
    a1.set_title('ε-constraint, ε = 0.5')
    fig.tight_layout()
    out(fig, 'epsilon-constraint.svg')

    fig, a2 = new(4.2, 3.9)

    # Tchebycheff on ZDT2, equal weights, reference point (0, 0)
    attainable(a2, ZDT2)
    a2.plot(T, ZDT2, color=C.series[0], lw=2.2)
    t = (np.sqrt(5) - 1) / 2
    for s, al in [(0.95, 0.45), (0.8, 0.65)]:
        a2.plot([0, s, s], [s, s, 0], color=C.muted, lw=1.1, ls='--', alpha=al)
    a2.plot([0, t, t], [t, t, 0], color=C.series[1], lw=1.8)
    a2.plot([0, 1.2], [0, 1.2], color=C.muted, lw=0.8, ls=':')
    a2.plot(t, t, 'o', color=C.series[1], ms=8, zorder=4)
    a2.plot(0, 0, marker='*', color=C.series[2], ms=12, clip_on=False, zorder=5)
    a2.text(0.04, 0.05, 'reference\npoint (0, 0)', color=C.series[2], fontsize=10.5, bbox=BOX)
    a2.text(0.66, 0.44, '(0.618, 0.618)', color=C.series[1], fontsize=10.5, bbox=BOX)
    square(a2)
    a2.set_title('Tchebycheff, $w$ = 0.5')
    fig.tight_layout()
    out(fig, 'tchebycheff.svg')


# ---------------------------------------------------------------------------
def fig_sweep():
    methods = [('weighted sum', 'Weighted sum', 'o'), ('eps-constraint', 'ε-constraint', 's'),
               ('Tchebycheff', 'Augmented Tchebycheff', 'D')]
    fig, axes = new(7.0, 7.4, nrows=3, ncols=2)
    for j, (name, curve) in enumerate([('ZDT1', ZDT1), ('ZDT2', ZDT2)]):
        for i, (m, label, mk) in enumerate(methods):
            ax = axes[i, j]
            ax.plot(T, curve, color=C.muted, lw=1.2)
            pts = np.array([sc.solve(name, m, k / 10)[:2] for k in range(11)])
            uniq = np.unique(np.round(pts, 6), axis=0)
            ax.plot(uniq[:, 0], uniq[:, 1], mk, color=C.series[i], ms=7, ls='none',
                    mfc=C.series[i], mec=C.bg, mew=0.6)
            ax.text(0.97, 0.93, f'{len(uniq)} distinct', ha='right', va='top', color=C.text,
                    fontsize=10.5, transform=ax.transAxes)
            ax.set_xlim(-0.05, 1.05)
            ax.set_ylim(-0.05, 1.05)
            ax.set_aspect('equal')
            ax.set_xticks([0, 0.5, 1])
            ax.set_yticks([0, 0.5, 1])
            if i == 0:
                ax.set_title(f'{name}', fontsize=12)
            if j == 0:
                ax.set_ylabel(f'{label}\n$f_2$', fontsize=10.5)
            if i == 2:
                ax.set_xlabel('$f_1$')
    fig.tight_layout()
    out(fig, 'scalarization-sweep.svg')


# ---------------------------------------------------------------------------
def fig_beam():
    fig, ax = new(6.4, 3.8)
    f1 = np.linspace(sb.F1_MIN, sb.F1_MAX, 400)
    ax.plot(f1, sb.K / f1 ** 2, color=C.series[0], lw=2.2)
    ws = [0.1, 0.3, 0.5, 0.7, 0.9]
    raw = np.array([sb.ws_closed(w, 1.0) for w in ws])
    nrm = np.array([sb.ws_closed(w, sb.R1 / sb.R2) for w in ws])
    ax.plot(raw, sb.K / raw ** 2, 'o', color=C.series[1], ms=8, ls='none',
            label='weighted sum, kg and mm')
    ax.plot(nrm, sb.K / nrm ** 2, 's', color=C.series[2], ms=7, ls='none', mfc='none', mew=1.8,
            label='weighted sum, normalized')
    ax.plot(sb.F1_MIN, sb.K / sb.F1_MIN ** 2, '^', color=C.series[3], ms=10, ls='none',
            label='weighted sum, g and mm (all five $w$)')
    for w, x in zip(ws, raw):
        ax.text(x + 0.06 + (0.06 if w == 0.9 else 0), sb.K / x ** 2 + 0.06, f'{w}', color=C.series[1], fontsize=10)
    ax.set_xlim(0.3, 3.2)
    ax.set_ylim(0, 2.2)
    ax.set_xlabel('weight $f_1$ (kg)')
    ax.set_ylabel('deflection $f_2$ (mm)')
    ax.legend(loc='upper right', fontsize=10)
    fig.tight_layout()
    out(fig, 'beam-units.svg')


if __name__ == '__main__':
    fig_geometry()
    fig_eps_tcheb()
    fig_sweep()
    fig_beam()
