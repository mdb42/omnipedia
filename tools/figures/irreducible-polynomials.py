"""Figures for /wiki/irreducible-polynomials.

roots-of-f.svg: the running example f = x^4 + x^3 - x^2 - 2x - 2 = (x^2 - 2)(x^2 + x + 1), its graph
    over the reals (crossing the axis only at -sqrt 2 and sqrt 2) and its four roots in the complex
    plane (the real pair from x^2 - 2, the conjugate pair from x^2 + x + 1).
irreducible-counts.svg: the number of monic irreducible polynomials of degree n over Z_2 and Z_3,
    n = 1..8, against p^n / n. The counts are recomputed here by trial division and match
    tools/experiments/abstract-algebra/irreducible-polynomials.py.

    python tools/figures/irreducible-polynomials.py [png_dir]
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'abstract-algebra'))

import numpy as np  # noqa: E402
from wikifig import C, new, save  # noqa: E402
from polyarith import Zmod, all_monic, is_irreducible_fp  # noqa: E402

SLUG = 'irreducible-polynomials'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None

# --- roots of f ---------------------------------------------------------------------------
fig, (ax1, ax2) = new(7.6, 3.6, ncols=2, gridspec_kw={'width_ratios': [1.25, 1]})
xs = np.linspace(-2.1, 1.75, 400)
ys = xs ** 4 + xs ** 3 - xs ** 2 - 2 * xs - 2
ax1.axhline(0, color=C.muted, lw=0.8)
ax1.plot(xs, ys, color=C.series[0])
r2 = math.sqrt(2)
for x in (-r2, r2):
    ax1.plot([x], [0], 'o', color=C.series[1], ms=8, mec=C.bg, mew=1.5, zorder=5)
ax1.annotate(r'$-\sqrt{2}$', (-r2, 0), xytext=(-r2 - 0.05, 2.6), ha='center', color=C.text)
ax1.annotate(r'$\sqrt{2}$', (r2, 0), xytext=(r2, 2.6), ha='center', color=C.text)
for x, v in ((-2, 6), (-1, -1), (1, -3), (2, 14)):
    if -2.1 <= x <= 1.75:
        ax1.plot([x], [v], 's', color=C.series[2], ms=6, zorder=5)
ax1.text(-1.0, -1.0 - 0.9, '$f(-1) = -1$', ha='center', va='top', fontsize=10, color=C.muted)
ax1.text(1.0, -3.0 - 0.6, '$f(1) = -3$', ha='center', va='top', fontsize=10, color=C.muted)
ax1.set_ylim(-5.2, 7)
ax1.set_xlabel('$x$')
ax1.set_title('$f$ over the reals')

ax2.set_aspect('equal')
t = np.linspace(0, 2 * math.pi, 200)
ax2.plot(np.cos(t), np.sin(t), color=C.grid, lw=1)
ax2.axhline(0, color=C.muted, lw=0.8)
ax2.axvline(0, color=C.muted, lw=0.8)
ax2.plot([-r2, r2], [0, 0], 'o', color=C.series[1], ms=8, mec=C.bg, mew=1.5, zorder=5)
h = math.sqrt(3) / 2
ax2.plot([-0.5, -0.5], [h, -h], 'D', color=C.series[4], ms=7, mec=C.bg, mew=1.5, zorder=5)
ax2.text(r2, -0.36, r'$x^2 - 2$', ha='center', fontsize=10, color=C.text)
ax2.text(-0.42, h + 0.18, r'$\omega$', ha='center', color=C.text)
ax2.text(-0.42, -h - 0.36, r'$\bar\omega$', ha='center', color=C.text)
ax2.text(-0.68, h, r'$x^2 + x + 1$', ha='right', va='center', fontsize=10, color=C.text)
ax2.set_xlim(-1.9, 1.9)
ax2.set_ylim(-1.45, 1.45)
ax2.set_xlabel('real part')
ax2.set_ylabel('imaginary part')
ax2.set_title(r'the four roots in $\mathbb{C}$')
fig.tight_layout()
if PNG:
    fig.savefig(PNG / 'roots.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'roots-of-f.svg')

# --- counts of irreducibles ----------------------------------------------------------------
ns = list(range(1, 9))
fig, ax = new(6.4, 3.6)
for slot, p in ((0, 2), (1, 3)):
    K = Zmod(p)
    counts = [sum(1 for f in all_monic(K, n) if is_irreducible_fp(K, f)) for n in ns]
    print(f'p = {p}:', counts)
    ax.plot(ns, counts, 'o', color=C.series[slot], ms=8, zorder=4)
    ax.plot(ns, [p ** n / n for n in ns], '-', color=C.series[slot], lw=1.5, alpha=0.6)
    ax.text(8.15, counts[-1], f'$\\mathbb{{Z}}_{p}$: {counts[-1]}', va='center', color=C.text)
ax.set_yscale('log')
ax.set_xticks(ns)
ax.set_xlim(0.6, 9.0)
ax.set_xlabel('degree $n$')
ax.set_ylabel('monic irreducibles (log scale)')
ax.text(4.6, 1.6, 'dots: exact counts;  lines: $p^n/n$', color=C.muted, fontsize=10)
if PNG:
    fig.savefig(PNG / 'counts.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'irreducible-counts.svg')
