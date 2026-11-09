"""Figures for the article gp-initialization-and-variation.

  init-shapes.svg         two full trees and three grow trees, all with depth limit 3, over
                          {+, -, *, %} and {x, R} (R uniform on [-1, 1), shown to 1 decimal),
                          drawn from random.Random(26)
  init-distributions.svg  depth and size histograms of the 10,000-tree populations of
                          tools/experiments/evolution/gp_init.py, Part 1 (same seeds, so the
                          same trees): full (limits 2..6), grow (limit 6), ramped
                          half-and-half (2..6)
  subtree-crossover.svg   the article's parents, the chosen subtrees, and the two children
  mutations.svg           P1 and the results of subtree, point, hoist and shrink mutation, as
                          in the article's table

Run: python tools/figures/gp-initialization-and-variation.py [png_dir]
"""
import random
import sys
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import gp  # noqa: E402
import gptreefig as gt  # noqa: E402

SLUG = 'gp-initialization-and-variation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
N = 10000


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def set_a():
    return gp.arithmetic_set(('x',), erc=(-1.0, 1.0))


def plain(rec):
    fn = bool(rec['children'])
    return {'face': C.surface2, 'edge': C.series[0] if fn else C.series[2], 'lw': 1.4,
            'ls': '-' if fn else (0, (2, 1.5))}


def init_shapes():
    ps = set_a()
    rng = random.Random(26)
    fulls = [gp.full(ps, 3, rng) for _ in range(2)]
    grows = [gp.grow(ps, 3, rng) for _ in range(3)]
    for t in fulls + grows:
        print('  ', 'size', t.size(), 'depth', t.depth(), gp.to_prefix(t, 2))
    fig = plt.figure(figsize=(7.4, 5.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 1], hspace=0.25)
    top = gs[0].subgridspec(1, 2, wspace=0.05)
    widths = [max(gt.width(t), 1) for t in grows]
    bot = gs[1].subgridspec(1, 3, width_ratios=[max(w, 3.0) for w in widths], wspace=0.05)
    for k, t in enumerate(fulls):
        ax = fig.add_subplot(top[k])
        gt.frame(ax)
        gt.draw(ax, t, dx=1, dy=1.15, r=0.36, fontsize=10, style=plain, digits=1)
        ax.set_xlim(-0.6, gt.width(t) - 0.4)
        ax.set_ylim(-3 * 1.15 - 0.5, 0.5)
        ax.set_title(f'full\nsize {t.size()}, depth 3', fontsize=10.5)
    for k, t in enumerate(grows):
        ax = fig.add_subplot(bot[k])
        gt.frame(ax)
        gt.draw(ax, t, dx=1, dy=1.15, r=0.36, fontsize=10, style=plain, digits=1)
        w = gt.width(t)
        pad = (max(w, 3.0) - w) / 2
        ax.set_xlim(-0.6 - pad, w - 0.4 + pad)
        ax.set_ylim(-3 * 1.15 - 0.5, 0.5)
        ax.set_title(f'grow\nsize {t.size()}, depth {t.depth()}', fontsize=10.5)
    out(fig, 'init-shapes.svg')


def init_distributions():
    a = set_a()
    rng = random.Random(1)
    full = [gp.full(a, 2 + i % 5, rng) for i in range(N)]
    rng = random.Random(1)
    grow = [gp.grow(a, 6, rng) for _ in range(N)]
    rng = random.Random(1)
    rhh = gp.ramped_half_and_half(a, N, rng, 2, 6)
    pops = [('full, limits 2 to 6', full), ('grow, limit 6', grow), ('ramped half-and-half', rhh)]
    bins = [(1, 1), (3, 3), (5, 7), (9, 15), (17, 31), (33, 63), (65, 127)]
    blabels = ['1', '3', '5–7', '9–15', '17–31', '33–63', '65–127']
    fig, axes = plt.subplots(2, 1, figsize=(7, 6.2))
    hatches = [None, '///', '..']
    w = 0.27
    for k, (name, trees) in enumerate(pops):
        dc = Counter(t.depth() for t in trees)
        sizes = [t.size() for t in trees]
        hd = [dc.get(d, 0) for d in range(7)]
        hs = [sum(lo <= s <= hi for s in sizes) for lo, hi in bins]
        print('  ', name, 'depths', hd, 'size bins', hs)
        for ax, h in ((axes[0], hd), (axes[1], hs)):
            xs = np.arange(len(h)) + (k - 1) * w
            ax.bar(xs, h, width=w, color=C.series[k] if hatches[k] is None else C.surface2,
                   edgecolor=C.series[k], hatch=hatches[k], lw=1.2, label=name)
    axes[0].set_xticks(range(7))
    axes[0].set_xlabel('tree depth')
    axes[1].set_xticks(range(7), blabels)
    axes[1].set_xlabel('tree size (nodes)')
    for ax in axes:
        ax.set_ylabel('trees (of 10,000)')
        ax.grid(axis='x', visible=False)
    axes[0].legend(loc='upper center', fontsize=10, ncol=3, bbox_to_anchor=(0.5, 1.2))
    fig.tight_layout(h_pad=1.5)
    out(fig, 'init-distributions.svg')


def subtree_crossover():
    ps = set_a()
    p1 = gp.parse('(+ (* x x) (- x 1))', ps)
    p2 = gp.parse('(* (+ x 0.5) (% x 2))', ps)
    c1 = gp.replace_at(p1, 4, gp.subtree_at(p2, 1))
    c2 = gp.replace_at(p2, 1, gp.subtree_at(p1, 4))
    print('  children', gp.to_prefix(c1), gp.to_prefix(c2))
    l1, l2 = gt.layout(p1), gt.layout(p2)
    s1, s2 = gt.subtree_indices(l1, 4), gt.subtree_indices(l2, 1)

    def st_from(sel, col, hatch=None):
        def f(rec):
            if rec['index'] in sel:
                return {'face': C.surface2, 'edge': col, 'lw': 2.6, 'hatch': hatch,
                        'link': col, 'link_lw': 2.4}
            return {'face': C.surface2, 'edge': C.muted, 'lw': 1.2}
        return f
    # in the children, the inserted subtree occupies the same preorder block
    lc1, lc2 = gt.layout(c1), gt.layout(c2)
    sc1, sc2 = gt.subtree_indices(lc1, 4), gt.subtree_indices(lc2, 1)
    fig, axes = plt.subplots(1, 4, figsize=(7.6, 2.9))
    items = [(p1, st_from(s1, C.series[0]), 'P1, point 4'),
             (p2, st_from(s2, C.series[1], '///'), 'P2, point 1'),
             (c1, st_from(sc1, C.series[1], '///'), 'child'),
             (c2, st_from(sc2, C.series[0]), 'complementary child')]
    for ax, (t, st, title) in zip(axes, items):
        gt.frame(ax)
        gt.draw(ax, t, dx=1, dy=1.2, r=0.36, fontsize=11, style=st)
        ax.set_xlim(-0.6, 3.6)
        ax.set_ylim(-2.4 - 0.55, 0.55)
        ax.set_title(title, fontsize=10.5)
    fig.tight_layout(w_pad=0.2)
    out(fig, 'subtree-crossover.svg')


def mutations():
    ps = set_a()
    p1 = gp.parse('(+ (* x x) (- x 1))', ps)
    sub = gp.replace_at(p1, 1, gp.parse('(% x (+ x x))', ps))
    pm = p1.copy()
    pm.children[0].prim = ps.by_name['%']
    hoist = gp.subtree_at(p1, 4).copy()
    shrink = gp.replace_at(p1, 1, gp.parse('x', ps))
    items = [(p1, {1, 2, 3}, None, 'parent\nP1', C.muted),
             (sub, {1, 2, 3, 4, 5}, '///', 'subtree\nmutation', C.series[1]),
             (pm, {1}, '///', 'point\nmutation', C.series[1]),
             (hoist, {0, 1, 2}, None, 'hoist\nmutation', C.series[0]),
             (shrink, {1}, '///', 'shrink\nmutation', C.series[1])]
    widths = [gt.width(t) for t, *_ in items]
    fig, axes = plt.subplots(1, 5, figsize=(7.8, 3.0),
                             gridspec_kw={'width_ratios': [max(w, 2.2) for w in widths]})
    for ax, (t, sel, hatch, title, col), w in zip(axes, items, widths):
        gt.frame(ax)

        def st(rec, sel=sel, hatch=hatch, col=col, title=title):
            if not title.startswith('parent') and rec['index'] in sel:
                return {'face': C.surface2, 'edge': col, 'lw': 2.4, 'hatch': hatch}
            if title.startswith('parent') and rec['index'] in sel:
                return {'face': C.surface2, 'edge': C.series[0], 'lw': 1.4}
            return {'face': C.surface2, 'edge': C.muted, 'lw': 1.2}
        gt.draw(ax, t, dx=1, dy=1.2, r=0.36, fontsize=11, style=st)
        pad = (max(w, 2.2) - w) / 2
        ax.set_xlim(-0.6 - pad, w - 0.4 + pad)
        ax.set_ylim(-3 * 1.2 - 0.55, 0.55)
        ax.set_title(title, fontsize=10)
        print('  ', title, gp.to_prefix(t))
    fig.tight_layout(w_pad=0.2)
    out(fig, 'mutations.svg')


if __name__ == '__main__':
    init_shapes()
    init_distributions()
    subtree_crossover()
    mutations()
