"""Figures for /wiki/alphaevolve-llm-guided-evolution.

1. loop.svg: AlphaEvolve's loop, drawn from the description and pseudocode in Novikov et al.
   (2025), Figs. 1 and 2 and sections 2.1 to 2.6.
2. tensor-222.svg: the 2 x 2 matrix multiplication tensor, one slice per output entry.
3. strassen-factors.svg: Strassen's rank-7 decomposition as factor matrices U, V, W
   (tools/experiments/evolution/matmul_tensor.py checks that they reconstruct the tensor).

Run: python tools/figures/alphaevolve-llm-guided-evolution.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import matmul_tensor as mt  # noqa: E402

SLUG = 'alphaevolve-llm-guided-evolution'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


def box(ax, x, y, w, h, title, sub, col):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.02,rounding_size=0.06',
                                fc=C.surface2, ec=col, lw=1.6))
    ax.text(x, y + 0.12, title, ha='center', va='center', fontsize=11.5, color=C.text, weight='bold')
    ax.text(x, y - 0.17, sub, ha='center', va='center', fontsize=9.8, color=C.muted)


def arrow(ax, p, q, label=None, lx=0, ly=0, rad=0.0, col=None, ha='center'):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle='-|>', mutation_scale=13, lw=1.4,
                                 color=col or C.text, connectionstyle=f'arc3,rad={rad}'))
    if label:
        ax.text((p[0] + q[0]) / 2 + lx, (p[1] + q[1]) / 2 + ly, label, ha=ha, va='center',
                fontsize=9.8, color=C.text)


def fig_loop():
    fig, ax = new(7.0, 5.0)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.2)
    ax.axis('off')
    # user inputs
    ax.add_patch(Rectangle((0.2, 6.0), 9.6, 1.0, fc='none', ec=C.muted, lw=0.8, ls='--'))
    ax.text(5, 6.75, 'Supplied by the user', ha='center', fontsize=10.5, color=C.muted)
    for x, t in ((2.2, 'initial program'), (5.0, 'evaluate() code'), (7.8, 'prompt context')):
        ax.text(x, 6.3, t, ha='center', fontsize=10, color=C.text)
    W, H = 3.6, 0.95
    pos = {'db': (2.2, 4.6), 'ps': (7.8, 4.6), 'llm': (7.8, 2.4), 'ev': (2.2, 2.4)}
    box(ax, *pos['db'], W, H, 'Program database', 'MAP-Elites + islands', C.series[0])
    box(ax, *pos['ps'], W, H, 'Prompt sampler', 'parent + inspirations', C.series[2])
    box(ax, *pos['llm'], W, H, 'LLM ensemble', 'Flash (many) + Pro (few)', C.series[3])
    box(ax, *pos['ev'], W, H, 'Evaluators', 'cascade, scores, outputs', C.series[1])
    arrow(ax, (4.0, 4.6), (6.0, 4.6))
    ax.text(4.5, 4.85, 'sample', ha='center', fontsize=9.8, color=C.text)
    arrow(ax, (7.8, 4.1), (7.8, 2.9), 'prompt', lx=0.12, ha='left')
    arrow(ax, (6.0, 2.2), (4.0, 2.2))
    ax.text(5.0, 1.75, 'diff → child', ha='center', fontsize=9.8, color=C.text)
    arrow(ax, (2.2, 2.9), (2.2, 4.1), 'child + scores', lx=-0.12, ha='right')
    arrow(ax, (2.2, 6.2), (2.2, 5.1), col=C.muted)
    arrow(ax, (7.8, 6.2), (7.8, 5.1), col=C.muted)
    ax.plot([5.0, 5.0], [6.2, 2.65], color=C.muted, lw=1.4)
    arrow(ax, (5.0, 2.65), (4.0, 2.65), col=C.muted)
    ax.text(5, 1.1, 'Left: selection, evaluation and memory (the evolutionary algorithm)', ha='center',
            fontsize=10, color=C.text)
    ax.text(5, 0.62, 'Right: variation (the language model as mutation operator)',
            ha='center', fontsize=10, color=C.text)
    ax.text(5, 0.15, 'Many samplers and evaluators run asynchronously in parallel',
            ha='center', fontsize=9.8, color=C.muted)
    out(fig, 'loop.svg')


def grid(ax, M, rows, cols, title, signed=False):
    n, m = M.shape
    for i in range(n):
        for j in range(m):
            v = M[i, j]
            if v == 0:
                fc, txt = C.surface, ''
            elif v > 0:
                fc, txt = C.series[0], '+1' if signed else '1'
            else:
                fc, txt = C.series[1], '−1'
            ax.add_patch(Rectangle((j, n - 1 - i), 0.92, 0.92, fc=fc, ec=C.grid, lw=0.6))
            if txt:
                ax.text(j + 0.46, n - 1 - i + 0.46, txt, ha='center', va='center', fontsize=10,
                        color='#ffffff')
    ax.set_xlim(-0.1, m)
    ax.set_ylim(-0.1, n)
    ax.set_aspect('equal')
    ax.set_xticks(np.arange(m) + 0.46)
    ax.set_xticklabels(cols, fontsize=10)
    ax.set_yticks(np.arange(n) + 0.46)
    ax.set_yticklabels(rows[::-1], fontsize=10)
    ax.tick_params(length=0)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=11)


def fig_tensor():
    T = mt.matmul_tensor(2, 2, 2)
    a = ['a11', 'a12', 'a21', 'a22']
    b = ['b11', 'b12', 'b21', 'b22']
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 2.4))
    cnames = {0: 'c11', 1: 'c21', 2: 'c12', 3: 'c22'}  # index k*n + i
    order = [0, 2, 1, 3]
    for ax, kidx in zip(axes, order):
        grid(ax, T[:, :, kidx], a, b, f'slice {cnames[kidx]}')
        ax.tick_params(axis='x', labelrotation=90)
    fig.tight_layout(w_pad=0.6)
    out(fig, 'tensor-222.svg')


def fig_factors():
    U, V, W = mt.strassen_factors()
    cols = [f'M{r}' for r in range(1, 8)]
    Wc = W[[0, 2, 1, 3]]  # rows c11, c12, c21, c22 for display
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.3))
    grid(axes[0], U, ['a11', 'a12', 'a21', 'a22'], cols, 'U: A side', signed=True)
    grid(axes[1], V, ['b11', 'b12', 'b21', 'b22'], cols, 'V: B side', signed=True)
    grid(axes[2], Wc, ['c11', 'c12', 'c21', 'c22'], cols, 'W: into C', signed=True)
    for ax in axes:
        ax.tick_params(axis='x', labelsize=9.5)
    fig.tight_layout(w_pad=0.8)
    out(fig, 'strassen-factors.svg')


if __name__ == '__main__':
    fig_loop()
    fig_tensor()
    fig_factors()
