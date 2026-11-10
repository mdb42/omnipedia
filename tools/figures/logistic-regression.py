"""Figures for /library/logistic-regression.

Reads tools/experiments/data-science/data/logistic-regression.json
(run tools/experiments/data-science/logistic-regression.py first).
Run:  python tools/figures/logistic-regression.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'logistic-regression'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
T, Y = np.array(D['temp']), np.array(D['y'])
B = np.array(D['b'])


def sig(z):
    return 1 / (1 + np.exp(-z))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def stacked_points(ax, color):
    """Draw the flights at y = 0 or 1, stacking ties upward or downward so each is visible."""
    seen = {}
    for t, y in sorted(zip(T, Y)):
        k = seen.get((t, y), 0)
        seen[(t, y)] = k + 1
        off = 0.035 * k * (1 if y == 0 else -1)
        ax.scatter([t], [y + off], s=34, color=color, zorder=4, edgecolors=C.bg, linewidths=1)


def fit_plot():
    g = np.linspace(25, 85, 241)
    cov = np.array(D['cov'])
    A = np.column_stack([np.ones_like(g), g])
    z = A @ B
    se = np.sqrt(np.einsum('ij,jk,ik->i', A, cov, A))
    fig, ax = new(7, 3.9)
    ax.axvspan(25, T.min(), color=C.surface2, zorder=0)
    ax.fill_between(g, sig(z - 1.96 * se), sig(z + 1.96 * se), color=C.series[1], alpha=0.18, linewidth=0)
    ax.plot(g, sig(z), color=C.series[1])
    lp = np.array(D['lpm'])
    ax.plot(g, lp[0] + lp[1] * g, color=C.muted, linestyle='--', linewidth=1.4)
    stacked_points(ax, C.series[0])
    ax.axvline(31, color=C.series[3], linestyle=':', linewidth=1.5)
    ax.text(31.6, 0.42, 'forecast\n31 F', color=C.series[3], fontsize=11)
    ax.text(38.5, 0.08, 'no flights\nthis cold', color=C.muted, fontsize=11)
    ax.text(75, 0.30, 'logistic fit\n(band: 95%)', color=C.series[1], fontsize=11)
    ax.text(57.5, 1.2, 'straight line fitted to 0/1', color=C.muted, fontsize=11)
    ax.set_ylim(-0.25, 1.35)
    ax.set_xlim(25, 85)
    ax.set_xlabel('launch temperature (F)')
    ax.set_ylabel('P(O-ring distress)')
    out(fig, 'challenger-fit.svg')


def three_scales():
    g = np.linspace(45, 85, 161)
    z = B[0] + B[1] * g
    p = sig(z)
    fig, axes = new(9, 3.0, ncols=3)
    for ax, v, lab in ((axes[0], p, 'probability'), (axes[1], p / (1 - p), 'odds'), (axes[2], z, 'log-odds')):
        ax.plot(g, v, color=C.series[0])
        ax.set_title(lab, fontsize=11)
        ax.set_xlabel('temperature (F)')
    axes[1].set_yscale('log')
    axes[1].axhline(1, color=C.muted, linewidth=1, linestyle='--')
    axes[2].axhline(0, color=C.muted, linewidth=1, linestyle='--')
    axes[0].axhline(0.5, color=C.muted, linewidth=1, linestyle='--')
    for ax in axes:
        ax.axvline(-B[0] / B[1], color=C.series[3], linewidth=1, linestyle=':')
    axes[2].text(66, 2.0, f'slope {B[1]:.3f}\nper degree', color=C.text, fontsize=11)
    axes[1].text(66, 3, 'x 0.793\nper degree', color=C.text, fontsize=11)
    fig.tight_layout()
    out(fig, 'probability-odds-logit.svg')


fit_plot()
three_scales()
