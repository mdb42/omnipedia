"""Figures for the article program-trees-in-genetic-programming.

  expression-tree.svg  (+ (* x x) (+ x 1)) drawn twice: with each node's preorder index and
                       depth, and with the value each node returns at x = 2 and the order in
                       which the recursive interpreter finishes the nodes
  fitness-cases.svg    the four programs of the fitness-case table against x^2 + x + 1 on
                       [-1, 1], with the five fitness cases and the absolute errors drawn as
                       vertical segments

The numbers match tools/experiments/evolution/gp_trees.py (Parts 1, 2 and 8).

Run: python tools/figures/program-trees-in-genetic-programming.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import gp  # noqa: E402
import gptreefig as gt  # noqa: E402

SLUG = 'program-trees-in-genetic-programming'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
PS = gp.arithmetic_set(('x',))


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def expression_tree():
    t = gp.parse('(+ (* x x) (+ x 1))', PS)
    ns = gp.nodes(t)
    values = [gp.evaluate(n, {'x': 2.0}) for n in ns]
    # finishing order of the recursive interpreter (postorder)
    post = []

    def walk(i):
        lay_children = children[i]
        for c in lay_children:
            walk(c)
        post.append(i)
    lay = gt.layout(t)
    children = [r['children'] for r in lay]
    walk(0)
    finish = {i: k + 1 for k, i in enumerate(post)}
    print('values at x = 2 in preorder:', values, '; finishing order:', post)

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.5))
    for ax in axes:
        gt.frame(ax)
    ax = axes[0]
    for d in range(3):
        ax.axhline(-d * 1.2, color=C.grid, lw=0.8, zorder=0)
        ax.text(-1.05, -d * 1.2, f'depth {d}', ha='left', va='center', fontsize=10, color=C.muted)
    gt.draw(ax, t, x0=0.4, y0=0, dx=1.0, dy=1.2,
            style=lambda r: {'face': C.surface2, 'edge': C.series[0] if r['children'] else C.series[2],
                             'lw': 1.6, 'ls': '-' if r['children'] else (0, (2, 1.5))},
            annotate=lambda r: f"[{r['index']}]", ann_offset=(0.0, 0.5),
            ann_kw=dict(ha='center', va='bottom', fontsize=10))
    ax.set_xlim(-1.1, 4.0)
    ax.set_ylim(-3.0, 0.95)
    ax.set_title('Structure: preorder index [i] and depth', fontsize=11)
    ax.text(1.9, -2.85, 'solid: function     dashed: terminal', ha='center', va='center',
            fontsize=10, color=C.muted)

    ax = axes[1]
    gt.draw(ax, t, x0=0.0, y0=0, dx=1.0, dy=1.2,
            style=lambda r: {'face': C.surface2, 'edge': C.series[0] if r['children'] else C.series[2],
                             'lw': 1.6, 'ls': '-' if r['children'] else (0, (2, 1.5))},
            annotate=lambda r: f"= {values[r['index']]:g}", ann_offset=(0.0, -0.42),
            ann_kw=dict(ha='center', va='top', fontsize=10, color=C.series[3]))
    for r in gt.layout(t):
        ax.text(r['x'] * 1.0 - 0.36, -r['depth'] * 1.2 + 0.36, str(finish[r['index']]),
                ha='center', va='center', fontsize=9, color=C.text,
                bbox=dict(boxstyle='circle,pad=0.18', fc=C.surface, ec=C.accent, lw=0.8))
    ax.set_xlim(-0.8, 3.6)
    ax.set_ylim(-3.0, 0.95)
    ax.set_title('Evaluation at x = 2: value and finishing order', fontsize=11)
    fig.tight_layout(w_pad=1.0)
    out(fig, 'expression-tree.svg')


def fitness_cases():
    programs = ['(+ x 1)', '(* x (+ x 1))', '(+ (* x x) 1)', '(+ (% x x) (* x (+ x 1)))']
    cases = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])
    target = lambda x: x ** 2 + x + 1
    xs = np.linspace(-1.1, 1.1, 221)
    fig, axes = plt.subplots(2, 2, figsize=(7, 5.2), sharex=True, sharey=True)
    for ax, text in zip(axes.flat, programs):
        t = gp.parse(text, PS)
        f = gp.compile_tree(t)
        yp = np.array([f(float(v)) for v in xs])
        yc = np.array([f(float(v)) for v in cases])
        err = float(np.sum(np.abs(yc - target(cases))))
        ax.plot(xs, target(xs), color=C.muted, lw=1.6, ls='--')
        ax.plot(xs, yp, color=C.series[0], lw=2)
        for xc, a, b in zip(cases, yc, target(cases)):
            ax.plot([xc, xc], [a, b], color=C.series[1], lw=2.2, solid_capstyle='butt')
        ax.plot(cases, target(cases), 'o', color=C.text, ms=5, zorder=4)
        ax.plot(cases, yc, 's', color=C.series[0], ms=5, zorder=4)
        ax.set_title(f'{text}\nerror {err:.2f}', fontsize=10.5)
        ax.set_ylim(-0.7, 3.4)
        print(text, 'error', round(err, 4))
    for ax in axes[1]:
        ax.set_xlabel('x')
    axes[0][0].text(-1.05, 3.05, 'target (dashed)', fontsize=10, color=C.muted)
    fig.tight_layout(h_pad=1.2)
    out(fig, 'fitness-cases.svg')


if __name__ == '__main__':
    expression_tree()
    fitness_cases()
