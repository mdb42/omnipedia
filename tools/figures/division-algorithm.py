"""Figure for /library/division-algorithm: the division algorithm on the number line.

Numbers match tools/experiments/abstract-algebra/division-algorithm.py (b = 7, a = 23 and -23).

    python tools/figures/division-algorithm.py [png_dir]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'division-algorithm'
B = 7


def panel(ax, a, color):
    q, r = a // B, a % B
    lo, hi = -35, 35
    ax.set_xlim(lo - 1, hi + 1)
    ax.set_ylim(-1.9, 1.4)
    ax.axis('off')
    ax.plot([lo, hi], [0, 0], color=C.muted, lw=1)
    for m in range(lo, hi + 1, B):
        ax.plot([m, m], [-0.18, 0.18], color=C.text, lw=1.2)
        ax.text(m, -0.5, str(m), ha='center', va='top', fontsize=11, color=C.text)
    for n in range(lo, hi + 1):
        if n % B:
            ax.plot([n, n], [-0.07, 0.07], color=C.muted, lw=0.6)
    # the interval [bq, bq + b) that contains a
    ax.add_patch(plt.Rectangle((B * q, -0.12), B, 0.24, color=color, alpha=0.30, lw=0))
    ax.plot([a], [0], 'o', color=color, ms=8, zorder=5)
    ax.text(a, 0.9, f'a = {a}', ha='center', va='bottom', fontsize=11, color=color)
    ax.annotate('', xy=(a, 0.28), xytext=(B * q, 0.28),
                arrowprops=dict(arrowstyle='<->', color=color, lw=1.5,
                                    shrinkA=0, shrinkB=0, mutation_scale=9))
    ax.text(B * q - 0.6, 0.28, f'r = {r}', ha='right', va='center', fontsize=11, color=C.text)
    qs = f'({q})' if q < 0 else f'{q}'
    ax.set_title(f'{a} = 7 \u00b7 {qs} + {r},  with 0 \u2264 {r} < 7', loc='left', fontsize=12)
    ax.text(B * q, -1.15, f'bq = {B * q}', ha='center', va='top', fontsize=11, color=color)


fig, axes = new(7.0, 3.6, nrows=2)
panel(axes[0], 23, C.series[0])
panel(axes[1], -23, C.series[1])
fig.tight_layout(h_pad=0.4)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'number-line.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'number-line.svg')
