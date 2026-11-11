"""Figures for /library/principal-component-analysis.

Reads tools/experiments/data-science/data/principal-component-analysis.json
(run tools/experiments/data-science/principal-component-analysis.py first).
Run:  python tools/figures/principal-component-analysis.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'principal-component-analysis'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
MK = ['o', '^', 's']


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def two():
    t = D['two']
    Z, V, ev = np.array(t['Z']), np.array(t['V']), t['ev']
    y = np.array(t['y'])
    fig, (a1, a2) = new(8.4, 4.0, ncols=2, gridspec_kw={'width_ratios': [1.1, 1]})
    for c in range(3):
        m = y == c
        a1.scatter(Z[m, 0], Z[m, 1], s=12, color=C.series[c], marker=MK[c], linewidths=0, alpha=0.85,
                   label=f'cultivar {c + 1}')
    for k, ls in ((0, '-'), (1, '--')):
        L = 2 * np.sqrt(ev[k])
        a1.annotate('', xy=(V[0, k] * L, V[1, k] * L), xytext=(0, 0),
                    arrowprops=dict(arrowstyle='-|>', color=C.text, lw=1.6, ls=ls))
        a1.text(V[0, k] * L * 1.08, V[1, k] * L * 1.08 + (0.1 if k == 0 else 0), f'PC{k + 1}', color=C.text, fontsize=11)
    w = t['wine']['z']
    a1.scatter(*w, s=90, facecolors='none', edgecolors=C.text, linewidths=1.4, zorder=4)
    a1.text(w[0] + 0.15, w[1] - 0.35, 'wine 1', color=C.text, fontsize=10)
    a1.set_aspect('equal')
    a1.set_xlabel('total phenols (standardized)')
    a1.set_ylabel('flavanoids (standardized)')
    a1.legend(loc='lower right', fontsize=9, framealpha=0.85, facecolor=C.surface, markerscale=1.5)
    th = np.degrees(t['theta'])
    a2.plot(th, t['varproj'], color=C.series[0])
    a2.axvline(45, color=C.muted, lw=1, ls=':')
    a2.axvline(135, color=C.muted, lw=1, ls=':')
    a2.text(47, ev[0] - 0.12, f'45°: variance {ev[0]:.3f}', fontsize=10, color=C.text)
    a2.text(110, ev[1] + 0.08, f'135°: {ev[1]:.3f}', fontsize=10, color=C.text)
    a2.set_xlabel('direction of the unit vector (degrees)')
    a2.set_ylabel('variance of the projection')
    a2.set_xlim(0, 180)
    a2.set_xticks([0, 45, 90, 135, 180])
    fig.tight_layout()
    out(fig, 'two-inputs.svg')


def scree():
    a = D['all']
    pve, cum = np.array(a['pve']), np.array(a['cum'])
    k = np.arange(1, len(pve) + 1)
    fig, (a1, a2) = new(8.0, 3.4, ncols=2)
    a1.plot(k, a['ev'], marker='o', color=C.series[0])
    a1.axhline(1, color=C.muted, lw=1, ls=':')
    a1.text(9.2, 1.12, 'eigenvalue 1', fontsize=10, color=C.muted)
    a1.set_xlabel('component')
    a1.set_ylabel('eigenvalue')
    a1.set_xticks(k[::2])
    a2.bar(k, pve, color=C.series[0], width=0.7)
    a2.plot(k, cum, marker='o', color=C.series[1])
    for j in (1, 4, 7):
        a2.text(k[j] + 0.2, cum[j] - 0.08, f'{cum[j]:.1%}', fontsize=10, color=C.series[1])
    a2.text(1.6, pve[0] + 0.01, f'{pve[0]:.1%}', fontsize=10, color=C.text)
    a2.set_xlabel('component')
    a2.set_ylabel('proportion of variance')
    a2.set_ylim(0, 1.05)
    a2.set_xticks(k[::2])
    fig.tight_layout()
    out(fig, 'scree.svg')


def biplot():
    a = D['all']
    T, y = np.array(a['scores']), np.array(a['y'])
    Cr = np.array(a['corr'])
    names = a['names']
    u = D['unscaled']
    Tu = np.array(u['scores'])
    fig, (a1, a2) = new(8.6, 4.4, ncols=2)
    for c in range(3):
        m = y == c
        a1.scatter(T[m, 0], T[m, 1], s=11, color=C.series[c], marker=MK[c], linewidths=0, alpha=0.7)
        a2.scatter(Tu[m, 0], Tu[m, 1], s=11, color=C.series[c], marker=MK[c], linewidths=0, alpha=0.8,
                   label=f'cultivar {c + 1}')
    sc = 3.6
    for j in range(len(names)):
        x, yy = Cr[j] * sc
        a1.annotate('', xy=(x, yy), xytext=(0, 0), arrowprops=dict(arrowstyle='-|>', color=C.text, lw=1.0))
    pos = {n: Cr[names.index(n)] * sc for n in names}
    labels = [('flavanoids, total phenols,\nproanthocyanins', pos['flavanoids'] + (0.15, 0.25), 'left'),
              ('OD280/OD315', pos['OD280/OD315'] + (0.1, -0.3), 'left'),
              ('hue', pos['hue'] + (0.1, -0.2), 'left'),
              ('proline', pos['proline'] + (0.1, 0.05), 'left'),
              ('magnesium', pos['magnesium'] + (0.1, -0.15), 'left'),
              ('alcohol', pos['alcohol'] + (0.05, 0.1), 'left'),
              ('color intensity', pos['color intensity'] + (-0.2, 0.15), 'right'),
              ('ash', pos['ash'] + (0.0, 0.15), 'center'),
              ('malic acid', pos['malic acid'] + (-0.1, 0.1), 'right'),
              ('nonflavanoid phenols,\nalcalinity of ash', pos['alcalinity of ash'] + (-0.15, -0.55), 'right')]
    for txt, (x, yy), ha in labels:
        a1.text(x, yy, txt, fontsize=8.5, color=C.text, ha=ha,
                bbox=dict(boxstyle='round,pad=0.15', fc=C.bg, ec='none', alpha=0.7))
    a1.set_xlabel('PC1 score (36.2%)')
    a1.set_ylabel('PC2 score (19.2%)')
    a1.set_title('standardized inputs: biplot', fontsize=11)
    a1.set_xlim(-6.2, 5.4)
    a2.set_xlabel(f'PC1 score ({u["pve"][0]:.1%})')
    a2.set_ylabel(f'PC2 score ({u["pve"][1]:.2%})')
    a2.set_title('raw inputs: PC1 is proline', fontsize=11)
    a2.legend(loc='upper left', fontsize=9, framealpha=0.85, facecolor=C.surface, markerscale=1.5)
    fig.tight_layout()
    out(fig, 'biplot.svg')


two()
scree()
biplot()
