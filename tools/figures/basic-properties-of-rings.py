"""Figures for /wiki/basic-properties-of-rings.

gaussian-units.svg: the Gaussian integers a + bi with |a|, |b| <= 3, the four units on the
circle of norm 1, and the product (2 + i)(1 - i) = 3 - i with norms 5, 2 and 10, as printed
by tools/experiments/abstract-algebra/basic-properties-of-rings.py.

function-zero-divisors.svg: f(x) = max(sin x, 0) and g(x) = max(-sin x, 0), two nonzero
continuous functions whose pointwise product is the zero function.

    python tools/figures/basic-properties-of-rings.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from wikifig import C, new, save  # noqa: E402

SLUG = 'basic-properties-of-rings'
png = Path(sys.argv[1]) if len(sys.argv) > 1 else None
MINUS = '−'

# Gaussian integers
fig, ax = new(5.6, 5.2)
ax.set_aspect('equal')
R = 3
units = {(1, 0), (-1, 0), (0, 1), (0, -1)}
marked = {(2, 1), (1, -1), (3, -1)}
pts = [(a, b) for a in range(-R, R + 1) for b in range(-R, R + 1) if (a, b) not in units | marked]
ax.scatter([p[0] for p in pts], [p[1] for p in pts], s=18, color=C.muted, zorder=3)
ax.scatter([p[0] for p in units], [p[1] for p in units], s=70, color=C.series[0], zorder=4)
t = np.linspace(0, 2 * np.pi, 400)
for r, col, ls in ((1, C.series[0], '-'), (5 ** 0.5, C.series[2], '--'), (2 ** 0.5, C.series[3], '--'),
                   (10 ** 0.5, C.series[1], '--')):
    ax.plot(r * np.cos(t), r * np.sin(t), color=col, lw=1.2, ls=ls)
for (a, b), lab, col, dx, dy in (((2, 1), '2 + i  (norm 5)', C.series[2], 0.12, 0.2),
                                 ((1, -1), f'1 {MINUS} i  (norm 2)', C.series[3], 0.14, -0.42),
                                 ((3, -1), f'3 {MINUS} i = (2 + i)(1 {MINUS} i)\n(norm 10)', C.series[1], -1.1, -1.25)):
    ax.scatter([a], [b], s=70, color=col, zorder=5)
    ax.text(a + dx, b + dy, lab, fontsize=9.5, color=col,
            bbox=dict(facecolor=C.bg, edgecolor='none', pad=1.5, alpha=0.9))
for (a, b), lab, ha, dx, dy in (((-1, 0), f'{MINUS}1', 'right', -0.1, 0.12), ((1, 0), '1', 'left', 0.1, 0.12),
                                ((0, 1), 'i', 'left', 0.1, 0.1), ((0, -1), f'{MINUS}i', 'left', 0.1, -0.32)):
    ax.text(a + dx, b + dy, lab, fontsize=10, color=C.series[0], ha=ha)
ax.set_xlim(-3.6, 3.6)
ax.set_ylim(-3.6, 3.6)
ax.set_xticks(range(-3, 4))
ax.set_yticks(range(-3, 4))
ax.set_xlabel('real part a')
ax.set_ylabel('imaginary part b')
fig.tight_layout()
if png:
    fig.savefig(png / 'gaussian-units.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'gaussian-units.svg')

# Zero divisors among functions
fig, axes = new(7.2, 2.8, ncols=3, sharey=True)
x = np.linspace(-2 * np.pi, 2 * np.pi, 801)
fp = np.maximum(np.sin(x), 0)
gp = np.maximum(-np.sin(x), 0)
for ax, y, col, title in ((axes[0], fp, C.series[0], 'f(x) = max(sin x, 0)'),
                          (axes[1], gp, C.series[1], f'g(x) = max({MINUS}sin x, 0)'),
                          (axes[2], fp * gp, C.series[2], '(fg)(x) = 0 for every x')):
    ax.plot(x, y, color=col)
    ax.set_title(title, fontsize=10.5)
    ax.set_xlim(-2 * np.pi, 2 * np.pi)
    ax.set_ylim(-0.3, 1.3)
    ax.set_xticks([-2 * np.pi, -np.pi, 0, np.pi, 2 * np.pi])
    ax.set_xticklabels([f'{MINUS}2π', f'{MINUS}π', '0', 'π', '2π'])
    ax.set_xlabel('x')
fig.tight_layout()
if png:
    fig.savefig(png / 'function-zero-divisors.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'function-zero-divisors.svg')
