"""Figures for the article bloat-in-genetic-programming.

Data: tools/experiments/evolution/data/gp_curves.json, written by
tools/experiments/evolution/gp_curves.py (the runs of bloat.py and symbolic_regression.py,
recorded per generation).

  size-growth.svg       mean program size per generation (log scale) and best error, median
                        and interquartile band over 30 runs, for no limit, depth 17,
                        parsimony c = 0.01 and Tarpeian p = 0.3
  intron-tree.svg       seed 9's exact quartic program (27 nodes), with the nodes that can be
                        deleted without changing its output marked
  neutral-crossover.svg share of 200 test crossovers per generation whose child has the same
                        error as its first parent, every no-limit run, with the median

Run: python tools/figures/bloat-in-genetic-programming.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import gp  # noqa: E402
import gptreefig as gt  # noqa: E402
import symbolic_regression as sr  # noqa: E402

SLUG = 'bloat-in-genetic-programming'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = json.load(open(HERE.parent / 'experiments' / 'evolution' / 'data' / 'gp_curves.json'))


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def size_growth():
    conds = [('no limit', 'no limit', '-'), ('depth 17', 'depth 17', '--'),
             ('parsimony c=0.01', 'parsimony 0.01', '-.'), ('Tarpeian p=0.3', 'Tarpeian 0.3', ':')]
    gens = np.arange(51)
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.8))
    for k, (key, lab, ls) in enumerate(conds):
        runs = DATA['bloat'][key]
        ms = np.array([r['mean_size'] for r in runs])
        be = np.array([[np.inf if e is None else e for e in r['best_error']] for r in runs])
        for ax, arr in ((axes[0], ms), (axes[1], be)):
            q1, m, q3 = np.percentile(arr, [25, 50, 75], axis=0)
            if k in (0, 2):
                ax.fill_between(gens, q1, q3, color=C.series[k], alpha=0.15, lw=0)
            ax.plot(gens, m, color=C.series[k], ls=ls, lw=2)
        m = np.median(ms, axis=0)
        print(f'  {lab}: median mean size gen 50 {m[-1]:.1f}; best error gen 50 {np.median(be[:, -1]):.3f}')
        axes[0].text(51, m[-1], lab, color=C.series[k], fontsize=10, va='center')
    axes[0].set_yscale('log')
    axes[0].set_ylim(3, 1000)
    axes[0].set_xlim(0, 50)
    axes[0].set_xlabel('generation')
    axes[0].set_ylabel('mean program size (nodes)')
    axes[0].set_title('Mean size in the population', fontsize=11)
    axes[1].set_ylim(0, 2.5)
    axes[1].set_xlim(0, 50)
    axes[1].set_xlabel('generation')
    axes[1].set_ylabel('best error in the population')
    axes[1].set_title('Best error', fontsize=11)
    fig.tight_layout(w_pad=5.0)
    out(fig, 'size-growth.svg')


def intron_tree():
    prog = gp.parse(DATA['quartic'][9]['best'], sr.koza_pset())
    assert prog.size() == 27
    lay = gt.layout(prog)
    # removable: node 1 (+ ... 0) with its (- x x) 15-17; 3, 4 (rlog (exp .)); 6 (* . 1) with 10-14
    removable = {1, 15, 16, 17, 3, 4, 6, 10, 11, 12, 13, 14}
    for i in sorted(removable):
        print('  removable', i, lay[i]['label'])
    # check: deleting them gives a program with the same values
    simple = gp.parse('(+ (+ x (* x x)) (* (* x x) (+ x (* x x))))', sr.koza_pset())
    xs = np.linspace(-2, 2, 41)
    assert np.allclose(sr.evaluate_vec(prog, xs), sr.evaluate_vec(simple, xs))
    assert simple.size() == 27 - len(removable)

    def st(rec):
        if rec['index'] in removable:
            return {'face': C.surface2, 'edge': C.series[1], 'lw': 1.8, 'hatch': '///',
                    'ls': (0, (2, 1.5)), 'link': C.series[1], 'link_ls': (0, (2, 1.5))}
        return {'face': C.surface2, 'edge': C.series[0], 'lw': 1.6}
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    gt.frame(ax)
    gt.draw(ax, prog, dx=1.0, dy=1.0, r=0.4, fontsize=10, style=st)
    w = gt.width(prog)
    ax.set_xlim(-0.6, w - 0.4)
    ax.set_ylim(-7.6, 0.6)
    ax.text(w - 0.5, -5.6, 'solid: needed\nhatched: removable', ha='right', va='top', fontsize=10,
            color=C.muted)
    ax.text(w - 0.5, -6.9, 'output: x⁴ + x³ + x² + x', ha='right', va='top', fontsize=10, color=C.text)
    out(fig, 'intron-tree.svg')


def neutral():
    runs = DATA['bloat']['no limit']
    gens = np.arange(51)
    arr = np.array([r['neutral'] for r in runs])
    fig, ax = new(7, 3.6)
    hi = arr[:, -1] > 0.5
    for r, h in zip(arr, hi):
        ax.plot(gens, r, color=C.series[1] if h else C.series[0], lw=0.9, alpha=0.55,
                ls='-' if h else '--')
    ax.plot(gens, np.median(arr, axis=0), color=C.text, lw=2.4)
    ax.text(51, np.median(arr[:, -1]), 'median', color=C.text, fontsize=10, va='center')
    ax.set_xlim(0, 50)
    ax.set_ylim(0, 1)
    ax.set_xlabel('generation')
    ax.set_ylabel('share of crossovers that\nleave the error unchanged')
    ax.text(2, 0.93, f'{hi.sum()} runs above 0.5 at generation 50 (solid)', color=C.series[1], fontsize=10)
    ax.text(2, 0.85, f'{(~hi).sum()} runs below (dashed)', color=C.series[0], fontsize=10)
    print('  runs above 0.5 at gen 50:', int(hi.sum()), 'seeds', [r['seed'] for r, h in zip(runs, hi) if h])
    print('  median gen 0 / gen 50:', np.median(arr[:, 0]), np.median(arr[:, -1]))
    copies = arr[:, 0] - np.array([r['neutral_new_code'][0] for r in runs])
    print('  gen 0, share of crossovers returning an exact copy: median', np.median(copies),
          '; as a share of the neutral ones: median', round(float(np.median(copies / arr[:, 0])), 3))
    print('  seed 27 at gen 50:', arr[27, -1], '; runs ever above 0.9:', int((arr > 0.9).any(axis=1).sum()))
    sizes = np.array([r['mean_size'][-1] for r in runs])
    print('  median mean size gen 50, high vs low:', np.median(sizes[hi]), np.median(sizes[~hi]))
    solved = np.array([any(r['solved']) for r in runs])
    print('  solved among high:', int((solved & hi).sum()), 'among low:', int((solved & ~hi).sum()))
    out(fig, 'neutral-crossover.svg')


if __name__ == '__main__':
    size_growth()
    intron_tree()
    neutral()
