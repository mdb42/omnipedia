"""Figures for /library/introduction-to-decision-trees.

Reads tools/experiments/data-science/data/introduction-to-decision-trees.json
(run tools/experiments/data-science/introduction-to-decision-trees.py first).
Run:  python tools/figures/introduction-to-decision-trees.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401
from fdiag import blank  # noqa: E402
import dtreefig  # noqa: E402

SLUG = 'introduction-to-decision-trees'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
MAL, BEN = C.series[1], C.series[0]


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def bc_nodes(nodes, digits=None):
    res = []
    for nd in nodes:
        m, b = nd['counts']
        if nd['feature']:
            d = digits or (3 if nd['threshold'] < 1 else 1)
            txt = f"{nd['feature']}\n≤ {nd['threshold']:.{d}f}?\n{m} malignant, {b} benign"
            res.append({'text': txt, 'left': nd['left'], 'right': nd['right']})
        else:
            lab = 'MALIGNANT' if m > b else 'BENIGN'
            res.append({'text': f'{lab}\n{m} malignant\n{b} benign', 'left': -1, 'right': -1,
                        'edge': MAL if m > b else BEN, 'face': C.surface})
    return res


def tree_fig():
    fig, ax = blank(9.4, 4.6, (-1.9, 10.9), (-5.1, 1.0))
    dtreefig.draw(ax, bc_nodes(D['tree']), dx=3.0, dy=2.15, x0=0.5, size=11)
    out(fig, 'breast-cancer-tree.svg')


def regions_fig():
    d = D['diab']
    s5, bmi, yv = np.array(d['s5']), np.array(d['bmi']), np.array(d['y'])
    t0, t1, t4 = d['thr']
    fig, ax = new(7.2, 4.6)
    sc = ax.scatter(s5, bmi, c=yv, cmap='Blues_r', s=14, edgecolors='none', zorder=2)
    ax.axvline(t0, color=C.series[1], lw=2)
    ax.plot([3.2, t0], [t1, t1], color=C.series[1], lw=2)
    ax.plot([t0, 6.2], [t4, t4], color=C.series[1], lw=2)
    lab = [('R1', 3.3, 19.0, d['means'][0]), ('R2', 3.3, 41.0, d['means'][1]),
           ('R3', 4.7, 19.0, d['means'][2]), ('R4', 4.7, 41.0, d['means'][3])]
    for nm, x, yy, mu in lab:
        ax.text(x, yy, f'{nm}: mean {mu:.0f}', fontsize=11, color=C.text, va='center',
                bbox=dict(boxstyle='round,pad=0.25', facecolor=C.surface, edgecolor=C.grid))
    ax.set_xlim(3.2, 6.2)
    ax.set_ylim(17, 43)
    ax.set_xlabel('S5 (possibly log of serum triglycerides)')
    ax.set_ylabel('BMI')
    cb = fig.colorbar(sc, ax=ax, pad=0.02)
    cb.set_label('progression after one year')
    cb.outline.set_edgecolor(C.grid)
    out(fig, 'diabetes-regions.svg')


def depth_fig():
    rows = D['depth']
    rows = rows[:6] + [rows[-1]]  # depths 1-6, then the fully grown tree (max_depth=None)
    lab = [str(r[0]) for r in rows[:-1]] + [f'{rows[-1][0]}\n(full)']
    xs = np.arange(len(rows))
    fig, ax = new(7, 3.6)
    ax.plot(xs, [r[2] for r in rows], marker='o', color=C.series[0])
    ax.plot(xs, [r[3] for r in rows], marker='s', color=C.series[1])
    ax.text(xs[-1] + 0.15, rows[-1][2], 'training', color=C.series[0], va='center', fontsize=11)
    ax.text(xs[-1] + 0.15, rows[-1][3], 'cross-validated', color=C.series[1], va='center', fontsize=11)
    ax.set_xticks(xs)
    ax.set_xticklabels(lab)
    ax.set_xlim(-0.3, len(rows) + 1.4)
    ax.set_xlabel('maximum depth')
    ax.set_ylabel('accuracy')
    ax.set_ylim(0.86, 1.01)
    out(fig, 'depth.svg')


def bootstrap_fig():
    fig, ax = blank(9.4, 9.4, (-1.9, 10.9), (-11.9, 1.4))
    for i, e in enumerate(D['examples']):
        y0 = -i * 6.6
        dtreefig.draw(ax, bc_nodes(e['nodes']), dx=3.0, dy=2.15, x0=0.5, y0=y0, size=11)
        ax.text(-1.8, y0 + 0.9, f'bootstrap sample {"AB"[i]}', ha='left', fontsize=12, color=C.text)
    out(fig, 'bootstrap-trees.svg')


def diagonal_fig():
    d = D['diag']
    Z, yz = np.array(d['Z']), np.array(d['y'])
    g = np.array(d['grid'])
    P = np.array(d['pred4'])
    fig, ax = new(4.8, 4.6)
    ax.contourf(g, g, P, levels=[-0.5, 0.5, 1.5], colors=[C.surface2, '#1b2a44'], zorder=0)
    ax.contour(g, g, P, levels=[0.5], colors=[C.series[1]], linewidths=2)
    ax.plot([-1, 1], [1, -1], color=C.text, ls='--', lw=1.4)
    ax.scatter(*Z[yz == 0].T, s=10, color=C.muted, marker='o', label='class 0', zorder=2)
    ax.scatter(*Z[yz == 1].T, s=12, color=BEN, marker='^', label='class 1', zorder=2)
    kw = dict(fontsize=11, bbox=dict(boxstyle='round,pad=0.3', facecolor=C.surface, edgecolor=C.grid), zorder=4)
    ax.text(-0.95, -0.92, 'dashed: true boundary', color=C.text, **kw)
    ax.text(0.02, 0.86, 'solid staircase: tree, depth 4', color=C.series[1], **kw)
    ax.set_xlim(-1, 1)
    ax.set_ylim(-1, 1)
    ax.set_aspect('equal')
    ax.grid(False)
    ax.set_xlabel('$x_1$')
    ax.set_ylabel('$x_2$')
    out(fig, 'diagonal-boundary.svg')


tree_fig()
regions_fig()
depth_fig()
bootstrap_fig()
diagonal_fig()
