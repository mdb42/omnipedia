"""Figures for the skip-pointers article.

skip-path.svg     the 49-entry list (multiples of 3) laid out in rows of 7, one row per skip
                  span, showing which entries the skip-aware intersection with 40, 41, 90, 141
                  compares, which it jumps over, and the skips it follows.
spacing-cost.svg  docID comparisons plus skip checks against skip spacing, for a list of
                  10,000 postings intersected with 1, 10 or 100 random docIDs (30 seeds).

Run: python tools/figures/skip-pointers.py [png_dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'boolean'))
from wikifig import plt, C, new, save  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402
from skip_pointers import intersect_with_skips, spacing_experiment  # noqa: E402

PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None

# ---- skip-path diagram -------------------------------------------------------
long = list(range(3, 148, 3))
short = [40, 41, 90, 141]
trace = []
intersect_with_skips(long, short, 7, None, trace)
compared = {t[1] for t in trace if t[0] == 'cmp'}
landed = [t[1] for t in trace if t[0] == 'skip']
answer = {90, 141}

fig, ax = new(7, 4.6)
ax.axis('off')
ax.set_aspect('equal')
W, H, GX, GY = 0.82, 0.55, 1.0, 0.9
pos = {}
for k, d in enumerate(long):
    r, c = divmod(k, 7)
    x, y = c * GX + 1.3, -r * GY
    pos[d] = (x, y)
    if d in answer:
        face, edge, col, wt = C.series[2], C.series[2], C.bg, 'bold'
    elif d in compared:
        face, edge, col, wt = C.surface2, C.series[0], C.text, 'normal'
    else:
        face, edge, col, wt = 'none', C.grid, C.muted, 'normal'
    ax.add_patch(Rectangle((x - W / 2, y - H / 2), W, H, facecolor=face, edgecolor=edge, linewidth=1.4,
                           linestyle='-' if d in compared else ':'))
    ax.text(x, y, str(d), ha='center', va='center', fontsize=11, color=col, fontweight=wt)
# skip pointers: from the first entry of each row to the first entry of the next
for k in range(0, 49, 7):
    if k + 7 < 49:
        a, b = long[k], long[k + 7]
        used = b in landed
        (x0, y0), (x1, y1) = pos[a], pos[b]
        ax.add_patch(FancyArrowPatch((x0 - W / 2, y0), (x1 - W / 2, y1), connectionstyle='arc3,rad=0.55',
                                     arrowstyle='-|>', mutation_scale=12, linewidth=2 if used else 1.1,
                                     color=C.series[1] if used else C.muted,
                                     linestyle='-' if used else (0, (3, 2))))
ax.text(0.15, 0.55, 'skips', color=C.muted, fontsize=11, ha='center')
for r in range(7):
    ax.text(8.3, -r * GY, f'span {r + 1}', color=C.muted, fontsize=11, va='center')
ax.set_xlim(-0.2, 9.4)
ax.set_ylim(-6 * GY - 0.5, 0.9)
fig.tight_layout()
if PNG:
    fig.savefig(PNG / 'skip-path.png', dpi=110, facecolor=C.bg)
save(fig, 'skip-pointers', 'skip-path.svg')

# ---- spacing cost -----------------------------------------------------------
L = 10_000
spacings = sorted({int(round(v)) for v in np.logspace(0, math.log10(L / 2), 40)} | {10, 32, 100})
res = spacing_experiment(L=L, xs=(1, 10, 100), spacings=spacings)
fig, ax = new(7, 4.2)
marks = ['o', 's', '^']
tags = {1: '√L', 10: '√(L/10)', 100: '√(L/100)'}
for n, x in enumerate((1, 10, 100)):
    s = np.array(spacings)
    lo = np.array([res[x][v][0] for v in s])
    med = np.array([res[x][v][1] for v in s])
    hi = np.array([res[x][v][2] for v in s])
    col = C.series[n]
    ax.fill_between(s, lo, hi, color=col, alpha=0.22, linewidth=0)
    ax.plot(s, med, color=col, marker=marks[n], markersize=4, label=f'short list x = {x}')
    opt = math.sqrt(L / x)
    ax.axvline(opt, color=col, linestyle=':', linewidth=1.2)
    ax.text(opt, 2.6e4 if x != 10 else 1.5e4, tags[x], color=col, fontsize=11, ha='center', va='center')
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xlabel('Skip spacing s (entries per skip), long list of L = 10,000')
ax.set_ylabel('Comparisons + skip checks')
ax.set_xlim(0.8, 8000)
ax.set_ylim(15, 4e4)
ax.legend(loc='lower center', ncol=3, fontsize=11, handlelength=2.5)
ax.minorticks_off()
fig.tight_layout()
if PNG:
    fig.savefig(PNG / 'spacing-cost.png', dpi=110, facecolor=C.bg)
save(fig, 'skip-pointers', 'spacing-cost.svg')
for x in (1, 10, 100):
    best = min(spacings, key=lambda v: res[x][v][1])
    q = res[x]
    r = round(math.sqrt(L / x))
    print(f'x={x}: best spacing {best}, median {q[best][1]:.0f} [IQR {q[best][0]:.0f}-{q[best][2]:.0f}]; '
          f'at sqrt(L/x)={r}: {q[r][1]:.0f}; at 100: {q[100][1]:.0f} [{q[100][0]:.0f}-{q[100][2]:.0f}]; '
          f'at 1: {q[1][1]:.0f}; at {spacings[-1]}: {q[spacings[-1]][1]:.0f}')
