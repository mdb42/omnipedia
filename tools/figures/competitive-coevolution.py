"""Figures for the article competitive-coevolution.

  sorting-networks.svg  left: the 4-input network of competitive_examples.py part 1 with
                        the input (3, 1, 4, 2) traced through every comparator; right: the
                        19-comparator 8-input network of competitive_coevolution.py (NET19),
                        drawn in its parallel layers
  relative-external.svg competitive_coevolution.py rerun (4 conditions x 30 seeds, all
                        cores, under a minute): per generation, the median over runs of the
                        population's mean score on its own tests, of its mean external
                        score, and of the best external score in the population

Run: python tools/figures/competitive-coevolution.py [png_dir]
"""
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import competitive_coevolution as cc  # noqa: E402
import competitive_examples as ce  # noqa: E402

SLUG = 'competitive-coevolution'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def layers(net):
    """Greedy grouping of comparators into layers of disjoint wires, preserving order."""
    out, last = [], {}
    for i, j in net:
        k = max(last.get(i, -1), last.get(j, -1)) + 1
        while len(out) <= k:
            out.append([])
        out[k].append((i, j))
        last[i] = last[j] = k
    return out


def draw_network(ax, net, n, trace=None, xstep=1.0):
    x = 0.6
    xs = []
    for (i, j) in net:
        xs.append(x)
        x += xstep
    width = x
    for w in range(n):
        ax.plot([0, width], [w, w], color=C.muted, lw=1.2, zorder=1)
    for (i, j), xc in zip(net, xs):
        ax.plot([xc, xc], [i, j], color=C.series[0], lw=2, zorder=2)
        ax.plot([xc, xc], [i, j], 'o', color=C.series[0], ms=6, zorder=3)
    if trace:
        for w in range(n):
            ax.text(-0.15, w, str(trace[0][w]), ha='right', va='center', fontsize=11, color=C.text)
        for k, xc in enumerate(xs):
            prev, cur = trace[k], trace[k + 1]
            i, j = net[k]
            swapped = prev != cur
            for w in (i, j):
                ax.text(xc + 0.42, w + 0.18, str(cur[w]), ha='center', va='bottom', fontsize=10,
                        color=C.series[1] if swapped else C.muted)
        for w in range(n):
            ax.text(width + 0.15, w, str(trace[-1][w]), ha='left', va='center', fontsize=11, color=C.text)
    ax.set_ylim(n - 0.4, -0.7)
    ax.set_xlim(-0.6, width + 0.6)
    ax.axis('off')
    return xs


def sorting_networks():
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.6, 3.4), gridspec_kw={'width_ratios': [1, 1.7]})
    tr = ce.apply(ce.NET4, (3, 1, 4, 2), trace=True)
    draw_network(a, ce.NET4, 4, trace=tr, xstep=1.0)
    for w in range(4):
        a.text(-0.95, w, f'wire {w}', ha='right', va='center', fontsize=9.5, color=C.muted)
    a.set_title('4 inputs, 5 comparators', fontsize=11)
    a.set_xlim(-2.4, 6.2)
    # NET19 drawn by layers
    L = layers(cc.NET19)
    order = [c for layer in L for c in layer]
    x = 0.5
    for w in range(8):
        b.plot([0, 0.5 + 1.0 * sum(len(l) for l in L) * 0.0 + len(L) * 1.6], [w, w], color=C.muted, lw=1.2, zorder=1)
    for k, layer in enumerate(L):
        for m, (i, j) in enumerate(layer):
            xc = x + m * 0.3
            b.plot([xc, xc], [i, j], color=C.series[0], lw=2, zorder=2)
            b.plot([xc, xc], [i, j], 'o', color=C.series[0], ms=5, zorder=3)
        x += 1.6
    b.set_ylim(7.5, -0.7)
    b.axis('off')
    b.set_title(f'8 inputs, {len(cc.NET19)} comparators in {len(L)} parallel layers', fontsize=11)
    print('NET19 layers:', [len(l) for l in L], 'same set as listed:', sorted(order) == sorted(cc.NET19))
    fig.tight_layout()
    out(fig, 'sorting-networks.svg')


def one(args):
    cond, seed = args
    return cond, seed, cc.run(cond, seed)


def relative_external():
    conds = ('fixed', 'random', 'coevolve', 'hall')
    with Pool(os.cpu_count()) as pool:
        res = pool.map(one, [(c, s) for c in conds for s in cc.SEEDS])
    logs = {c: np.array([r[2] for r in res if r[0] == c]) for c in conds}
    for c in conds:
        print(c, 'gen 500 medians: score %.3f external %.3f best %.3f' % tuple(
            np.median(logs[c][:, -1, k]) for k in (0, 1, 3)))
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.2), sharex=True, sharey=True)
    titles = {'fixed': 'fixed 16 tests', 'random': 'fresh random tests',
              'coevolve': 'coevolving parasites', 'hall': 'parasites + hall of fame'}
    g = np.arange(cc.GENS + 1)
    for ax, c in zip(axes.ravel(), conds):
        lg = logs[c]
        for k, (col, ls, lab) in enumerate(((C.series[1], '-', 'score on own tests'),
                                            (C.series[0], '--', 'mean external score'),
                                            (C.series[2], ':', 'best external score'))):
            idx = (0, 1, 3)[k]
            q1, m, q3 = np.percentile(lg[:, :, idx], [25, 50, 75], axis=0)
            sl = slice(None, None, 4)       # every 4th generation keeps the SVG small
            ax.fill_between(g[sl], q1[sl], q3[sl], color=col, alpha=0.13, lw=0)
            ax.plot(g[sl], m[sl], color=col, ls=ls, lw=1.8, label=lab)
        ax.set_title(titles[c], fontsize=11)
        ax.set_ylim(0.4, 1.02)
    for ax in axes[1]:
        ax.set_xlabel('generation')
    for ax in axes[:, 0]:
        ax.set_ylabel('fraction sorted')
    axes[0, 0].legend(fontsize=9, loc='lower right')
    fig.tight_layout()
    out(fig, 'relative-external.svg')


if __name__ == '__main__':
    sorting_networks()
    relative_external()
