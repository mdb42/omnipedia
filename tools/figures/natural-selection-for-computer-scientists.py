"""Figures for /wiki/natural-selection-for-computer-scientists.

Data come from tools/experiments/evolution/selection_dynamics.py.

    python tools/figures/natural-selection-for-computer-scientists.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import selection_dynamics as sd  # noqa: E402

SLUG = 'natural-selection-for-computer-scientists'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def fig_selection_curves():
    fig, (a1, a2) = new(7, 3.4, ncols=2)
    for k, s in enumerate((0.2, 0.1, 0.05)):
        p, ps = 0.01, [0.01]
        for _ in range(150):
            p = sd.haploid_step(p, s)
            ps.append(p)
        a1.plot(ps, color=C.series[k], ls=['-', '--', ':'][k])
        a1.text(*[(2, 0.75), (50, 0.33), (108, 0.4)][k], f's = {s}', color=C.series[k], fontsize=10,
                va='center', ha='left')
    a1.set_xlabel('generation')
    a1.set_ylabel('frequency p of A')
    a1.set_title('haploid selection, p₀ = 0.01')
    a1.set_ylim(0, 1.02)
    # EA comparison
    steps = {'fitness-proportional': lambda p: 51 * p / (50 + p), 'binary tournament': lambda p: 1 - (1 - p) ** 2}
    for k, (name, f) in enumerate(steps.items()):
        p, ps = 1 / 50, [1 / 50]
        for _ in range(400):
            p = f(p)
            ps.append(p)
        a2.plot(np.arange(1, 402), ps, color=C.series[3 + k], ls=['-', '--'][k])
    a2.set_xscale('log')
    a2.text(30, 0.12, 'fitness-\nproportional', color=C.series[3], fontsize=10)
    a2.text(1.5, 0.75, 'binary\ntournament', color=C.series[4], fontsize=10)
    a2.set_xlabel('generation + 1 (log scale)')
    a2.set_title('one extra 1 among 50 strings')
    a2.set_ylim(0, 1.02)
    fig.tight_layout()
    out(fig, 'selection-curves.svg')


def fig_trajectories():
    fig, axes = new(7, 3.3, ncols=2, sharey=True)
    for ax, N in zip(axes, (20, 500)):
        P, det = sd.trajectories(N)
        for row in P:
            ax.plot(row, color=C.series[0], lw=0.9, alpha=0.6)
        ax.plot(det, color=C.series[1], lw=2.4, ls='--')
        fixed = int((P[:, -1] == 1).sum())
        lost = int((P[:, -1] == 0).sum())
        ax.set_title(f'N = {N}: {fixed} fixed, {lost} lost')
        ax.set_xlabel('generation')
    axes[0].set_ylabel('frequency of A')
    axes[1].text(118, 0.08, 'deterministic\nrecursion (dashed)', color=C.series[1], fontsize=10)
    fig.tight_layout()
    out(fig, 'drift-trajectories.svg')


def fig_fixation():
    tab = sd.fixation_table()
    fig, ax = new(7, 4.0)
    sg = np.linspace(-0.045, 0.105, 200)
    for k, (N, mk) in enumerate(zip(sd.N_GRID, ('o', 's', 'D'))):
        col = C.series[k]
        ax.plot(sg, [sd.kimura_u(N, s) for s in sg], color=col, lw=1.6)
        ss = np.array(sd.S_GRID)
        med = np.array([tab[(N, s)][0] for s in ss])
        lo = np.array([tab[(N, s)][1] for s in ss])
        hi = np.array([tab[(N, s)][2] for s in ss])
        ax.errorbar(ss, med, yerr=[med - lo, hi - med], fmt=mk, color=col, ms=5.5, capsize=2.5,
                    ls='none', mec=C.bg, mew=0.6)
        ax.text(*{10: (-0.044, 0.078), 50: (-0.035, 0.016), 200: (0.023, 0.01)}[N], f'N = {N}',
                color=col, fontsize=10, ha='left')
    ax.plot(sg, np.maximum(2 * sg, 0), color=C.muted, lw=1, ls=':')
    ax.text(0.075, 0.172, '2s', color=C.muted, fontsize=10)
    ax.axvline(0, color=C.muted, lw=0.7)
    ax.set_xlabel('selective advantage s')
    ax.set_ylabel('probability that one new copy fixes')
    ax.set_ylim(-0.005, 0.23)
    out(fig, 'fixation-probability.svg')


if __name__ == '__main__':
    fig_selection_curves()
    fig_trajectories()
    fig_fixation()
