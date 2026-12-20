"""Figures for the library page Computing Vector Scores (slug computing-vector-scores).

Run with the system python:  python tools/figures/computing-vector-scores.py [png_dir]
Writes SVGs to app/static/wiki/computing-vector-scores/. With png_dir, also writes PNG previews.
The postings are those of the running example (tools/experiments/vsm/running_example.py).
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyBboxPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'vsm'))
from wikifig import plt, C, new, save  # noqa: E402
import running_example as rx  # noqa: E402

SLUG = 'computing-vector-scores'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def access_order():
    terms = ['best', 'car', 'insurance']
    post = rx.postings()
    cells = [(r, rx.NAMES.index(d), d, tf) for r, t in enumerate(terms) for d, tf in post[t]]
    fig, axes = new(7, 3.4, ncols=2)
    for ax, mode, title, col in [(axes[0], 'row', 'term at a time: one list after another', C.series[0]),
                                 (axes[1], 'col', 'document at a time: all lists in step', C.series[1])]:
        if mode == 'row':
            for r, t in enumerate(terms):
                y = 2 - r
                ax.add_patch(FancyBboxPatch((0.02, y - 0.42), 3.96, 0.84, boxstyle='round,pad=0,rounding_size=0.12',
                                            fc=col, alpha=0.16, ec='none'))
                ax.text(4.08, y, f'pass {r + 1}', ha='left', va='center', color=col, fontsize=11)
        else:
            for c, d in enumerate(rx.NAMES):
                ax.add_patch(FancyBboxPatch((c + 0.04, -0.45), 0.92, 2.9, boxstyle='round,pad=0,rounding_size=0.12',
                                            fc=col, alpha=0.16, ec='none'))
                ax.text(c + 0.5, -0.62, f'{c + 1}', ha='center', va='center', color=col, fontsize=11)
            ax.text(-0.05, -0.62, 'step', ha='right', va='center', color=col, fontsize=11)
        for r, c, d, tf in cells:
            y = 2 - r
            ax.add_patch(FancyBboxPatch((c + 0.1, y - 0.3), 0.8, 0.6, boxstyle='round,pad=0,rounding_size=0.08',
                                        fc=C.surface2, ec=C.muted, lw=0.8))
            ax.text(c + 0.5, y, f'{d}: {tf}', ha='center', va='center', color=C.text, fontsize=11)
        ax.set_xlim(-1.0, 4.7)
        ax.set_ylim(-0.85, 2.8)
        for r, t in enumerate(terms):
            ax.text(-0.05, 2 - r, t, ha='right', va='center', color=C.text, fontsize=11)
        for c, d in enumerate(rx.NAMES):
            ax.text(c + 0.5, 2.62, d, ha='center', va='center', color=C.muted, fontsize=11)
        ax.set_title(title, fontsize=11)
        ax.axis('off')
    fig.tight_layout(w_pad=0.5)
    finish(fig, 'access-order.svg')


if __name__ == '__main__':
    access_order()
