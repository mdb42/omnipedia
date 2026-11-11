"""Figures for /wiki/subgroups-and-cyclic-groups.

1. subgroups-of-z36.svg: the nine subgroups of Z_36, one <d> for each divisor d of 36, with
   order 36/d; larger subgroups higher; a line joins a subgroup to the largest subgroups inside it.
2. subgroups-of-d8.svg: the 19 subgroups of the dihedral group D_8 of the octagon, drawn the same
   way; cyclic subgroups and the non-cyclic ones are marked differently.

Subgroups and inclusions are computed here with tools/experiments/abstract-algebra/groupkit.py
(the same enumeration that subgroups-and-cyclic-groups.py prints).

    python tools/figures/subgroups-and-cyclic-groups.py [png_dir]
"""
import sys
from pathlib import Path

from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'abstract-algebra'))

from wikifig import plt, C, new, save  # noqa: E402
from groupkit import Zn, D  # noqa: E402

SLUG = 'subgroups-and-cyclic-groups'
png = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def covers(subs):
    out = []
    for H in subs:
        for K in subs:
            if K < H and not any(K < M < H for M in subs):
                out.append((H, K))
    return out


def box(ax, x, y, top, bottom, w, h, edge, lw=1.0, dashed=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.1',
                                facecolor=C.surface2, edgecolor=edge, lw=lw, ls='--' if dashed else '-', zorder=2))
    ax.text(x, y + 0.1 * h / 0.5, top, ha='center', va='center', fontsize=11.5, color=C.text, zorder=3)
    ax.text(x, y - 0.13 * h / 0.5, bottom, ha='center', va='center', fontsize=9.5, color=C.muted, zorder=3)


# ---------------------------------------------------------------- Z_36
Z = Zn(36)
subs = Z.subgroups()
gen = {H: (min(h for h in H if h) if len(H) > 1 else 0) for H in subs}
pos = {}
for H in subs:
    o = len(H)
    a = b = 0
    while o % 2 == 0:
        o //= 2
        a += 1
    while o % 3 == 0:
        o //= 3
        b += 1
    pos[H] = (1.25 * (b - a), 1.0 * (a + b))
fig, ax = new(6.4, 5.0)
ax.set_aspect('equal')
ax.axis('off')
W, H_ = 1.35, 0.56
for big, small in covers(subs):
    (x0, y0), (x1, y1) = pos[big], pos[small]
    ax.plot([x0, x1], [y0 - H_ / 2, y1 + H_ / 2], color=C.muted, lw=1.2, zorder=1)
for Hs in subs:
    x, y = pos[Hs]
    d = gen[Hs]
    name = 'ℤ$_{36}$ = ⟨1⟩' if d == 1 else ('{0}' if d == 0 else f'⟨{d}⟩')
    box(ax, x, y, name, f'order {len(Hs)}', W, H_, C.series[0])
ax.text(1.0, 4.05, 'each step down\ndivides the order\nby 2 or by 3', ha='left', va='center', fontsize=9.5, color=C.muted)
ax.set_xlim(-3.2, 3.2)
ax.set_ylim(-0.5, 4.5)
if png:
    fig.savefig(png / 'subgroups-of-z36.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'subgroups-of-z36.svg')

# ---------------------------------------------------------------- D_8
G = D(8)
subs = G.subgroups()


def label(Hs):
    rot = sorted(k for e, k in Hs if e == 1)
    d = rot[1] if len(rot) > 1 else 8
    refl = sorted(k for e, k in Hs if e == -1)
    rs = lambda i: 's' if i == 0 else ('rs' if i == 1 else f'r$^{i}$s')
    rp = lambda j: 'r' if j == 1 else f'r$^{j}$'
    if len(Hs) == 1:
        return '{1}'
    if len(Hs) == 16:
        return 'D$_8$'
    if not refl:
        return f'⟨{rp(d)}⟩'
    if d == 8:
        return f'⟨{rs(refl[0])}⟩'
    return f'⟨{rp(d)}, {rs(refl[0])}⟩'


def key(Hs):
    return label(Hs).replace('$', '')


rows = {
    16: ['D_8'],
    8: ['⟨r^2, rs⟩', '⟨r⟩', '⟨r^2, s⟩'],
    4: ['⟨r^4, rs⟩', '⟨r^4, r^3s⟩', '⟨r^2⟩', '⟨r^4, s⟩', '⟨r^4, r^2s⟩'],
    2: ['⟨rs⟩', '⟨r^5s⟩', '⟨r^3s⟩', '⟨r^7s⟩', '⟨r^4⟩', '⟨s⟩', '⟨r^4s⟩', '⟨r^2s⟩', '⟨r^6s⟩'],
    1: ['{1}'],
}
bykey = {key(Hs): Hs for Hs in subs}
assert set(bykey) == {k for v in rows.values() for k in v}, sorted(bykey)
level = {16: 4, 8: 3, 4: 2, 2: 1, 1: 0}
pos = {}
for o, names in rows.items():
    n = len(names)
    for i, nm in enumerate(names):
        pos[bykey[nm]] = (1.12 * (i - (n - 1) / 2), 1.25 * level[o])
fig, ax = new(9.0, 5.4)
ax.set_aspect('equal')
ax.axis('off')
W, H_ = 0.98, 0.5
for big, small in covers(subs):
    (x0, y0), (x1, y1) = pos[big], pos[small]
    ax.plot([x0, x1], [y0 - H_ / 2, y1 + H_ / 2], color=C.muted, lw=1.0, zorder=1)
for Hs in subs:
    x, y = pos[Hs]
    cyc = any(len(G.generated([g])) == len(Hs) for g in Hs)
    box(ax, x, y, label(Hs), f'order {len(Hs)}', W, H_, C.series[0] if cyc else C.series[1],
        lw=1.0 if cyc else 2.0, dashed=False)
ax.text(0, -0.62, 'blue outline: cyclic subgroups; orange outline: subgroups that are not cyclic',
        ha='center', va='center', fontsize=10, color=C.muted)
ax.set_xlim(-5.2, 5.2)
ax.set_ylim(-0.85, 5.4)
if png:
    fig.savefig(png / 'subgroups-of-d8.png', dpi=110, facecolor=C.bg)
save(fig, SLUG, 'subgroups-of-d8.svg')
