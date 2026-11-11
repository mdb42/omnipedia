"""Figures for /library/regression-trees.

Reads tools/experiments/data-science/data/regression-trees.json
(run tools/experiments/data-science/regression-trees.py first).
Run:  python tools/figures/regression-trees.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401
from fdiag import blank  # noqa: E402
import dtreefig  # noqa: E402

SLUG = 'regression-trees'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def eight():
    h = D['hand']
    s5, yv = np.array(h['s5']), np.array(h['y'])
    fig, axes = new(9.2, 3.7, ncols=2)
    ax = axes[0]
    t = h['root'][1]
    ax.axvline(t, color=C.series[1], lw=1.6, ls='--')
    L, R = s5 <= t, s5 > t
    for m, x0, x1 in ((L, 3.8, t), (R, t, 4.95)):
        ax.plot([x0, x1], [yv[m].mean()] * 2, color=C.series[1], lw=2.2)
        for xx, yy in zip(s5[m], yv[m]):
            ax.plot([xx, xx], [yy, yv[m].mean()], color=C.series[2], lw=1.2)
    ax.scatter(s5, yv, s=36, color=C.series[0], zorder=3, edgecolors=C.bg)
    for i, (xx, yy) in enumerate(zip(s5, yv)):
        ax.text(xx + 0.02, yy + 6, str(i + 1), fontsize=10, color=C.muted)
    ax.text(3.82, 54, f'left mean {yv[L].mean():.2f}', color=C.series[1], fontsize=11)
    ax.text(4.36, 165, f'right mean {yv[R].mean():.2f}', color=C.series[1], fontsize=11)
    ax.set_xlim(3.8, 4.95)
    ax.set_ylim(50, 225)
    ax.set_xlabel('S5')
    ax.set_ylabel('progression')
    ax.set_title(f'best split: S5 ≤ {t:.3f}', fontsize=11)
    ax = axes[1]
    for k, (nm, col, mk) in enumerate((('BMI', C.series[0], 'o'), ('S5', C.series[3], 's'))):
        rows = h['scans'][nm]
        ax.plot(range(1, len(rows) + 1), [r[7] for r in rows], marker=mk, color=col, ls='-' if k == 0 else '--')
        ax.text(7.15, rows[-1][7], nm, color=col, va='center', fontsize=11)
    ax.axhline(h['root_rss'], color=C.muted, lw=1, ls=':')
    ax.text(4.3, h['root_rss'] + 250, 'no split (RSS 14,886)', color=C.muted, fontsize=10)
    ax.set_xticks(range(1, 8))
    ax.set_xlabel('patients on the left of the threshold')
    ax.set_ylabel('total RSS of the two regions')
    ax.set_xlim(0.7, 7.8)
    ax.set_ylim(5800, 15800)
    fig.tight_layout()
    out(fig, 'eight-patients.svg')


def steps():
    sc = D['scatter']
    bmi, yv = np.array(sc['bmi']), np.array(sc['y'])
    fig, ax = new(7.2, 4.0)
    ax.scatter(bmi, yv, s=9, color=C.muted, alpha=0.6, edgecolors='none')
    g = np.linspace(15, 45, 50)
    a, b = D['line']
    ax.plot(g, a + b * g, color=C.text, ls=':', lw=1.5)
    for d, col in (('1', C.series[1]), ('2', C.series[2]), ('4', C.series[0])):
        st = D['steps'][d]
        ax.plot(st['grid'], st['pred'], color=col, lw=2, drawstyle='steps-post',
                label=f'tree, depth {d} ({st["leaves"]} leaves), R² {st["r2"]:.3f}')
    ax.plot([], [], color=C.text, ls=':', lw=1.5, label='straight line, R² 0.344')
    ax.legend(loc='lower right', fontsize=10, frameon=True, framealpha=0.9, facecolor=C.surface, edgecolor=C.surface)
    ax.set_xlim(15, 45)
    ax.set_ylim(0, 400)
    ax.set_xlabel('BMI')
    ax.set_ylabel('progression')
    out(fig, 'bmi-steps.svg')


def tree():
    t = D['tree2']
    nodes = []
    for k in range(len(t['n'])):
        if t['left'][k] != -1:
            txt = f"{t['feature'][k]} ≤ {t['threshold'][k]:.4g}?\nn = {t['n'][k]}, mean {t['value'][k]:.1f}\nRSS {t['rss'][k]:,.0f}"
            nodes.append({'text': txt, 'left': t['left'][k], 'right': t['right'][k]})
        else:
            txt = f"predict {t['value'][k]:.1f}\nn = {t['n'][k]}\nRSS {t['rss'][k]:,.0f}"
            nodes.append({'text': txt, 'left': -1, 'right': -1, 'edge': C.series[2], 'face': C.surface})
    fig, ax = blank(9.0, 4.4, (-1.6, 10.6), (-5.1, 1.0))
    dtreefig.draw(ax, nodes, dx=3.0, dy=2.15, x0=0.5, size=11)
    out(fig, 'diabetes-tree.svg')


def pruning():
    p = D['prune_cv']
    lv = np.array(p['leaves'])
    keep = lv <= 40
    fig, ax = new(7.2, 3.8)
    cv, se = np.array(p['cv']), np.array(p['cv_se'])
    ax.fill_between(lv[keep], (cv - se)[keep], (cv + se)[keep], color=C.series[1], alpha=0.2, step=None, linewidth=0)
    ax.plot(lv[keep], np.array(p['train'])[keep], marker='o', ms=4, color=C.series[0])
    ax.plot(lv[keep], cv[keep], marker='s', ms=4, color=C.series[1])
    b = p['best']
    ax.scatter([lv[b]], [cv[b]], s=110, facecolors='none', edgecolors=C.text, lw=1.5, zorder=4)
    ax.text(lv[b] + 1, cv[b] - 230, f'CV minimum:\n{lv[b]} leaves', fontsize=10, color=C.text)
    ax.text(20, 2450, 'training', color=C.series[0], fontsize=11)
    ax.text(16, 4800, 'cross-validated (band: ±1 SE)', color=C.series[1], fontsize=11)
    ax.set_ylim(1500, 5100)
    ax.set_xlabel('leaves in the pruned tree')
    ax.set_ylabel('mean squared error')
    ax.set_xlim(0, 41)
    out(fig, 'pruning.svg')


eight()
steps()
tree()
pruning()
