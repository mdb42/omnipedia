"""Figures for /wiki/what-is-evolutionary-computation.

Data come from tools/experiments/evolution/onemax_loop.py (the hand trace, seed 4, and the
30 seeded runs on 50-bit OneMax, seeds 1000 to 1029).

    python tools/figures/what-is-evolutionary-computation.py [png_dir]
"""
import random
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import onemax_loop as ol  # noqa: E402

SLUG = 'what-is-evolutionary-computation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


# ---------------------------------------------------------------------------
def box(ax, x, y, w, h, text, ec, fs=11):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.12',
                                fc=C.surface2, ec=ec, lw=1.6))
    ax.text(x, y, text, ha='center', va='center', fontsize=fs, color=C.text)


def arrow(ax, a, b, color=C.muted, rad=0.0, label=None, lpos=None):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle='-|>', mutation_scale=14, color=color, lw=1.4,
                                 connectionstyle=f'arc3,rad={rad}', shrinkA=2, shrinkB=2))
    if label:
        ax.text(*lpos, label, ha='center', va='center', fontsize=10, color=C.muted)


def fig_loop():
    fig, ax = new(7, 4.6)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.6)
    ax.axis('off')
    sel, var = C.series[0], C.series[1]
    box(ax, 1.4, 5.7, 2.2, 0.75, 'Initialize\nat random', C.muted)
    box(ax, 1.4, 3.9, 2.2, 0.75, 'Evaluate', C.muted)
    box(ax, 5.0, 3.9, 2.6, 0.95, 'Population\n(μ individuals)', C.accent)
    box(ax, 8.5, 5.4, 2.3, 0.75, 'Select parents', sel)
    box(ax, 8.5, 3.4, 2.3, 0.75, 'Recombine', var)
    box(ax, 8.5, 1.4, 2.3, 0.75, 'Mutate', var)
    box(ax, 5.0, 1.4, 2.3, 0.75, 'Evaluate\noffspring', C.muted)
    box(ax, 1.4, 1.4, 2.4, 0.75, 'Select survivors', sel)
    arrow(ax, (1.4, 5.3), (1.4, 4.3))
    arrow(ax, (2.5, 3.9), (3.7, 3.9))
    arrow(ax, (6.3, 4.25), (7.35, 5.3))
    arrow(ax, (8.5, 5.0), (8.5, 3.8), label='parents', lpos=(9.35, 4.4))
    arrow(ax, (8.5, 3.0), (8.5, 1.8))
    arrow(ax, (7.35, 1.4), (6.15, 1.4), label='λ offspring', lpos=(6.75, 1.95))
    arrow(ax, (3.85, 1.4), (2.6, 1.4))
    arrow(ax, (1.4, 1.8), (3.75, 3.55), rad=-0.25, label='next generation', lpos=(1.85, 2.75))
    # the parents also go to survivor selection in (mu + lambda)
    arrow(ax, (4.6, 3.4), (2.0, 1.8), color=C.muted, rad=0.0)
    ax.text(3.45, 2.15, 'parents too,\nif (μ + λ)', fontsize=9.5, color=C.muted, ha='center', va='center')
    # stop
    ax.text(4.75, 5.5, 'stop when the optimum is found,\nthe budget is spent,\nor progress stalls',
            ha='center', va='center', fontsize=9.5, color=C.muted)
    arrow(ax, (5.0, 4.4), (5.0, 4.85), color=C.muted)
    # legend for colours (also named in text)
    ax.text(8.5, 6.35, 'selection (blue outline)', color=sel, ha='center', fontsize=10)
    ax.text(8.5, 0.55, 'variation (orange outline)', color=var, ha='center', fontsize=10)
    out(fig, 'loop.svg')


# ---------------------------------------------------------------------------
def trace_populations():
    """Re-run the trace silently and collect the population after each generation."""
    rng = random.Random(4)
    L, mu = 8, 4
    pop = [[rng.randint(0, 1) for _ in range(L)] for _ in range(mu)]
    fits = [sum(x) for x in pop]
    gens = [list(pop)]
    for g in range(1, 7):
        children = []
        while len(children) < mu:
            i, _ = ol.tournament(pop, fits, rng)
            j, _ = ol.tournament(pop, fits, rng)
            c1, c2, _ = ol.one_point(pop[i], pop[j], rng)
            children += [ol.mutate(c1, 1 / L, rng)[0], ol.mutate(c2, 1 / L, rng)[0]]
        pool = pop + children
        pf = [sum(x) for x in pool]
        order = sorted(range(len(pool)), key=lambda k: -pf[k])[:mu]
        pop = [pool[k] for k in order]
        fits = [pf[k] for k in order]
        gens.append(list(pop))
        if max(fits) == L:
            break
    return gens


def fig_trace():
    gens = trace_populations()
    fig, axes = plt.subplots(1, len(gens), figsize=(7, 2.6))
    for g, (ax, pop) in enumerate(zip(axes, gens)):
        ax.set_xlim(-0.5, 7.5)
        ax.set_ylim(3.7, -0.9)
        ax.axis('off')
        for r, x in enumerate(pop):
            for b, v in enumerate(x):
                ax.add_patch(plt.Rectangle((b - 0.45, r - 0.42), 0.9, 0.84,
                                           fc=C.series[0] if v else C.surface2, ec=C.grid, lw=0.6))
                ax.text(b, r, str(v), ha='center', va='center', fontsize=8,
                        color=C.bg if v else C.muted)
            ax.text(7.9, r, str(sum(x)), ha='left', va='center', fontsize=10, color=C.text)
        ax.set_title(f'gen {g}', fontsize=11, pad=2)
        ones = np.array(pop).sum(0)
        for b, n in enumerate(ones):
            if n == 0:
                ax.text(b, 3.55, '×', ha='center', va='center', fontsize=10, color=C.series[1])
    fig.subplots_adjust(wspace=0.35, left=0.01, right=0.97)
    out(fig, 'trace-populations.svg')


# ---------------------------------------------------------------------------
def fig_cost(L=50, runs=30, budget=1500):
    methods = [('random search', ol.random_search, '-.'), ('(1+1) EA', ol.one_plus_one, '-'),
               ('population EA', ol.population_ea, '--'), ('bit-by-bit', ol.bitwise, ':')]
    fig, ax = new(7, 4.0)
    ev = np.arange(1, budget + 1)
    idx = np.unique(np.round(np.logspace(0, np.log10(budget), 160)).astype(int)) - 1
    for k, (name, fn, ls) in enumerate(methods):
        curves = []
        for s in range(runs):
            h = []
            fn(L, random.Random(1000 + s), budget, hist=h)
            h = h[:budget] + [h[-1]] * (budget - len(h))
            curves.append(h)
        A = np.array(curves, dtype=float)
        q1, med, q3 = np.percentile(A, [25, 50, 75], axis=0)
        print(f'{name}: median best after ' + ', '.join(f'{m}: {med[m - 1]:g}' for m in (20, 100, 200, 400, 1000, 1500)))
        col = C.series[k]
        ax.fill_between(ev[idx], q1[idx], q3[idx], color=col, alpha=0.18, lw=0, step='post')
        ax.step(ev[idx], med[idx], where='post', color=col, ls=ls, lw=2.2)
        ax.plot([], [], color=col, ls=ls, lw=2, label=name)
    ax.legend(loc='lower right', fontsize=10.5, handlelength=3)
    ax.set_xscale('log')
    ax.set_xlim(1, budget)
    ax.set_ylim(22, 52.5)
    ax.set_xlabel('fitness evaluations (log scale)')
    ax.set_ylabel('best fitness so far (of 50)')
    out(fig, 'cost-curves.svg')


if __name__ == '__main__':
    fig_loop()
    fig_trace()
    fig_cost()
