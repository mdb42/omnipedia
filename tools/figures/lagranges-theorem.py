"""Figure for /wiki/lagranges-theorem: left and right cosets of H = <r^4, s> in D_8.

The 16 symmetries of the octagon are laid out in two rows, rotations r^a on top and reflections
r^a s below, with a in columns 0..7. Each cell is outlined and lettered by the coset containing
it: left cosets gH in the upper panel, right cosets Hg in the lower panel. The rotation row is
grouped the same way in both, but the reflections are grouped differently, because H is not
normal. Cosets computed with tools/experiments/abstract-algebra/groupkit.py, as in
tools/experiments/abstract-algebra/lagranges-theorem.py.

    python tools/figures/lagranges-theorem.py [png_dir]
"""
import sys
from pathlib import Path

from matplotlib.patches import Rectangle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'abstract-algebra'))

from wikifig import plt, C, new, save  # noqa: E402
from groupkit import D  # noqa: E402

SLUG = 'lagranges-theorem'
D8 = D(8)
r, s = (1, 1), (-1, 0)
H = D8.generated([D8.pow(r, 4), s])


def cosets(side):
    out = []
    for a in range(8):  # representatives 1, r, r^2, r^3 come first, so the letters follow them
        g = D8.pow(r, a)
        c = frozenset(D8.mul(g, h) if side == 'left' else D8.mul(h, g) for h in H)
        if c not in out:
            out.append(c)
    return out


def label(e, k):
    if e == 1:
        return '1' if k == 0 else ('$r$' if k == 1 else f'$r^{k}$')
    return '$s$' if k == 0 else ('$rs$' if k == 1 else f'$r^{k}s$')


fig, axes = new(8.0, 4.6, nrows=2)
titles = {'left': 'left cosets $gH$', 'right': 'right cosets $Hg$'}
reps = ['$H$', '$rH$', '$r^2H$', '$r^3H$']
reps_r = ['$H$', '$Hr$', '$Hr^2$', '$Hr^3$']
for ax, side in zip(axes, ('left', 'right')):
    ax.set_aspect('equal')
    ax.axis('off')
    cs = cosets(side)
    which = {g: i for i, c in enumerate(cs) for g in c}
    for row, e in enumerate((1, -1)):
        for k in range(8):
            i = which[(e, k)]
            y = 1 - row
            ax.add_patch(Rectangle((k, y), 0.92, 0.92, facecolor=C.surface2, edgecolor=C.series[i], lw=2.0))
            ax.text(k + 0.46, y + 0.58, label(e, k), ha='center', va='center', fontsize=12.5, color=C.text)
            ax.text(k + 0.46, y + 0.2, 'ABCD'[i], ha='center', va='center', fontsize=10, color=C.series[i])
    ax.text(-0.15, 1.46, 'rotations', ha='right', va='center', fontsize=10, color=C.muted)
    ax.text(-0.15, 0.46, 'reflections', ha='right', va='center', fontsize=10, color=C.muted)
    names = reps if side == 'left' else reps_r
    key = '   '.join(f'{"ABCD"[i]} = {names[i]}' for i in range(4))
    ax.text(3.96, 2.25, f'{titles[side]}:   {key}', ha='center', va='center', fontsize=10.5, color=C.text)
    ax.set_xlim(-1.9, 8.1)
    ax.set_ylim(-0.1, 2.5)
fig.subplots_adjust(hspace=0.05)
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'cosets-in-d8.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'cosets-in-d8.svg')
