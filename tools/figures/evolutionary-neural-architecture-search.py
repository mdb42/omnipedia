"""Figures for /wiki/evolutionary-neural-architecture-search.

    nasbench-cells.svg   the NAS-Bench-101 cells with the best mean validation and the best mean
                         test accuracy
    cell-mutation.svg    one mutation of a random cell, as the experiment's mutate() makes it
    regret-curves.svg    test regret of the best-so-far pick against queries, RS, RE and NRE,
                         noisy and mean-of-3 evaluation, median and interquartile range of 30 runs
    population-luck.svg  mean luck of the population and age of its oldest member, RE and NRE

Data: tools/experiments/evolution/aging_evolution_traces.py, which needs the NAS-Bench-101 file
(see aging_evolution.py for the download).
Run: python tools/figures/evolutionary-neural-architecture-search.py PATH/nasbench_only108.tfrecord
Set WIKIFIG_PREVIEW to a folder to also write PNG previews there.
"""
import os
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
from netdiagram import blank, box  # noqa: E402
from matplotlib.patches import FancyArrowPatch  # noqa: E402
import aging_evolution as ae  # noqa: E402
import aging_evolution_traces as tr  # noqa: E402

SLUG = 'evolutionary-neural-architecture-search'
PREVIEW = os.environ.get('WIKIFIG_PREVIEW')
SHORT = {'input': 'input', 'output': 'output', 'conv3x3-bn-relu': '3×3\nconv',
         'conv1x1-bn-relu': '1×1\nconv', 'maxpool3x3': '3×3\npool'}
OP_COL = {'conv3x3-bn-relu': C.series[0], 'conv1x1-bn-relu': C.series[2], 'maxpool3x3': C.series[3],
          'input': C.muted, 'output': C.series[1]}


def out(fig, name):
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight')
    save(fig, SLUG, name)


def draw_cell(ax, matrix, ops, title, pruned=(), new_edges=(), changed_ops=(), removed_edges=()):
    n = len(ops)
    xs = {i: i * 1.25 for i in range(n)}
    edges = [(i, j) for i in range(n) for j in range(n) if matrix[i][j]] + list(removed_edges)
    for (i, j) in edges:
        span = j - i
        rad = -0.0 if span == 1 else -min(0.55, 0.12 + 0.09 * span)
        removed = (i, j) in removed_edges
        is_new = (i, j) in new_edges
        dead = i in pruned or j in pruned
        col = C.series[7] if removed else (C.series[3] if is_new else (C.muted if dead else C.text))
        a = FancyArrowPatch((xs[i], 0), (xs[j], 0), connectionstyle=f'arc3,rad={rad}',
                            arrowstyle='-|>,head_length=5,head_width=3', mutation_scale=1, shrinkA=17, shrinkB=17,
                            color=col, lw=2.0 if is_new else 1.3,
                            linestyle=(0, (3, 3)) if (removed or dead) else '-', zorder=1)
        ax.add_patch(a)
    for i, op in enumerate(ops):
        dead = i in pruned
        box(ax, xs[i] - 0.48, -0.38, 0.96, 0.76, SHORT[op], edge_color=OP_COL[op], fs=9,
            fill=C.surface if not dead else C.bg, ls='--' if dead else '-',
            lw=2.4 if i in changed_ops else 1.4, text_color=C.muted if dead else C.text)
        if i in changed_ops:
            ax.text(xs[i], -0.62, 'changed', ha='center', fontsize=8.5, color=C.series[3])
    ax.set_xlim(-0.7, xs[n - 1] + 0.7)
    ax.set_ylim(-0.8, 2.0)
    ax.set_title(title, fontsize=10.5, loc='left')


def nasbench_cells(cells, hashes, val, test):
    mean_test, mean_val = test.mean(axis=1), val.mean(axis=1)
    top_v = hashes[int(mean_val.argmax())]
    top_t = hashes[int(mean_test.argmax())]
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.8))
    for ax, h, lab in ((axes[0], top_v, 'best mean validation accuracy'),
                       (axes[1], top_t, 'best mean test accuracy')):
        blank(ax)
        i = hashes.index(h)
        c = cells[h]
        draw_cell(ax, c['matrix'], c['ops'],
                  f'{lab}: validation {100 * mean_val[i]:.2f}%, test {100 * mean_test[i]:.2f}%')
    out(fig, 'nasbench-cells.svg')


def bits_to_matrix(bits):
    m = [[0] * ae.V for _ in range(ae.V)]
    for b, (i, j) in zip(bits, ae.EDGES):
        m[i][j] = int(b)
    return m


def pruned_vertices(m):
    V = len(m)
    fwd, stack = {0}, [0]
    while stack:
        t = stack.pop()
        for v in range(V):
            if m[t][v] and v not in fwd:
                fwd.add(v)
                stack.append(v)
    back, stack = {V - 1}, [V - 1]
    while stack:
        t = stack.pop()
        for v in range(V):
            if m[v][t] and v not in back:
                back.add(v)
                stack.append(v)
    return [v for v in range(V) if v not in (fwd & back)]


def cell_mutation(hashes, val):
    parent = ae.random_cell(random.Random(7))
    child = ae.mutate(parent, random.Random(8))
    mp, mc = bits_to_matrix(parent[0]), bits_to_matrix(child[0])
    ops_p = ['input'] + [ae.OPS[o] for o in parent[1]] + ['output']
    ops_c = ['input'] + [ae.OPS[o] for o in child[1]] + ['output']
    added = [(i, j) for (i, j) in ae.EDGES if mc[i][j] and not mp[i][j]]
    removed = [(i, j) for (i, j) in ae.EDGES if mp[i][j] and not mc[i][j]]
    changed = [k for k in range(1, ae.V - 1) if ops_p[k] != ops_c[k]]
    mean_val = val.mean(axis=1)
    vp = mean_val[hashes.index(ae.cell_hash(*parent))]
    vc = mean_val[hashes.index(ae.cell_hash(*child))]
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 4.8))
    blank(axes[0])
    blank(axes[1])
    draw_cell(axes[0], mp, ops_p, f'parent (mean validation {100 * vp:.2f}%); dashed vertices are pruned',
              pruned=pruned_vertices(mp))
    draw_cell(axes[1], mc, ops_c, f'child (mean validation {100 * vc:.2f}%): yellow edges added, '
              f'red dashed removed', pruned=pruned_vertices(mc), new_edges=added, changed_ops=changed,
              removed_edges=removed)
    print('mutation: added', added, 'removed', removed, 'changed ops at', changed,
          'pruned parent', pruned_vertices(mp), 'pruned child', pruned_vertices(mc))
    out(fig, 'cell-mutation.svg')


def regret_curves(cv):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.6), sharey=True)
    q = np.arange(1, ae.BUDGET + 1)
    styles = {'RS': (C.series[2], ':', 'random search'), 'RE': (C.series[0], '-', 'aging (RE)'),
              'NRE': (C.series[1], '--', 'non-aging (NRE)')}
    for ax, noisy, title in ((axes[0], True, 'noisy: one training run per query'),
                             (axes[1], False, 'mean of the three training runs')):
        for name, (col, ls, lab) in styles.items():
            arr = cv[(noisy, name)]
            med = np.median(arr, axis=0)
            ax.plot(q, med, color=col, ls=ls, label=lab, drawstyle='steps-post')
        ax.set_title(title, fontsize=10.5)
        ax.set_xlabel('queries')
        ax.set_xlim(0, ae.BUDGET)
        ax.axhline(0.083, color=C.muted, lw=0.9, ls=(0, (1, 2)))
    axes[1].text(1480, 0.025, 'floor 0.083', ha='right', fontsize=9, color=C.muted)
    axes[0].set_ylabel('test regret (percentage points)')
    axes[0].set_ylim(0, 1.3)
    axes[1].legend(loc='upper right', fontsize=9.5)
    out(fig, 'regret-curves.svg')


def population_luck(lk):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    cyc = np.arange(1, ae.BUDGET - ae.P + 1)[::5]
    styles = {'RE': (C.series[0], '-', 'aging (RE)'), 'NRE': (C.series[1], '--', 'non-aging (NRE)')}
    for name, (col, ls, lab) in styles.items():
        for ax, key in ((axes[0], 'mean_luck'), (axes[1], 'oldest')):
            arr = lk[name][key][:, ::5]
            med = np.median(arr, axis=0)
            lo, hi = np.percentile(arr, [25, 75], axis=0)
            ax.fill_between(cyc, lo, hi, color=col, alpha=0.15, lw=0)
            ax.plot(cyc, med, color=col, ls=ls, label=lab)
    axes[0].axhline(0, color=C.muted, lw=0.8)
    axes[0].set_ylabel('mean luck of the population\n(percentage points)')
    axes[0].set_xlabel('cycle')
    axes[0].legend(loc='upper left', fontsize=9.5)
    axes[1].set_ylabel('age of the oldest member (cycles)')
    axes[1].set_xlabel('cycle')
    for ax in axes:
        ax.set_xlim(0, ae.BUDGET - ae.P)
    fig.tight_layout()
    out(fig, 'population-luck.svg')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    cv, lk, cells = tr.main(sys.argv[1])
    hashes, val, test = ae.load_table(sys.argv[1])
    nasbench_cells(cells, hashes, val, test)
    cell_mutation(hashes, val)
    regret_curves(cv)
    population_luck(lk)
