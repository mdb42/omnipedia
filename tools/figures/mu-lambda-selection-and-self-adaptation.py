"""Figures for /wiki/mu-lambda-selection-and-self-adaptation.

  drift.svg             expected change of ln sigma* in one generation, by sigma*, for
                        (1,10), (1+10) and (1+1) self-adaptation (self_adaptation_worked.py, part C)
  sigma-star-traces.svg median and interquartile range of sigma* over 30 runs on the sphere for
                        the same three strategies (self_adaptation.run with a trace)
  nsa-step-sizes.svg    the ten step sizes of one (15/15,100)-nSA run on the ellipsoid (seed 0)

Run: python tools/figures/mu-lambda-selection-and-self-adaptation.py [png-dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import self_adaptation as sa  # noqa: E402
from self_adaptation_worked import GRID, crossing, drift_table  # noqa: E402

SLUG = 'mu-lambda-selection-and-self-adaptation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
STYLE = {'(1,10)': (C.series[0], '-', 'o'), '(1+10)': (C.series[1], '--', 's'), '(1+1)': (C.series[2], ':', '^')}


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def drift():
    res = drift_table()
    fig, ax = new(7.0, 3.8)
    ax.axhline(0, color=C.muted, lw=1)
    ax.axvline(1.5, color=C.muted, lw=1, ls=':')
    ax.text(1.55, -0.62, 'best fixed σ*\nfor (1,10): 1.5', fontsize=10, color=C.muted)
    labels = {'(1,10)': ('(1,10): strong pull back', (5.2, -0.30)),
              '(1+10)': ('(1+10): weak pull, fades at large σ*', (4.3, 0.04)),
              '(1+1)': ('(1+1): almost no pull', (5.2, -0.10))}
    for name, rows in res.items():
        col, ls, mk = STYLE[name]
        d = [r[0] for r in rows]
        ax.plot(GRID, d, color=col, ls=ls, marker=mk, ms=5)
        c = crossing(d)
        if c and name != '(1+1)':
            ax.plot([c], [0], marker='|', color=col, ms=14, mew=2)
        txt, xy = labels[name]
        ax.text(xy[0], xy[1], txt, color=col, fontsize=10)
    ax.set_xlabel('normalized step size σ* of the parent')
    ax.set_ylabel('expected change of ln σ*')
    ax.set_xlim(0, 8.3)
    ax.set_title('Where self-adaptation pushes the step size (sphere, n = 10, τ = 1/√10)', fontsize=11)
    out(fig, 'drift.svg')


def traces():
    grid = np.arange(100, 20001, 100)
    fig, ax = new(7.0, 3.8)
    for name, mu, lam, sel in (('(1,10)', 1, 10, 'comma'), ('(1+10)', 1, 10, 'plus'), ('(1+1)', 1, 1, 'plus')):
        col, ls, _ = STYLE[name]
        rows = []
        for seed in sa.SEEDS:
            tr = []
            sa.run('sphere', mu, lam, sel, 's', seed, trace=tr)
            ev = np.array([t[0] for t in tr])
            st = np.array([t[1] for t in tr])
            idx = np.searchsorted(ev, grid, side='right') - 1
            rows.append(np.log10(np.maximum(st[idx], 1e-6)))
        rows = np.array(rows)
        lo, med, hi = np.percentile(rows, [25, 50, 75], axis=0)
        ax.fill_between(grid, lo, hi, color=col, alpha=0.10 if name == '(1+1)' else 0.22, lw=0)
        ax.plot(grid, med, color=col, ls=ls, lw=1.8)
        ax.text(20300, med[-1], f'{name}-σSA', color=col, fontsize=10, va='center')
    ax.axhline(math.log10(1.5), color=C.muted, lw=1, ls=':')
    ax.text(19700, math.log10(1.5) - 0.08, 'best fixed σ* = 1.5', color=C.text, fontsize=10, ha='right', va='top',
            bbox=dict(boxstyle='round,pad=0.2', fc=C.surface, ec='none'))
    ax.set_yticks([-3, -2, -1, 0, 1])
    ax.set_yticklabels(['0.001', '0.01', '0.1', '1', '10'])
    ax.set_ylim(-3.2, 1.3)
    ax.set_xlim(0, 20000)
    ax.set_xlabel('evaluations')
    ax.set_ylabel('σ* (log scale)')
    ax.set_title('Normalized step size over 30 runs: median and interquartile range', fontsize=11)
    out(fig, 'sigma-star-traces.svg')


def nsa():
    tr = []
    sa.run('ellipsoid', 15, 100, 'comma', 'n', 0, trace=tr)
    ev = np.array([t[0] for t in tr])
    S = np.log10(np.array([t[3] for t in tr]))
    F = np.log10(np.array([t[2] for t in tr]))
    G = S.mean(axis=1)
    rel = S - G[:, None]
    fig, (a1, a2) = new(7.0, 5.6, nrows=2)
    for i in range(10):
        a1.plot(ev, rel[:, i], color=C.seq[i], lw=1.3)
        ideal = 1.5 - 3 * i / 9
        a1.plot([30500], [ideal], marker='<', color=C.seq[i], ms=6, clip_on=False)
    a1.text(29500, 1.85, 'σ₁, flattest axis', fontsize=10, color=C.text, ha='right')
    a1.text(29500, -2.05, 'σ₁₀, steepest axis', fontsize=10, color=C.text, ha='right', va='top')
    a1.set_xlim(0, 30000)
    a1.set_ylim(-2.4, 2.2)
    a1.set_ylabel('log10 (σᵢ / geometric mean)')
    a1.set_xlabel('evaluations (first 30,000)')
    a1.set_title('(15/15,100)-ES with n step sizes on the ellipsoid, seed 0: shape', fontsize=11)
    a2.plot(ev, G, color=C.series[0], lw=1.8)
    a2.plot(ev, F, color=C.series[1], lw=1.8, ls='--')
    a2.text(ev[-1] * 0.6, G[int(len(G) * 0.6)] + 8, 'geometric mean step size', color=C.series[0], fontsize=10)
    a2.text(ev[-1] * 0.35, F[int(len(F) * 0.35)] - 22, 'best f in the population', color=C.series[1], fontsize=10)
    a2.set_xlim(0, ev[-1])
    a2.set_ylabel('log10')
    a2.set_xlabel('evaluations')
    a2.set_title('Scale and progress over the whole run', fontsize=11)
    fig.tight_layout()
    out(fig, 'nsa-step-sizes.svg')
    gap = S[:, 0] - S[:, 9]
    print(f"nSA seed 0: final log10 sigma_1/sigma_10 {gap[-1]:.2f}; first evaluation with ratio >= 100: "
          f"{int(ev[np.argmax(gap >= 2)])}, >= 1000: {int(ev[np.argmax(gap >= 3)])}; final log10 f {F[-1]:.1f}")


if __name__ == '__main__':
    drift()
    traces()
    nsa()
