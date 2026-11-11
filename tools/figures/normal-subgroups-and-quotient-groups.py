"""Figure for /wiki/normal-subgroups-and-quotient-groups: the Cayley table of D_8 sorted by cosets.

Rows and columns list the 16 elements of D_8 grouped by the left cosets of a subgroup; the cell
in row a and column b is shaded by the left coset that contains the product ab. Left panel: the
normal subgroup N = <r> of rotations (two cosets), where every block of the table, one row coset
against one column coset, has a single shade, so the product of two cosets is a coset. Right
panel: H = <r^4, s> (four cosets, not normal), where blocks mix shades, so the coset of ab is not
determined by the cosets of a and b. Shades are levels of one blue ramp (light to dark), so they
differ in lightness as well as colour. Products computed with
tools/experiments/abstract-algebra/groupkit.py, as in normal-subgroups-and-quotient-groups.py.

    python tools/figures/normal-subgroups-and-quotient-groups.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import ListedColormap

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'abstract-algebra'))

from wikifig import plt, C, new, save  # noqa: E402
from groupkit import D  # noqa: E402

SLUG = 'normal-subgroups-and-quotient-groups'
D8 = D(8)
r, s = (1, 1), (-1, 0)


def table(K, reps):
    cos = [frozenset(D8.mul(g, k) for k in K) for g in reps]
    order = [x for c in cos for x in sorted(c, key=lambda y: D8.idx[y])]
    which = {x: i for i, c in enumerate(cos) for x in c}
    M = np.array([[which[D8.mul(a, b)] for b in order] for a in order])
    return M, order, len(cos)


panels = [
    (D8.generated([r]), [D8.e, s], 'normal: $N = \\langle r\\rangle$, 2 cosets'),
    (D8.generated([D8.pow(r, 4), s]), [D8.pow(r, a) for a in range(4)], 'not normal: $H = \\langle r^4, s\\rangle$, 4 cosets'),
]
shades = {2: [C.seq[1], C.seq[8]], 4: [C.seq[0], C.seq[3], C.seq[6], C.seq[9]]}
fig, axes = new(8.0, 4.3, ncols=2)
for ax, (K, reps, title) in zip(axes, panels):
    M, order, m = table(K, reps)
    ax.imshow(M, cmap=ListedColormap(shades[m]), vmin=-0.5, vmax=m - 0.5, interpolation='nearest')
    size = len(K)
    for t in range(1, m):
        ax.axhline(t * size - 0.5, color=C.text, lw=1.6)
        ax.axvline(t * size - 0.5, color=C.text, lw=1.6)
    ax.set_xticks([size * i + (size - 1) / 2 for i in range(m)])
    ax.set_yticks([size * i + (size - 1) / 2 for i in range(m)])
    lab = ['$N$', '$sN$'] if m == 2 else ['$H$', '$rH$', '$r^2H$', '$r^3H$']
    ax.set_xticklabels(lab, fontsize=11)
    ax.set_yticklabels(lab, fontsize=11)
    ax.tick_params(length=0)
    ax.xaxis.tick_top()
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(title, fontsize=11, pad=26)
    ax.set_xlabel('column element $b$', fontsize=10, color=C.muted)
    ax.set_ylabel('row element $a$', fontsize=10, color=C.muted)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=shades[m][i], label=lab[i]) for i in range(m)], title='coset of $ab$',
              title_fontsize=9.5, fontsize=9.5, loc='upper center', bbox_to_anchor=(0.5, -0.12), ncol=m,
              handlelength=1.2, columnspacing=1.0, labelcolor=C.text)
fig.subplots_adjust(wspace=0.35)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'coset-tables-d8.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'coset-tables-d8.svg')
