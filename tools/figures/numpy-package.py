"""Figures for /library/numpy.

Reads tools/experiments/data-science/data/numpy.json
(run tools/experiments/data-science/numpy-package.py first).
Run:  python tools/figures/numpy-package.py
(Not numpy.py: a file of that name here would shadow the real NumPy for wikifig and every
other figure script.)
"""
import json
import sys
from pathlib import Path

from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'numpy'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
NL = '\n'


def grid(ax, x0, y0, rows, cols, fill, ghost_rows=(), ghost_cols=(), labels=None, w=0.6, h=0.42, fs=8.5):
    """Draw a rows x cols block of cells with top-left corner (x0, y0). Ghost cells are the
    virtual copies made by broadcasting: dashed outline, no fill."""
    for i in range(rows):
        for j in range(cols):
            ghost = i in ghost_rows or j in ghost_cols
            ax.add_patch(Rectangle((x0 + j * w, y0 - (i + 1) * h), w, h,
                                   facecolor='none' if ghost else fill,
                                   edgecolor=C.muted if ghost else C.bg,
                                   linestyle='--' if ghost else '-', linewidth=1))
            if labels is not None:
                ax.text(x0 + (j + 0.5) * w, y0 - (i + 0.5) * h, labels[i][j], ha='center', va='center',
                        fontsize=fs, color=C.muted if ghost else C.text)


def broadcasting():
    fig, axs = plt.subplots(1, 3, figsize=(10.4, 3.7))
    for ax in axs:
        ax.set_xlim(0, 5)
        ax.set_ylim(-3.3, 0.9)
        ax.set_aspect('equal')
        ax.axis('off')
    w = 0.6
    # 1: (n, 3) minus (3,): the row of means is repeated down the rows
    ax = axs[0]
    grid(ax, 0.1, 0.2, 5, 3, C.series[0], labels=[['age', 'sbp', 'dbp']] + [['', '', '']] * 4)
    ax.text(0.1 + 1.5 * w, 0.4, 'X  (5232, 3)', ha='center', fontsize=10)
    ax.text(2.12, -0.85, '−', fontsize=16, ha='center', va='center')
    grid(ax, 2.45, 0.2, 5, 3, C.series[1], ghost_rows=(1, 2, 3, 4), labels=[['m1', 'm2', 'm3']] * 5, fs=9)
    ax.text(2.45 + 1.5 * w, 0.4, 'mean  (3,)', ha='center', fontsize=10)
    ax.text(2.5, -2.3, NL.join(['means m = (49.8, 126.3, 72.5); trailing',
                                'sizes 3 and 3 match, so m is treated as',
                                '(1, 3) and repeated down all 5,232 rows',
                                '(dashed cells: never copied)']),
            ha='center', va='top', fontsize=9, color=C.muted)
    ax.set_title('Centre every column', fontsize=11)
    # 2: (3, 1) against (n,): an outer comparison
    ax = axs[1]
    grid(ax, 0.1, 0.2, 3, 4, C.series[1], ghost_cols=(1, 2, 3), labels=[['120'] * 4, ['130'] * 4, ['140'] * 4])
    ax.text(0.1 + 2 * w, 0.4, 'cut[:, None]  (3, 1)', ha='center', fontsize=10)
    ax.text(2.82, -0.62, '≤', fontsize=15, ha='center', va='center')
    grid(ax, 3.15, 0.2, 3, 3, C.series[0], ghost_rows=(1, 2), labels=[['sbp', '', '']] * 3)
    ax.text(3.15 + 1.5 * w, 0.4, 'sbp  (5232,)', ha='center', fontsize=10)
    counts = D['broadcast']['counts']
    ax.text(2.5, -1.55, 'result: shape (3, 5232); row sums', ha='center', va='top', fontsize=9.5)
    ax.text(2.5, -1.95, NL.join(f'at least {c} mm Hg: {n:,} adults' for c, n in zip(D['broadcast']['cut'], counts)),
            ha='center', va='top', fontsize=9.5)
    ax.set_title('Compare against three cutoffs', fontsize=11)
    # 3: (n, 3) against (n,): trailing sizes 3 and n differ
    ax = axs[2]
    grid(ax, 0.1, 0.2, 5, 3, C.series[0], labels=[['', '', '']] * 5)
    ax.text(0.1 + 1.5 * w, 0.4, 'X  (5232, 3)', ha='center', fontsize=10)
    ax.text(2.12, -0.85, '−', fontsize=16, ha='center', va='center')
    grid(ax, 2.45, 0.2, 1, 4, C.series[7], labels=[['r1', 'r2', 'r3', '…']])
    ax.text(2.45 + 2 * w, 0.4, 'row means  (5232,)', ha='center', fontsize=10)
    ax.text(3.65, -0.5, NL.join(['trailing sizes', '3 and 5232:', 'neither is 1,', 'ValueError']),
            ha='center', va='top', fontsize=9, color=C.text)
    ax.text(2.5, -2.3, NL.join(['fix: means[:, None] has shape', '(5232, 1), which broadcasts',
                                'across the three columns']),
            ha='center', va='top', fontsize=9, color=C.muted)
    ax.set_title('A shape that does not broadcast', fontsize=11)
    save(fig, SLUG, 'broadcasting.svg')


if __name__ == '__main__':
    broadcasting()
