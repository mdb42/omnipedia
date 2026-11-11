"""Figures for /library/factor-analysis.

Reads tools/experiments/data-science/data/factor-analysis.json
(run tools/experiments/data-science/factor-analysis.py first).
Run:  python tools/figures/factor-analysis.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'factor-analysis'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def grid(ax, M, rows, cols, vmin, vmax, text=None):
    M = np.array(M)
    T = M if text is None else np.array(text)
    ax.imshow(M, cmap='Blues_r' if vmin >= 0 else 'RdBu', vmin=vmin, vmax=vmax, aspect='auto')
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            v = M[i, j]
            ax.text(j, i, f'{T[i, j]:.2f}'.replace('-', '−'), ha='center', va='center', fontsize=9,
                    color=C.bg if abs(v) > 0.55 * vmax else C.text)
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels(cols, rotation=45 if len(cols) > 3 else 0, ha='right' if len(cols) > 3 else 'center', fontsize=9.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(rows, fontsize=9.5)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)


def corr():
    R = np.array(D['R'])
    names = D['names']
    fig, ax = new(6.4, 5.4)
    grid(ax, np.abs(R), names, names, 0, 1, text=R)
    for b in (2.5, 5.5):
        ax.axhline(b, color=C.accent, lw=1.2)
        ax.axvline(b, color=C.accent, lw=1.2)
    out(fig, 'correlations.svg')


def loadings():
    L = D['L3']
    names = D['names']
    fig, axes = new(8.6, 4.2, ncols=3, sharey=True)
    grid(axes[0], np.abs(L['unrot']), names, ['F1', 'F2', 'F3'], 0, 1)
    grid(axes[1], np.abs(L['rot']), names, ['verbal', 'speed', 'spatial'], 0, 1)
    pc = np.array(D['pca']['rot'])[:, [0, 2, 1]]
    grid(axes[2], np.abs(pc), names, ['verbal', 'speed', 'spatial'], 0, 1)
    axes[0].set_title('factor analysis,\nunrotated', fontsize=11)
    axes[1].set_title('factor analysis,\nvarimax', fontsize=11)
    axes[2].set_title('principal components,\nvarimax', fontsize=11)
    fig.tight_layout()
    out(fig, 'loadings.svg')


corr()
loadings()
