"""Figures for /library/classification-trees.

Reads tools/experiments/data-science/data/classification-trees.json
(run tools/experiments/data-science/classification-trees.py first).
Run:  python tools/figures/classification-trees.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401
from fdiag import blank  # noqa: E402
import dtreefig  # noqa: E402

SLUG = 'classification-trees'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
CULT = [C.series[0], C.series[1], C.series[2]]
MARK = ['o', '^', 's']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def impurity_curves():
    p = np.linspace(0.0005, 0.9995, 801)
    ent = -(p * np.log2(p) + (1 - p) * np.log2(1 - p))
    fig, ax = new(6.4, 3.8)
    ax.plot(p, ent, color=C.series[0])
    ax.plot(p, 2 * p * (1 - p), color=C.series[1], ls='--')
    ax.plot(p, np.minimum(p, 1 - p), color=C.series[2], ls='-.')
    ax.text(0.5, 1.03, 'entropy (bits)', ha='center', color=C.series[0], fontsize=11)
    ax.text(0.5, 0.535, 'Gini index', ha='center', color=C.series[1], fontsize=11)
    ax.text(0.5, 0.26, 'misclassification', ha='center', color=C.series[2], fontsize=11)
    ax.set_xlabel('proportion of class 1 in the node, $p$')
    ax.set_ylabel('impurity')
    ax.set_ylim(0, 1.12)
    ax.set_xlim(0, 1)
    out(fig, 'impurity-curves.svg')


def challenger_scan():
    ch = D['challenger']
    t, yv = np.array(ch['temp']), np.array(ch['y'])
    rows = ch['rows']
    th = [r['t'] for r in rows]
    fig, (ax, ax2) = new(7.2, 4.6, nrows=2, sharex=True, gridspec_kw={'height_ratios': [3, 1]})
    ax.plot(th, [r['ent'] for r in rows], marker='o', ms=4, color=C.series[0])
    ax.plot(th, [r['gini'] for r in rows], marker='s', ms=4, color=C.series[1], ls='--')
    ax.plot(th, [r['err'] for r in rows], marker='^', ms=4, color=C.series[2], ls='-.')
    ax.text(80.6, rows[-1]['ent'], 'entropy', color=C.series[0], va='center', fontsize=11)
    ax.text(80.6, rows[-1]['gini'] + 0.02, 'Gini', color=C.series[1], va='center', fontsize=11)
    ax.text(80.6, rows[-1]['err'] - 0.02, 'error', color=C.series[2], va='center', fontsize=11)
    ax.axvline(64.5, color=C.muted, lw=1, ls=':')
    ax.text(64.1, 0.9, 'best: 64.5 °F', color=C.text, fontsize=11, ha='right')
    ax.set_ylabel('weighted impurity\nof the two sides')
    ax.set_ylim(0.1, 0.98)
    seen = {}
    for x, yy in sorted(zip(t, yv)):
        k = seen.get(x, 0)
        seen[x] = k + 1
        ax2.scatter([x], [0.3 * k], s=40, marker='^' if yy else 'o',
                    color=C.series[1] if yy else C.series[0], edgecolors=C.bg, zorder=3)
    ax2.axvline(64.5, color=C.muted, lw=1, ls=':')
    ax2.set_yticks([])
    ax2.set_ylim(-0.3, 1.5)
    ax2.text(52.5, 1.05, 'flights: ▲ distress, ● none', color=C.text, fontsize=10)
    ax2.set_xlabel('threshold on launch temperature (°F)')
    ax2.set_xlim(52, 84)
    fig.tight_layout()
    out(fig, 'challenger-thresholds.svg')


def wine_tree():
    t = D['wine_tree']
    nodes = []
    for k in range(len(t['counts'])):
        c = t['counts'][k]
        cnt = f'{c[0]} / {c[1]} / {c[2]}'
        if t['left'][k] != -1:
            nodes.append({'text': f"{t['feature'][k]}\n≤ {t['threshold'][k]:.4g}?\n{cnt}", 'left': t['left'][k],
                          'right': t['right'][k]})
        else:
            j = int(np.argmax(c))
            nodes.append({'text': f'CULTIVAR {j + 1}\n{cnt}\nGini {t["gini"][k]:.3f}', 'left': -1, 'right': -1,
                          'edge': CULT[j], 'face': C.surface})
    fig, ax = blank(9.0, 4.6, (-1.6, 10.6), (-5.4, 1.4))
    dtreefig.draw(ax, nodes, dx=3.0, dy=2.15, x0=0.5, size=11)
    ax.text(-1.5, 1.1, 'counts: cultivar 1 / 2 / 3', fontsize=10, color=C.muted)
    out(fig, 'wine-tree.svg')


def wine_regions():
    s = D['wine_scatter']
    g = D['wine_grid']
    P = np.array(g['z'])
    fig, ax = new(6.6, 4.4)
    from matplotlib.colors import ListedColormap
    cmap = ListedColormap(['#1a2740', '#3a2418', '#14302a'])
    ax.pcolormesh(g['x'], g['y'], P, cmap=cmap, shading='auto', zorder=0)
    pr, od, yv = np.array(s['proline']), np.array(s['od']), np.array(s['y'])
    for k in range(3):
        m = yv == k
        ax.scatter(pr[m], od[m], s=20, color=CULT[k], marker=MARK[k], edgecolors=C.bg, linewidths=0.5,
                   label=f'cultivar {k + 1}', zorder=2)
    ax.legend(loc='lower right', fontsize=10, framealpha=0.85, facecolor=C.surface)
    ax.set_xlabel('proline (mg/L)')
    ax.set_ylabel('OD280/OD315 of diluted wines')
    ax.set_xlim(g['x'][0], g['x'][-1])
    ax.set_ylim(g['y'][0], g['y'][-1])
    ax.grid(False)
    out(fig, 'wine-regions.svg')


def pruning():
    p = D['bc_prune']
    lv, cv, se = np.array(p['leaves']), np.array(p['cv']), np.array(p['se'])
    fig, ax = new(6.8, 3.6)
    ax.fill_between(lv, cv - se, cv + se, color=C.series[1], alpha=0.2, linewidth=0)
    ax.plot(lv, cv, marker='s', ms=5, color=C.series[1])
    b = p['best']
    ax.scatter([lv[b]], [cv[b]], s=110, facecolors='none', edgecolors=C.text, lw=1.5, zorder=4)
    ax.text(lv[b] + 0.6, cv[b] + 0.006, f'best: {lv[b]} leaves', fontsize=10, color=C.text)
    ax.text(16, 0.902, 'cross-validated accuracy\n(band: ±1 SE)', color=C.series[1], fontsize=11)
    ax.set_xlabel('leaves in the pruned tree')
    ax.set_ylabel('accuracy')
    ax.set_xlim(0, 23)
    out(fig, 'pruning.svg')


impurity_curves()
challenger_scan()
wine_tree()
wine_regions()
pruning()
