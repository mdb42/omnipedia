"""Figure for /wiki/ideals-and-principal-ideal-domains: the six ideals of Z_45 ordered by inclusion.

Each ideal is (d) for a positive divisor d of 45; it has 45/d elements and its quotient is Z_d.
The two maximal ideals, (3) and (5), are highlighted. Counts and inclusions are checked by
tools/experiments/abstract-algebra/ideals-and-principal-ideal-domains.py.

    python tools/figures/ideals-and-principal-ideal-domains.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

SLUG = 'ideals-and-principal-ideal-domains'
N = 45
# divisor d -> position (x, y); larger ideals higher up
pos = {1: (0, 3), 3: (-1.25, 2), 5: (1.25, 2), 9: (-1.25, 1), 15: (1.25, 1), 45: (0, 0)}
edges = [(1, 3), (1, 5), (3, 9), (3, 15), (5, 15), (9, 45), (15, 45)]
maximal = {3, 5}

fig, ax = new(7.0, 4.6)
ax.set_aspect('equal')
ax.axis('off')
W, H = 1.5, 0.62
for a, b in edges:
    (x0, y0), (x1, y1) = pos[a], pos[b]
    ax.plot([x0, x1], [y0 - H / 2, y1 + H / 2], color=C.muted, lw=1.3, zorder=1)

for d, (x, y) in pos.items():
    mx = d in maximal
    ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle='round,pad=0.02,rounding_size=0.12',
                                facecolor=C.surface2, edgecolor=C.series[1] if mx else C.muted,
                                lw=2.2 if mx else 1.0, zorder=2))
    name = '(1) = ℤ$_{45}$' if d == 1 else ('(0)' if d == N else f'({d})')
    ax.text(x, y + 0.11, name, ha='center', va='center', fontsize=12, color=C.text, zorder=3)
    ax.text(x, y - 0.15, f'{N // d} element' + ('s' if N // d > 1 else ''), ha='center', va='center',
            fontsize=10, color=C.muted, zorder=3)
    quo = 'zero ring' if d == 1 else f'ℤ$_{{{d}}}$'
    side = -1 if x < 0 else 1
    qx = x + side * (W / 2 + 0.12) if x != 0 else x + W / 2 + 0.12
    ax.text(qx, y, 'quotient ' + quo + (' (field)' if mx else ''), ha='left' if (side > 0 or x == 0) else 'right',
            va='center', fontsize=10, color=C.series[1] if mx else C.muted, zorder=3)

ax.text(0, -0.62, 'orange outline: the maximal ideals; lines join an ideal to the largest ideals inside it',
        ha='center', va='center', fontsize=10, color=C.muted)
ax.set_xlim(-3.9, 3.9)
ax.set_ylim(-0.85, 3.4)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'ideals-of-z45.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'ideals-of-z45.svg')
