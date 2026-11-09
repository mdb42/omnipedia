"""Figures and worked examples for the article genetic-algorithm-bin-packing.

Worked examples (printed):
  - first fit on an eight-item instance (capacity 10; weights 6, 5, 5, 4, 4, 3, 2, 1), traced
    item by item for the decreasing order (First Fit Decreasing) and for the increasing order,
    with the lower bound L1;
  - two-point crossover of two integer-encoded parents that describe the same optimal packing
    of those items under different bin labels.
Figures:
  first-fit.svg    the two first-fit packings of the eight-item instance
  packings.svg     the 25-item baseline instance: the best packing of the assignment GA (seed 0,
                   pop 20 x 50 generations) and the First Fit Decreasing packing
  convergence.svg  best bin count so far per generation, median and IQR over seeds 0..29:
                   the assignment GA and the permutation GA on the 100-item baseline instance
                   (pop 20 x 50), and the permutation GA on the 120-item triplet instance
                   (pop 50 x 200), with OPT and FFD marked
                   (tools/experiments/evolution/bin_packing.py)

Run: python tools/figures/genetic-algorithm-bin-packing.py [png_dir]
"""
import math
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402
import bin_packing as bp  # noqa: E402

SLUG = 'genetic-algorithm-bin-packing'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
sys.stdout.reconfigure(encoding='utf-8')

SMALL_W = [6, 5, 5, 4, 4, 3, 2, 1]
SMALL_NAMES = 'ABCDEFGH'
CAP = 10


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def ff_trace(order, w, cap):
    """First fit, returning the bins (lists of items) and a log of each placement."""
    bins, loads, log = [], [], []
    for i in order:
        for b, load in enumerate(loads):
            if load + w[i] <= cap + 1e-9:
                bins[b].append(i)
                loads[b] += w[i]
                log.append((i, b, [round(x, 2) for x in loads], 'fits'))
                break
        else:
            bins.append([i])
            loads.append(w[i])
            log.append((i, len(bins) - 1, [round(x, 2) for x in loads], 'new bin'))
    return bins, log


def worked_examples():
    w = SMALL_W
    print(f'Eight items {dict(zip(SMALL_NAMES, w))}, capacity {CAP}: total {sum(w)}, '
          f'L1 = ceil({sum(w)}/{CAP}) = {math.ceil(sum(w) / CAP)}')
    for name, order in (('decreasing (FFD)', list(range(8))), ('increasing', list(range(7, -1, -1)))):
        bins, log = ff_trace(order, w, CAP)
        print(f'  first fit, {name} order {"".join(SMALL_NAMES[i] for i in order)}: {len(bins)} bins')
        for i, b, loads, what in log:
            print(f'    {SMALL_NAMES[i]} ({w[i]}): bin {b + 1} ({what}); loads {loads}')
    # integer encoding: gene i = label of item i's bin
    p1 = [0, 1, 1, 0, 2, 2, 2, 2]
    p2 = [5, 0, 0, 5, 3, 3, 3, 3]
    a, b = 2, 5  # cut after positions 2 and 5: positions 3..5 swapped

    def describe(c):
        groups = {}
        for i, lab in enumerate(c):
            groups.setdefault(lab, []).append(i)
        parts = []
        for lab, items in groups.items():
            load = sum(w[i] for i in items)
            parts.append(f'{lab}:{{{"".join(SMALL_NAMES[i] for i in items)}}}={load}{"!" if load > CAP else ""}')
        over = sum(1 for items in groups.values() if sum(w[i] for i in items) > CAP)
        return f'{len(groups)} bins, {over} overfull: ' + ' '.join(parts)

    c1 = p1[:a] + p2[a:b] + p1[b:]
    c2 = p2[:a] + p1[a:b] + p2[b:]
    print('  integer encoding, two-point crossover after positions 2 and 5')
    for name, c in (('parent 1', p1), ('parent 2', p2), ('child 1', c1), ('child 2', c2)):
        print(f'    {name}: {c} -> {describe(c)}')


def draw_bins(ax, bins, w, cap, names=None, colors=None, title=None, label_min=0.0):
    for b, items in enumerate(bins):
        y = 0
        for k, i in enumerate(items):
            col = colors[i] if colors else C.series[k % 2 * 2]
            ax.add_patch(mpatches.Rectangle((b + 0.1, y), 0.8, w[i], facecolor=col,
                                            edgecolor=C.bg, linewidth=1.2))
            if names and w[i] >= label_min:
                ax.text(b + 0.5, y + w[i] / 2, f'{names[i]} {w[i]:g}', ha='center', va='center',
                        fontsize=10, color='white')
            y += w[i]
    ax.axhline(cap, color=C.text, lw=1, ls='--')
    ax.set_xlim(0, max(len(bins), 1))
    ax.set_ylim(0, cap * 1.08)
    ax.set_xticks([b + 0.5 for b in range(len(bins))])
    ax.set_xticklabels([str(b + 1) for b in range(len(bins))])
    ax.grid(False)
    if title:
        ax.set_title(title, loc='left', fontsize=11)


def first_fit_fig():
    w = SMALL_W
    colors = [C.series[k] for k in (0, 1, 2, 3, 4, 6, 5, 7)]
    fig, (a1, a2) = new(7, 3.6, ncols=2, gridspec_kw=dict(width_ratios=[3, 4]))
    bins, _ = ff_trace(list(range(8)), w, CAP)
    draw_bins(a1, bins, w, CAP, SMALL_NAMES, colors, f'decreasing order: {len(bins)} bins')
    bins, _ = ff_trace(list(range(7, -1, -1)), w, CAP)
    draw_bins(a2, bins, w, CAP, SMALL_NAMES, colors, f'increasing order: {len(bins)} bins')
    a1.set_ylabel('load (capacity 10, dashed)')
    a1.set_xlabel('bin')
    a2.set_xlabel('bin')
    fig.tight_layout()
    out(fig, 'first-fit.svg')


def packings_fig(instances):
    w = instances[('baseline', 25)]
    best, (f, g) = bp.assignment_ga(w, CAP, 20, 50, random.Random(0))
    groups = {}
    for i, lab in enumerate(best):
        groups.setdefault(lab, []).append(i)
    ga_bins = sorted(groups.values(), key=lambda items: -sum(w[i] for i in items))
    order = sorted(range(len(w)), key=lambda i: -w[i])
    ffd_bins, _ = ff_trace(order, w, CAP)
    colors = [C.series[0] if w[i] >= 1 else C.series[2] for i in range(len(w))]
    fig, (a1, a2) = new(7, 3.8, ncols=2, gridspec_kw=dict(width_ratios=[f, len(ffd_bins) + 1.2]), sharey=True)
    draw_bins(a1, ga_bins, w, CAP, colors=colors,
              title=f'assignment GA, seed 0: {f} bins')
    draw_bins(a2, ffd_bins, w, CAP, colors=colors, title=f'FFD: {len(ffd_bins)} bins')
    a1.set_ylabel('load, kg (capacity 10, dashed)')
    a1.set_xlabel('bin (sorted by load)')
    a2.set_xlabel('bin')
    a1.tick_params(labelsize=9)
    fig.tight_layout()
    out(fig, 'packings.svg')
    loads = sorted((sum(w[i] for i in items) for items in ga_bins), reverse=True)
    print(f'25-item instance, assignment GA seed 0: {f} bins (g = {g}); loads {[round(x, 2) for x in loads]}; '
          f'median load {np.median(loads):.2f}; items per bin {sorted(len(b) for b in ga_bins)}')
    print(f'  FFD: {len(ffd_bins)} bins, loads {[round(sum(w[i] for i in b), 2) for b in ffd_bins]}')


def convergence_fig(instances):
    w = instances[('baseline', 100)]
    fig, (a1, a2) = new(7, 3.8, ncols=2)
    gens = np.arange(1, 51)
    for k, (name, fn, ls) in enumerate((('assignment GA', bp.assignment_ga, '-'),
                                        ('permutation GA', bp.permutation_ga, '--'))):
        runs = []
        for s in range(bp.RUNS):
            tr = []
            fn(w, CAP, 20, 50, random.Random(s), trace=tr)
            runs.append(tr)
        runs = np.array(runs)
        q1, med, q3 = np.percentile(runs, [25, 50, 75], axis=0)
        a1.fill_between(gens, q1, q3, color=C.series[k], alpha=0.2, linewidth=0, step='post')
        a1.plot(gens, med, color=C.series[k], ls=ls, drawstyle='steps-post')
        print(f'100 items, {name}: median best at generations 1, 10, 25, 50: '
              f'{med[0]:g}, {med[9]:g}, {med[24]:g}, {med[-1]:g}')
    a1.axhline(11, color=C.muted, lw=1, ls=':')
    a1.text(50, 14, 'permutation GA = optimum 11', ha='right', color=C.series[1], fontsize=10)
    a1.text(26, 47, 'assignment GA', color=C.series[0], fontsize=11)
    a1.set_ylim(0, 65)
    a1.set_xlim(1, 50)
    a1.set_xlabel('generation (20 evaluations each)')
    a1.set_ylabel('best bin count so far')
    a1.set_title('100 items, uniform weights', loc='left', fontsize=11)
    t = 40
    wt = bp.make_triplets(t, random.Random(5000 + t))
    gens2 = np.arange(1, 201)
    runs = []
    for s in range(bp.RUNS):
        tr = []
        bp.permutation_ga(wt, 1000, 50, 200, random.Random(s), trace=tr)
        runs.append(tr)
    runs = np.array(runs)
    q1, med, q3 = np.percentile(runs, [25, 50, 75], axis=0)
    a2.fill_between(gens2, q1, q3, color=C.series[1], alpha=0.25, linewidth=0, step='post')
    a2.plot(gens2, med, color=C.series[1], ls='--', drawstyle='steps-post')
    ffd = bp.ffd(wt, 1000)
    a2.axhline(ffd, color=C.series[3], lw=1.2, ls='-.')
    a2.axhline(t, color=C.muted, lw=1, ls=':')
    a2.text(200, ffd + 0.3, f'FFD {ffd}', ha='right', color=C.series[3], fontsize=10)
    a2.text(200, t + 0.3, f'optimum {t}', ha='right', color=C.muted, fontsize=10)
    a2.text(100, med[99] + 0.5, 'permutation GA', color=C.series[1], fontsize=11, ha='center')
    a2.set_xlim(1, 200)
    a2.set_ylim(t - 1, ffd + 1)
    a2.set_xlabel('generation (50 evaluations each)')
    a2.set_title('120 items, triplets', loc='left', fontsize=11)
    print(f'triplets 120: permutation GA median best at generations 1, 10, 50, 100, 200: '
          f'{med[0]:g}, {med[9]:g}, {med[49]:g}, {med[99]:g}, {med[-1]:g}; FFD {ffd}')
    fig.tight_layout()
    out(fig, 'convergence.svg')


if __name__ == '__main__':
    worked_examples()
    first_fit_fig()
    _, instances = bp.reproduce_submission(42)
    packings_fig(instances)
    convergence_fig(instances)
