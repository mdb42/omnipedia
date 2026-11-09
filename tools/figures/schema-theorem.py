"""Figures and worked numbers for the article schema-theorem.

1. hypercube.svg: the 3-bit strings as the corners of a cube, with the schema 1** (a face,
   order 1), *10 (an edge, order 2) and 011 (a corner, order 3) marked.
2. A worked example on Goldberg's x^2 population (01101, 11000, 01000, 10011; f = x^2), for
   the schemata 1****, *10** and 1***0, with pc = 1 and pm = 0.001 (the simple-genetic-algorithm
   article's settings): order, defining length, m(H, 0), f(H, 0), the fitness ratio, the
   survival factor, the schema theorem's bound, the exact conditional expectation
   E[m(H, 1) | P(0)] computed by enumerating every pair of parents, cut site and mutation,
   and the count in the next generation of the article's hand-worked example (children
   01100, 11001, 11011, 10000). Also counts the distinct schemata with at least one instance.
3. cut-sites.svg: the four cut sites of a 5-bit string, with the sites that fall inside the
   defining length of *10** and 1***0 marked.
4. schema-run.svg: run 0 of schema_check.py (N = 40, L = 16, pc = 0.8, pm = 1/16, f = 1 + ones,
   2,000 Monte Carlo transitions per generation) for H1 = 1*************** and
   H4 = 1**************1: at each generation t, the bound B(H, t), the Monte Carlo estimate of
   E[m(H, t+1) | P(t)], and the realized m(H, t+1). Prints H1's fitness ratio over the run.

Run: python tools/figures/schema-theorem.py [png dir]
"""
import sys
from itertools import product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import schema_check as sc  # noqa: E402

SLUG = 'schema-theorem'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def png(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')


# ------------------------------------------------------------------ 1. cube

def cube():
    # oblique projection of the unit cube; bit 1 -> x, bit 2 -> y (depth), bit 3 -> z
    def P(s):
        a, b, c = (int(ch) for ch in s)
        return np.array([a * 2.2 + b * 1.0, c * 2.0 + b * 0.8])
    verts = [''.join(t) for t in product('01', repeat=3)]
    fig, ax = new(7, 4.3)
    ax.set_aspect('equal')
    ax.axis('off')
    # face 1**
    face = [P(s) for s in ('100', '110', '111', '101')]
    ax.add_patch(plt.Polygon(face, closed=True, facecolor=C.series[0], alpha=0.35,
                             edgecolor=C.series[0], lw=2))
    for u in verts:
        for v in verts:
            if u < v and sum(x != y for x, y in zip(u, v)) == 1:
                p, q = P(u), P(v)
                ax.plot([p[0], q[0]], [p[1], q[1]], color=C.muted, lw=1, zorder=1)
    # edge *10
    p, q = P('010'), P('110')
    ax.plot([p[0], q[0]], [p[1], q[1]], color=C.series[1], lw=5, zorder=2,
            solid_capstyle='round')
    for s in verts:
        x, y = P(s)
        special = s == '011'
        ax.plot(x, y, marker='D' if special else 'o', markersize=11 if special else 7,
                color=C.series[2] if special else C.text, zorder=3)
        dx = -0.12 if s[0] == '0' else 0.12
        ax.text(x + dx, y + 0.17, s, ha='right' if s[0] == '0' else 'left', va='bottom',
                fontsize=12, color=C.text, zorder=4)
    ax.text(4.0, 1.6, '1**  order 1, a face\n(4 strings)', color=C.series[0], fontsize=11,
            ha='left', va='center')
    ax.text(1.6, -0.35, '*10  order 2, the edge from 010 to 110 (2 strings)',
            color=C.series[1], fontsize=11, ha='center', va='top')
    ax.text(-0.35, 2.75, '011  order 3,\na corner (1 string)', color=C.series[2], fontsize=11,
            ha='right', va='center')
    ax.set_xlim(-2.6, 6.0)
    ax.set_ylim(-0.9, 3.3)
    png(fig, 'hypercube.svg')
    save(fig, SLUG, 'hypercube.svg')


# ------------------------------------------------------------------ 2. worked example

POP = ['01101', '11000', '01000', '10011']
KIDS = ['01100', '11001', '11011', '10000']
SCHEMATA = ['1****', '*10**', '1***0']
L, PC, PM = 5, 1.0, 0.001


def inst(s, h):
    return all(c == '*' or c == b for c, b in zip(h, s))


def order(h):
    return sum(c != '*' for c in h)


def dlen(h):
    pos = [i for i, c in enumerate(h) if c != '*']
    return pos[-1] - pos[0]


def p_member_after_mutation(s, h):
    p = 1.0
    for c, b in zip(h, s):
        if c != '*':
            p *= (1 - PM) if c == b else PM
    return p


def exact_expectation(h):
    f = np.array([int(s, 2) ** 2 for s in POP], float)
    p = f / f.sum()
    n = len(POP)
    e_pair = 0.0
    for i, a in enumerate(POP):
        for j, b in enumerate(POP):
            w = p[i] * p[j]
            nocross = p_member_after_mutation(a, h) + p_member_after_mutation(b, h)
            cross = 0.0
            for k in range(1, L):
                c1, c2 = a[:k] + b[k:], b[:k] + a[k:]
                cross += (p_member_after_mutation(c1, h) + p_member_after_mutation(c2, h)) / (L - 1)
            e_pair += w * ((1 - PC) * nocross + PC * cross)
    return n / 2 * e_pair


def worked():
    f = {s: int(s, 2) ** 2 for s in POP}
    fbar = sum(f.values()) / len(POP)
    print('2. Worked example, x^2 population, pc = 1, pm = 0.001; mean fitness', fbar)
    for h in SCHEMATA:
        members = [s for s in POP if inst(s, h)]
        m = len(members)
        fh = sum(f[s] for s in members) / m
        ratio = fh / fbar
        surv_x = 1 - PC * dlen(h) / (L - 1)
        surv_m = (1 - PM) ** order(h)
        bound = m * ratio * surv_x * surv_m
        simple = m * ratio * (1 - PC * dlen(h) / (L - 1) - order(h) * PM)
        realized = sum(inst(s, h) for s in KIDS)
        print(f'  {h}: o = {order(h)}, delta = {dlen(h)}, instances {members}, m = {m}, '
              f'f(H) = {fh}, ratio = {ratio:.4f}')
        print(f'      selection alone: m * ratio = {m * ratio:.4f}; crossover factor {surv_x:.4f}; '
              f'mutation factor {surv_m:.6f}; bound {bound:.4f} (simplified form {simple:.4f})')
        print(f'      exact E[m(H,1) | P(0)] = {exact_expectation(h):.4f}; hand-worked next '
              f'generation: {realized} ({[s for s in KIDS if inst(s, h)]})')
    p = {s: f[s] / sum(f.values()) for s in POP}
    p1 = sum(p[s] for s in POP if s[0] == '1')
    p0 = sum(p[s] for s in POP if s[-1] == '0')
    print(f'  1***0 under crossover: P(parent has first bit 1) = {p1:.5f}, P(last bit 0) = {p0:.5f}; '
          f'each child is an instance with probability {p1 * p0:.5f} before mutation; '
          f'4 children: {4 * p1 * p0:.5f}')
    pa = sum(p[s] for s in POP if s[1:3] == '10')
    print(f'  *10** : P(parent has 10 at positions 2-3) = {pa:.5f}; '
          f'P(1 at position 2) = {sum(p[s] for s in POP if s[1] == "1"):.5f}, '
          f'P(0 at position 3) = {sum(p[s] for s in POP if s[2] == "0"):.5f}')
    kf = [int(s, 2) ** 2 for s in KIDS]
    k1 = [int(s, 2) ** 2 for s in KIDS if s[0] == '1']
    print(f'  next generation: mean {sum(kf) / 4}; 1**** ratio '
          f'{sum(k1) / len(k1) / (sum(kf) / 4):.4f}')
    allsch = set()
    for s in POP:
        for mask in product([0, 1], repeat=L):
            allsch.add(''.join('*' if m else c for m, c in zip(mask, s)))
    print(f'  distinct schemata with an instance in the population: {len(allsch)} '
          f'(each string matches {2 ** L}; total {3 ** L} schemata)')


# ------------------------------------------------------------------ 3. cut sites

def cut_sites():
    fig, axes = new(7, 2.6, nrows=2)
    for ax, h in zip(axes, ['*10**', '1***0']):
        pos = [i for i, c in enumerate(h) if c != '*']
        for i, c in enumerate(h):
            fixed = c != '*'
            ax.add_patch(plt.Rectangle((i * 1.2, 0), 1.0, 1.0,
                                       facecolor=C.series[0] if fixed else C.surface2,
                                       edgecolor=C.muted, lw=1))
            ax.text(i * 1.2 + 0.5, 0.5, c, ha='center', va='center', fontsize=14,
                    color='white' if fixed else C.text)
        inside = 0
        for k in range(1, L):
            x = k * 1.2 - 0.1
            dis = pos[0] < k <= pos[-1]
            inside += dis
            ax.plot([x, x], [-0.25, 1.25], color=C.series[1] if dis else C.muted,
                    lw=2.5 if dis else 1, ls='-' if dis else ':')
            ax.text(x, -0.35, str(k), ha='center', va='top', fontsize=11,
                    color=C.series[1] if dis else C.muted)
        ax.text(6.4, 0.5, f'{h}:  o = {order(h)}, δ = {dlen(h)}\n'
                f'{inside} of {L - 1} cut sites inside', va='center', fontsize=11, color=C.text)
        ax.set_xlim(-0.2, 11.2)
        ax.set_ylim(-0.9, 1.4)
        ax.set_aspect('equal')
        ax.axis('off')
    fig.tight_layout()
    png(fig, 'cut-sites.svg')
    save(fig, SLUG, 'cut-sites.svg')


# ------------------------------------------------------------------ 4. a run

def schema_run():
    rows = sc.run(0)
    print('\n4. Run 0 of schema_check.py')
    fig, axes = new(7, 3.6, ncols=2, sharey=False)
    for ax, name, title in zip(axes, ('H1', 'H4'), ('(a) H1 = 1***...***', '(b) H4 = 1***...**1')):
        rs = [r for r in rows if r[0] == name]
        t = np.array([r[1] for r in rs])
        b = np.array([r[4] for r in rs])
        mc = np.array([r[5] for r in rs])
        real = np.array([r[7] for r in rs])
        ax.plot(t, mc, color=C.series[0], marker='o', markersize=4, lw=1.6)
        ax.plot(t, b, color=C.series[1], ls='--', lw=1.6)
        ax.plot(t, real, color=C.series[2], ls='none', marker='x', markersize=6, mew=1.6)
        ax.set_title(title, loc='left', fontsize=11)
        ax.set_xlabel('generation t')
        ax.set_ylim(0, 41)
        below = int((real < b).sum())
        print(f'  {name}: realized below bound in {below} of {len(rs)} generations')
        dev = real - mc
        gain = np.array([r[2] * (r[3] - 1) for r in rs])
        print(f'    ranges: m {min(r[2] for r in rs)}-{max(r[2] for r in rs)}, ratio '
              f'{min(r[3] for r in rs):.3f}-{max(r[3] for r in rs):.3f}, bound {b.min():.2f}-{b.max():.2f}, '
              f'E {mc.min():.2f}-{mc.max():.2f}, realized {real.min()}-{real.max()}')
        print(f'    |realized - E| >= 4 in {int((abs(dev) >= 4).sum())} generations, max {abs(dev).max():.2f}; '
              f'selection gain m (ratio - 1): {gain.min():.2f}-{gain.max():.2f}, '
              f'below 1.3 in {int((gain < 1.3).sum())}')
        if name == 'H1':
            for r in rs[:12] + rs[-3:]:
                print(f'    t={r[1]:2d} m={r[2]:2d} ratio={r[3]:.3f} bound={r[4]:6.2f} '
                      f'E={r[5]:6.2f} realized={r[7]}')
        else:
            for r in rs[:3]:
                print(f'    t={r[1]:2d} m={r[2]:2d} ratio={r[3]:.3f} bound={r[4]:6.2f} '
                      f'E={r[5]:6.2f} realized={r[7]}')
    axes[0].set_ylabel('instances in generation t + 1')
    axes[1].text(29, 33, 'expected\n(Monte Carlo)', color=C.series[0], ha='right', fontsize=11)
    axes[1].text(29, 5.5, 'bound', color=C.series[1], ha='right', fontsize=11)
    axes[0].text(1, 3, '× realized in the run', color=C.series[2], fontsize=11)
    fig.tight_layout()
    png(fig, 'schema-run.svg')
    save(fig, SLUG, 'schema-run.svg')


if __name__ == '__main__':
    cube()
    worked()
    cut_sites()
    schema_run()
