"""Figures for the article constraint-handling-in-evolutionary-algorithms.

  penalty-1d.svg     minimize (x - 2)^2 subject to x <= 1: the quadratic and linear penalty
                     functions for several weights, with their minimizers
                     (tools/experiments/evolution/constraint_examples.py, part 1)
  g06-region.svg     problem g06: the feasible crescent, objective contours, the optimum, the
                     unconstrained corner; and, zoomed, the minimizers of the quadratic penalty
                     for R = 10^2 .. 10^12 (constraint_examples.py, part 2)

Run: python tools/figures/constraint-handling-in-evolutionary-algorithms.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import constraints as cons  # noqa: E402
import constraint_examples as ex  # noqa: E402

SLUG = 'constraint-handling-in-evolutionary-algorithms'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
sys.stdout.reconfigure(encoding='utf-8')


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def penalty_1d():
    x = np.linspace(0, 2.6, 1001)
    f = (x - 2) ** 2
    g = np.maximum(0, x - 1)
    fig, (a1, a2) = new(7, 3.6, ncols=2, sharey=True)
    styles = ['-', '--', ':']
    for ax, power, Rs, title in ((a1, 2, (1, 4, 10), 'quadratic: f + R·max(0, x − 1)²'),
                                 (a2, 1, (1, 2, 4), 'linear: f + R·max(0, x − 1)')):
        ax.axvspan(0, 1, color=C.surface2)
        ax.text(0.05, 2.75, 'feasible\nx ≤ 1', color=C.muted, fontsize=11, va='top')
        ax.plot(x, f, color=C.muted, lw=1.2)
        ax.text(2.55, 0.42, 'f', color=C.muted, fontsize=11, ha='right')
        for k, R in enumerate(Rs):
            F = f + R * g ** power
            col = C.series[k]
            ax.plot(x, F, color=col, ls=styles[k], lw=2)
            xm = (2 + R) / (1 + R) if power == 2 else max(1.0, 2 - R / 2)
            Fm = (xm - 2) ** 2 + R * max(0, xm - 1) ** power
            ax.plot([xm], [Fm], marker='os^'[k], color=col, ms=8, ls='none')
        ax.set_title(title, loc='left', fontsize=11)
        ax.set_xlim(0, 2.6)
        ax.set_ylim(0, 3)
        ax.set_xlabel('x')
    a1.set_ylabel('penalized objective F(x)')
    # direct labels
    a1.text(1.62, 0.55, 'R = 1', color=C.series[0], fontsize=11)
    a1.text(1.62, 1.35, 'R = 4', color=C.series[1], fontsize=11)
    a1.text(1.05, 2.2, 'R = 10', color=C.series[2], fontsize=11)
    a2.text(1.75, 0.3, 'R = 1', color=C.series[0], fontsize=11)
    a2.text(1.75, 1.5, 'R = 2', color=C.series[1], fontsize=11)
    a2.text(1.3, 2.3, 'R = 4', color=C.series[2], fontsize=11)
    fig.tight_layout()
    out(fig, 'penalty-1d.svg')


def circles(ax, lw=1.2):
    t = np.linspace(0, 2 * np.pi, 2000)
    ax.plot(5 + 10 * np.cos(t), 5 + 10 * np.sin(t), color=C.series[0], lw=lw, ls='--')
    ax.plot(6 + 9.1 * np.cos(t), 5 + 9.1 * np.sin(t), color=C.series[1], lw=lw, ls='-.')


def g06_region():
    xs, fs = cons.optimum()
    quad, _ = ex.g06_paths()
    fig, (a1, a2) = new(7, 4.2, ncols=2, gridspec_kw=dict(width_ratios=[0.8, 1.2]))
    # left: overview
    X1, X2 = np.meshgrid(np.linspace(12.5, 16, 500), np.linspace(-0.5, 10, 500))
    P = np.stack([X1, X2], -1)
    feas = (cons.violations(P).sum(-1) == 0) & (X1 >= 13)
    a1.contour(X1, X2, cons.objective(P), levels=[-7500, -6500, -5500, -4500, -3500],
               colors=C.muted, linewidths=0.7)
    a1.contourf(X1, X2, feas.astype(float), levels=[0.5, 1.5], colors=[C.series[2]])
    circles(a1)
    a1.axvline(13, color=C.muted, lw=1)
    a1.plot([xs[0]], [xs[1]], marker='*', color=C.text, ms=13, ls='none')
    a1.plot([13], [0], marker='X', color=C.series[7], ms=10, ls='none', clip_on=False)
    a1.text(14.35, 0.6, 'optimum', color=C.text, fontsize=11)
    a1.text(13.15, -0.4, '(13, 0)', color=C.series[7], fontsize=11)
    a1.text(15.2, 5.0, 'feasible', color=C.series[2], fontsize=11, va='center')
    a1.set_xlim(12.5, 16)
    a1.set_ylim(-0.5, 10)
    a1.set_xlabel('x₁')
    a1.set_ylabel('x₂')
    a1.set_title('g06 and its feasible crescent', loc='left', fontsize=11)
    # right: quadratic-penalty minimizers
    Z1, Z2 = np.meshgrid(np.linspace(13, 14.6, 500), np.linspace(-0.05, 1.6, 500))
    Q = np.stack([Z1, Z2], -1)
    fz = (cons.violations(Q).sum(-1) == 0)
    a2.contourf(Z1, Z2, fz.astype(float), levels=[0.5, 1.5], colors=[C.series[2]])
    circles(a2)
    qx = np.array([q[1] for q in quad])
    a2.plot(qx[:, 0], qx[:, 1], color=C.text, lw=1, ls=':', marker='o', ms=4.5)
    offsets = {2: (2, 8), 4: (-20, 10), 8: (-62, 2), 10: (-66, 14)}
    for e, x, *_ in quad:
        if e in offsets:
            a2.annotate(f'$R = 10^{{{e}}}$', xy=(x[0], x[1]), xytext=offsets[e], textcoords='offset points',
                        color=C.text, fontsize=10)
    a2.plot([xs[0]], [xs[1]], marker='*', color=C.text, ms=13, ls='none')
    a2.text(13.05, 1.45, 'inside circle 1\n(violates g₁)', color=C.series[0], fontsize=10.5, va='top')
    a2.text(14.2, 0.2, 'outside circle 2\n(violates g₂)', color=C.series[1], fontsize=10.5)
    a2.set_xlim(13, 14.6)
    a2.set_ylim(-0.05, 1.6)
    a2.set_xlabel('x₁')
    a2.set_title('minimizer of the quadratic penalty', loc='left', fontsize=11)
    fig.tight_layout()
    out(fig, 'g06-region.svg')


if __name__ == '__main__':
    penalty_1d()
    g06_region()
