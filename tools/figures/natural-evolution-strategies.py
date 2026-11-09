"""Figures for /wiki/natural-evolution-strategies.

  same-step.svg      one parameter step of 0.2 in the mean, at sigma = 1 and at sigma = 0.1
  fisher-paths.svg   the (mu, sigma) half-plane: ellipses of equal KL divergence (Fisher metric)
                     and the paths of plain and natural search-gradient descent on z^2 (seed 0;
                     nes_worked.py, part B)

Run: python tools/figures/natural-evolution-strategies.py [png-dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
from nes_worked import path_1d  # noqa: E402

SLUG = 'natural-evolution-strategies'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def kl(m1, s1, m2, s2):
    return math.log(s2 / s1) + (s1 ** 2 + (m1 - m2) ** 2) / (2 * s2 ** 2) - 0.5


def same_step():
    fig, axes = new(7.0, 2.9, ncols=2)
    for ax, s, lim in zip(axes, (1.0, 0.1), ((-2.5, 4.5), (0.6, 1.6))):
        z = np.linspace(lim[0], lim[1], 400)
        for m, col, ls in ((1.0, C.series[0], '-'), (1.2, C.series[1], '--')):
            ax.plot(z, np.exp(-(z - m) ** 2 / (2 * s * s)) / (s * math.sqrt(2 * math.pi)), color=col, ls=ls)
        ax.set_title(f'σ = {s}: μ from 1.0 to 1.2\nKL divergence {kl(1.0, s, 1.2, s):.2f}', fontsize=11)
        ax.set_yticks([])
        ax.set_xlabel('z')
    axes[0].text(-2.3, 0.33, 'μ = 1.0', color=C.series[0], fontsize=10)
    axes[0].text(2.6, 0.33, 'μ = 1.2', color=C.series[1], fontsize=10)
    fig.tight_layout()
    out(fig, 'same-step.svg')


def fisher_paths():
    fig, ax = new(7.0, 4.6)
    t = np.linspace(0, 2 * np.pi, 100)
    r = 0.01   # KL radius
    for s in (0.1, 0.25, 0.5, 1.0, 1.4):
        for m in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
            # 0.5 d^T F d = r with F = diag(1/s^2, 2/s^2)
            dm = math.sqrt(2 * r) * s * np.cos(t)
            ds = math.sqrt(r) * s * np.sin(t)
            ax.fill(m + dm, s + ds, color=C.surface2, ec=C.muted, lw=0.7)
    p = path_1d(False)
    q = path_1d(True)
    ax.plot(q[:, 0], q[:, 1], color=C.series[2], lw=1.6, marker='o', ms=2.5)
    ax.plot(p[:, 0], p[:, 1], color=C.series[1], lw=1.6, ls='--', marker='s', ms=3)
    k = len(p) - 1
    ax.annotate(f'plain gradient: σ < 0\nafter {k} iterations', (p[-1, 0], p[-1, 1]), xytext=(-1.75, 0.62),
                color=C.series[1], fontsize=10, arrowprops=dict(arrowstyle='->', color=C.series[1], lw=0.8))
    ax.annotate('natural gradient:\nheads for (0, 0)', (q[25, 0], q[25, 1]), xytext=(0.7, 0.62),
                color=C.series[2], fontsize=10, arrowprops=dict(arrowstyle='->', color=C.series[2], lw=0.8))
    ax.plot([1], [1], 'o', color=C.text, ms=6)
    ax.text(1.05, 1.05, 'start', color=C.text, fontsize=10)
    ax.axhline(0, color=C.muted, lw=1)
    ax.set_xlim(-1.9, 1.9)
    ax.set_ylim(-0.4, 1.6)
    ax.set_aspect('equal')
    ax.set_xlabel('mean μ')
    ax.set_ylabel('standard deviation σ')
    ax.set_title('Search distributions N(μ, σ²): ellipses of equal KL divergence', fontsize=11)
    out(fig, 'fisher-paths.svg')


if __name__ == '__main__':
    same_step()
    fisher_paths()
