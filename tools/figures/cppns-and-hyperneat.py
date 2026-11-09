"""Figures for /wiki/cppns-and-hyperneat.

    five-cppns.svg          the five hand-built CPPNs of cppn_patterns.py rendered at 96 x 96
    cppn-composition.svg    the first CPPN drawn as a network, with the pattern each node computes
    substrate-weights.svg   the connective CPPN on the 1-D substrate: the expressed connections for
                            5 neurons per row, and the weight matrices for 9, 17 and 65

Data: tools/experiments/evolution/cppn_patterns.py (functions, grids, threshold and rescaling).
Run: python tools/figures/cppns-and-hyperneat.py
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
from netdiagram import blank, node, edge  # noqa: E402
import cppn_patterns as cp  # noqa: E402

SLUG = 'cppns-and-hyperneat'
PREVIEW = os.environ.get('WIKIFIG_PREVIEW')
GRAY = LinearSegmentedColormap.from_list('wikigray', ['#000000', '#ffffff'])
DIVERGE = LinearSegmentedColormap.from_list('wikidiv', [C.series[1], C.bg, C.series[0]])


def out(fig, name):
    if PREVIEW:
        fig.savefig(os.path.join(PREVIEW, name.replace('.svg', '.png')), dpi=110, facecolor=C.bg,
                    bbox_inches='tight')
    save(fig, SLUG, name)


TITLES = ['1. symmetry', '2. repetition', '3. symmetry, then repetition',
          '4. repetition with variation', '5. radial symmetry']
FORMULAS = [r'$\mathrm{sigmoid}(3\,\mathrm{gauss}(2.5x) + 2y - 1)$',
            r'$\sin(4\pi x)\,\mathrm{gauss}(2y)$',
            r'$\sin(6\pi|x|)\,\mathrm{sigmoid}(4y)$',
            r'$\sin(4\pi x)\,\mathrm{gauss}(2y - x)$',
            r'$\sin(5\pi d)\,\mathrm{gauss}(1.5d)$']


def five_cppns():
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 5.6))
    for k, ax in enumerate(axes.flat):
        if k == 5:
            ax.axis('off')
            ax.text(0.5, 0.62, 'grey level:\nblack = -1, white = +1', ha='center', va='center',
                    fontsize=10, color=C.muted, transform=ax.transAxes)
            ax.text(0.5, 0.25, 'x and y run from -1 to 1;\nd is the distance\nfrom the centre',
                    ha='center', va='center', fontsize=10, color=C.muted, transform=ax.transAxes)
            continue
        name, formula, f, p = cp.CPPNS[k]
        img = f(cp.X, cp.Y, cp.D)
        ax.imshow(img, cmap=GRAY, vmin=-1, vmax=1, extent=(-1, 1, -1, 1), interpolation='nearest')
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(TITLES[k], fontsize=10.5, pad=4)
        ax.text(0.5, -0.09, FORMULAS[k], transform=ax.transAxes, ha='center', va='top', fontsize=9.2,
                color=C.text)
    fig.subplots_adjust(hspace=0.42, wspace=0.12)
    out(fig, 'five-cppns.svg')


def cppn_composition():
    """sigmoid(3 gauss(2.5 x) + 2 y - 1): inputs x, y, bias; hidden gauss node; sigmoid output."""
    fig, ax = new(7.2, 4.2)
    blank(ax, (-0.4, 10.4), (-0.6, 5.4))
    n = 96
    xs = cp.xs
    X, Y = cp.X, cp.Y
    pats = {
        'x': X, 'y': Y, 'g': cp.gauss(2.5 * X),
        'out': cp.sigmoid(3 * cp.gauss(2.5 * X) + 2 * Y - 1),
    }
    del n, xs
    boxes = {'x': (0.0, 3.0), 'y': (0.0, 0.0), 'g': (3.6, 3.0), 'out': (7.6, 1.5)}
    size = 1.9
    for key, (x0, y0) in boxes.items():
        ax.imshow(pats[key], cmap=GRAY, vmin=-1, vmax=1, extent=(x0, x0 + size, y0, y0 + size),
                  interpolation='nearest', zorder=1)
    ax.grid(False)
    lab = {'x': 'input x', 'y': 'input y', 'g': 'node: gauss(2.5 x)',
           'out': 'output: sigmoid(...)'}
    for key, (x0, y0) in boxes.items():
        ax.text(x0 + size / 2, y0 + size + 0.18, lab[key], ha='center', fontsize=10, color=C.text)
    edge(ax, (1.95, 3.95), (3.55, 3.95), C.text, label='2.5', label_offset=(0, 0.22), shrink=2)
    edge(ax, (5.55, 3.95), (7.55, 2.9), C.text, label='3', label_offset=(0, -0.28), shrink=2)
    edge(ax, (1.95, 0.95), (7.55, 2.0), C.text, label='2', label_offset=(0, -0.25), shrink=2)
    ax.text(5.6, 0.55, 'bias, weight -1', fontsize=10, color=C.muted, ha='center')
    ax.text(8.55, 1.15, 'sigmoid(3 g + 2 y - 1)', fontsize=10, color=C.text, ha='center', va='top')
    edge(ax, (6.0, 0.85), (7.55, 1.75), C.muted, shrink=2)
    out(fig, 'cppn-composition.svg')


def substrate_weights():
    fig = plt.figure(figsize=(7.2, 5.4))
    # top: the 5-neuron substrate with expressed connections
    ax = fig.add_axes([0.02, 0.56, 0.96, 0.42])
    blank(ax, (-1.35, 1.35), (-0.35, 1.3))
    coords, raw, w = cp.substrate(5)
    for i, x1 in enumerate(coords):
        for j, x2 in enumerate(coords):
            if w[i, j] == 0:
                continue
            exc = w[i, j] > 0
            ax.annotate('', xy=(x2, 1.0), xytext=(x1, 0.0),
                        arrowprops=dict(arrowstyle='-|>', color=C.series[0] if exc else C.series[1],
                                        lw=2.2 if exc else 0.9, ls='-' if exc else (0, (4, 3)),
                                        shrinkA=9, shrinkB=9, mutation_scale=9))
    for x in coords:
        node(ax, x, 0.0, '', 'input', r=0.075)
        node(ax, x, 1.0, '', 'output', r=0.075)
        ax.text(x, -0.22, f'{x:g}', ha='center', fontsize=10, color=C.muted)
    ax.text(-1.3, 0.0, 'inputs\n$x_1$', ha='right', va='center', fontsize=10)
    ax.text(-1.3, 1.0, 'outputs\n$x_2$', ha='right', va='center', fontsize=10)
    ax.text(1.3, 0.5, 'solid: +3.0\ndashed: about -0.74\nneighbours 0.5 apart:\nnot expressed',
            ha='left', va='center', fontsize=9.5, color=C.muted)
    # bottom: weight matrices at three resolutions
    for k, n in enumerate((9, 17, 65)):
        axm = fig.add_axes([0.06 + k * 0.29, 0.04, 0.25, 0.42])
        c, r, wm = cp.substrate(n)
        im = axm.imshow(wm, cmap=DIVERGE, vmin=-3, vmax=3, extent=(-1, 1, 1, -1), interpolation='nearest')
        axm.grid(False)
        axm.set_title(f'n = {n}: {np.count_nonzero(wm):,} expressed', fontsize=10)
        axm.set_xticks([-1, 0, 1])
        axm.set_yticks([-1, 0, 1])
        axm.set_xlabel('output $x_2$', fontsize=10)
        if k == 0:
            axm.set_ylabel('input $x_1$', fontsize=10)
        else:
            axm.set_yticklabels([])
    cax = fig.add_axes([0.93, 0.08, 0.015, 0.34])
    cb = fig.colorbar(im, cax=cax)
    cb.set_label('weight', fontsize=10)
    cb.outline.set_visible(False)
    out(fig, 'substrate-weights.svg')


if __name__ == '__main__':
    five_cppns()
    cppn_composition()
    substrate_weights()
