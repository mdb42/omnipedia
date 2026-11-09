"""Figures for /wiki/fixed-topology-neuroevolution.

    genome-to-network.svg   the 2-2-1 XOR network with each of its nine weights labelled by its
                            position in the genome, and the genome as a strip grouped by unit
    conventions-surfaces.svg  output of A, of its permuted copy B, and of the two children of a
                            cut after gene 3, over the unit square of inputs
    evaluations-ecdf.svg    share of the 30 runs solved against evaluations, for the GA with
                            crossover, the GA with mutation only, and random search

Network, fitness and experiments come from tools/experiments/evolution/weight_evolution.py.
Run: python tools/figures/fixed-topology-neuroevolution.py   (about a minute)
Set WIKIFIG_PREVIEW to a folder to also write PNG previews there.
"""
import os
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[0] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
from netdiagram import blank, node, edge, box  # noqa: E402
import weight_evolution as we  # noqa: E402

SLUG = 'fixed-topology-neuroevolution'
PREVIEW = os.environ.get('WIKIFIG_PREVIEW')


def out(fig, name):
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


A = np.array([4.0, 4.0, -2.0, -3.0, -3.0, 5.0, 4.0, 6.0, -8.0])
B = we.permute(A)


def genome_to_network():
    fig, ax = new(7, 4.6)
    blank(ax, (-0.3, 10.3), (-2.9, 4.4))
    pos = {'x1': (1, 3.2), 'x2': (1, 0.8), 'h1': (4.6, 3.2), 'h2': (4.6, 0.8), 'y': (8.2, 2.0)}
    unit_col = {'h1': C.series[0], 'h2': C.series[2], 'y': C.series[1]}
    # edges with genome labels
    edge(ax, pos['x1'], pos['h1'], unit_col['h1'], label='$a_1$ [1]', label_pos=0.5, label_offset=(0, 0.22))
    edge(ax, pos['x2'], pos['h1'], unit_col['h1'], label='$b_1$ [2]', label_pos=0.28, label_offset=(-0.15, 0.1))
    edge(ax, pos['x1'], pos['h2'], unit_col['h2'], label='$a_2$ [4]', label_pos=0.28, label_offset=(-0.15, -0.1))
    edge(ax, pos['x2'], pos['h2'], unit_col['h2'], label='$b_2$ [5]', label_pos=0.5, label_offset=(0, -0.22))
    edge(ax, pos['h1'], pos['y'], unit_col['y'], label='$v_1$ [7]', label_offset=(0, 0.25))
    edge(ax, pos['h2'], pos['y'], unit_col['y'], label='$v_2$ [8]', label_offset=(0, -0.25))
    node(ax, *pos['x1'], '$x_1$', 'input')
    node(ax, *pos['x2'], '$x_2$', 'input')
    node(ax, *pos['h1'], '$h_1$', C.series[0])
    node(ax, *pos['h2'], '$h_2$', C.series[2])
    node(ax, *pos['y'], '$y$', 'output')
    ax.text(4.6, 3.75, 'bias $c_1$ [3]', ha='center', fontsize=10, color=C.text)
    ax.text(4.6, 0.12, 'bias $c_2$ [6]', ha='center', fontsize=10, color=C.text)
    ax.text(8.2, 2.62, 'bias $d$ [9]', ha='center', fontsize=10, color=C.text)
    # genome strip
    names = ['$a_1$', '$b_1$', '$c_1$', '$a_2$', '$b_2$', '$c_2$', '$v_1$', '$v_2$', '$d$']
    cols = [C.series[0]] * 3 + [C.series[2]] * 3 + [C.series[1]] * 3
    x0, w = 0.45, 1.0
    for i, (nm, col) in enumerate(zip(names, cols)):
        box(ax, x0 + i * w + 0.05, -1.55, w - 0.1, 0.62, '', edge_color=col, pad=0.0)
        ax.text(x0 + i * w + w / 2, -1.24, nm, ha='center', va='center', fontsize=11)
        ax.text(x0 + i * w + w / 2, -0.7, str(i + 1), ha='center', va='center', fontsize=10, color=C.muted)
        ax.text(x0 + i * w + w / 2, -1.92, f'{A[i]:g}', ha='center', va='center', fontsize=10, color=C.text)
    for k, (lab, col) in enumerate([('into $h_1$', C.series[0]), ('into $h_2$', C.series[2]),
                                    ('into $y$', C.series[1])]):
        ax.text(x0 + (3 * k + 1.5) * w, -2.45, lab, ha='center', fontsize=10, color=col)
    ax.text(x0 - 0.1, -1.24, '', ha='right')
    ax.text(9.6, -1.92, '= genome A', ha='left', va='center', fontsize=10, color=C.muted)
    out(fig, 'genome-to-network.svg')


def conventions_surfaces():
    g = np.linspace(0, 1, 121)
    xx, yy = np.meshgrid(g, g)

    def surface(w):
        h1 = we.sig(w[0] * xx + w[1] * yy + w[2])
        h2 = we.sig(w[3] * xx + w[4] * yy + w[5])
        return we.sig(w[6] * h1 + w[7] * h2 + w[8])

    nets = [('A', A), ('B (A, units swapped)', B),
            ('A|B, cut 3', we.one_point(A, B, 3)),
            ('B|A, cut 3', we.one_point(B, A, 3))]
    fig, axes = plt.subplots(1, 4, figsize=(7.4, 2.75))
    cmap = LinearSegmentedColormap.from_list('wikiseq', [C.seq[0], C.seq[-1]])
    for ax, (title, w) in zip(axes, nets):
        im = ax.imshow(surface(w), origin='lower', extent=(0, 1, 0, 1), cmap=cmap, vmin=0, vmax=1,
                       interpolation='nearest')
        ax.grid(False)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xlabel('$x_1$', labelpad=-6)
        ax.set_title(title, fontsize=10, pad=6)
        y = we.forward(w)
        for (x1, x2), v in zip(we.X, y):
            ok = (v >= 0.5) == (we.Y[int(2 * x1 + x2)] == 1)
            ax.text(0.08 + 0.84 * x1, 0.08 + 0.84 * x2, f'{v:.2f}', ha='center', va='center', fontsize=9.5,
                    color=C.text, bbox=dict(boxstyle='round,pad=0.15', facecolor=C.bg,
                                            edgecolor=C.series[2] if ok else C.series[7], lw=1.2,
                                            linestyle='-' if ok else '--'))
    axes[0].set_ylabel('$x_2$', labelpad=-6)
    for ax in axes[1:]:
        ax.set_yticklabels([])
    cb = fig.colorbar(im, ax=axes, fraction=0.02, pad=0.02)
    cb.set_label('output $y$', fontsize=10)
    cb.outline.set_visible(False)
    out(fig, 'conventions-surfaces.svg')


def evaluations_ecdf():
    runs = {}
    for name, pc in [('GA with crossover', 0.75), ('GA, mutation only', 0.0)]:
        runs[name] = [r[2] if r[0] else None for r in (we.run_ga(s, pc) for s in range(30))]
    runs['random search'] = [we.random_search(s) for s in range(30)]
    fig, ax = new(7, 3.6)
    styles = {'GA with crossover': (C.series[0], '-'), 'GA, mutation only': (C.series[1], '--'),
              'random search': (C.series[2], ':')}
    label_at = {'GA with crossover': (330, 25.5), 'GA, mutation only': (7000, 20.5),
                'random search': (5200, 26.2)}
    for name, ev in runs.items():
        ok = sorted(e for e in ev if e is not None)
        xs = [1] + ok + [45000]
        ys = [0] + [i + 1 for i in range(len(ok))] + [len(ok)]
        col, ls = styles[name]
        ax.step(xs, ys, where='post', color=col, linestyle=ls, label=f'{name} ({len(ok)}/30 solved)')
        print(name, 'solved', len(ok), 'median', np.median(ok))
    ax.axvline(150, color=C.muted, lw=1, ls=':')
    ax.text(160, 2, 'end of\ngeneration 1', color=C.muted, fontsize=9.5, va='bottom')
    ax.legend(loc='upper left', fontsize=10, handlelength=2.6)
    ax.set_xscale('log')
    ax.set_xlim(20, 45000)
    ax.set_ylim(0, 31)
    ax.set_xlabel('evaluations (log scale)')
    ax.set_ylabel('runs solved (of 30)')
    out(fig, 'evaluations-ecdf.svg')


if __name__ == '__main__':
    genome_to_network()
    conventions_surfaces()
    evaluations_ecdf()
