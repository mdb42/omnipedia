"""Figure for /library/divisibility-and-the-euclidean-algorithm: the Euclidean algorithm on
1729 and 1001 drawn as a rectangle cut into squares.

The divisions match tools/experiments/abstract-algebra/divisibility-and-the-euclidean-algorithm.py:
1729 = 1001*1 + 728, 1001 = 728*1 + 273, 728 = 273*2 + 182, 273 = 182*1 + 91, 182 = 91*2.

    python tools/figures/divisibility-and-the-euclidean-algorithm.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'divisibility-and-the-euclidean-algorithm'
A, B = 1729, 1001


def squares(x, y, w, h):
    """Cut the w-by-h rectangle at (x, y) into squares as the Euclidean algorithm does."""
    out, step = [], 0
    while w and h:
        if w >= h:
            q = w // h
            for k in range(q):
                out.append((x + k * h, y, h, step))
            x, w = x + q * h, w - q * h
        else:
            q = h // w
            for k in range(q):
                out.append((x, y + h - (k + 1) * w, w, step))
            h = h - q * w
        step += 1
    return out


fig, ax = new(7.0, 4.3)
ax.set_aspect('equal')
ax.axis('off')
for x, y, s, step in squares(0, 0, A, B):
    col = C.series[step % len(C.series)]
    ax.add_patch(plt.Rectangle((x, y), s, s, facecolor=col, alpha=0.30, edgecolor=C.text, lw=1.2))
    ax.text(x + s / 2, y + s / 2, str(s), ha='center', va='center', fontsize=11 if s < 200 else 13,
            color=C.text)
ax.set_xlim(-10, A + 10)
ax.set_ylim(-95, B + 10)
ax.text(A / 2, -40, f'{A}', ha='center', va='top', fontsize=12, color=C.muted)
ax.text(-25, B / 2, f'{B}', ha='right', va='center', fontsize=12, color=C.muted, rotation=90)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'tiling.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'square-tiling.svg')
