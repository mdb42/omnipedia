"""Figure for /wiki/spelling-correction: the edit-distance tables for retreival -> retrieval,
Levenshtein (with one optimal path) and restricted Damerau-Levenshtein (with its path).

Run with the system python:  python tools/figures/spelling-correction.py
Tables come from tools/experiments/indexing/spelling.py.
"""
import os
import sys
from pathlib import Path

from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'indexing'))
from wikifig import plt, C, new, save  # noqa: E402
from spelling import backtrace, lev_table  # noqa: E402

SLUG = 'spelling-correction'
PNG = os.environ.get('WIKIFIG_PNG')
A, B = 'retreival', 'retrieval'


def osa_path(D, a, b):
    i, j, cells = len(a), len(b), []
    while i > 0 or j > 0:
        cells.append((i, j))
        if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1] and D[i][j] == D[i - 2][j - 2] + 1:
            cells.append(('swap', i - 1, j - 1))
            i, j = i - 2, j - 2
        elif i > 0 and j > 0 and D[i][j] == D[i - 1][j - 1] + (a[i - 1] != b[j - 1]):
            i, j = i - 1, j - 1
        elif i > 0 and D[i][j] == D[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    cells.append((0, 0))
    return cells


def draw(ax, D, path, title, swaps=()):
    n, m = len(A) + 1, len(B) + 1
    for i in range(n):
        for j in range(m):
            v = D[i][j]
            on = (i, j) in path
            face = '#2b3a66' if on else C.surface2
            ax.add_patch(Rectangle((j, -i), 1, -1, facecolor=face, edgecolor=C.grid, lw=0.6))
            ax.text(j + 0.5, -i - 0.5, str(v), ha='center', va='center', fontsize=11,
                    color=C.text if on else C.muted, fontweight='bold' if on else 'normal')
    for (i, j) in swaps:
        ax.add_patch(Rectangle((j, -i), 1, -1, facecolor='none', edgecolor=C.series[1], lw=1.6, ls='--'))
    for i, ch in enumerate('-' + A):
        ax.text(-0.5, -i - 0.5, ch if i else '', ha='center', va='center', fontsize=11, color=C.text,
                family='DejaVu Sans Mono')
    for j, ch in enumerate('-' + B):
        ax.text(j + 0.5, 0.5, ch if j else '', ha='center', va='center', fontsize=11, color=C.text,
                family='DejaVu Sans Mono')
    ax.set_xlim(-1, m)
    ax.set_ylim(-n, 1)
    ax.set_aspect('equal')
    ax.set_axis_off()
    ax.set_title(title, fontsize=12, pad=4)


D1 = lev_table(A, B)
p1 = {(i, j) for *_, i, j in backtrace(D1, A, B)} | {(0, 0)}
D2 = lev_table(A, B, transpose=True)
raw = osa_path(D2, A, B)
p2 = {c for c in raw if c[0] != 'swap'}
sw = [(c[1], c[2]) for c in raw if c[0] == 'swap']

fig, (a1, a2) = new(7, 3.9, ncols=2)
fig.subplots_adjust(wspace=0.08)
draw(a1, D1, p1, 'Levenshtein: distance 2')
draw(a2, D2, p2, 'with transpositions: distance 1', swaps=sw)
a1.text(-1, -11.0, 'rows: typed  retreival     columns: retrieval', fontsize=11, color=C.muted, ha='left')
if PNG:
    fig.savefig(Path(PNG) / 'retrieval-table.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'retrieval-table.svg')
print('Levenshtein path', sorted(p1), 'OSA path', sorted(p2), 'swap skips', sw)
