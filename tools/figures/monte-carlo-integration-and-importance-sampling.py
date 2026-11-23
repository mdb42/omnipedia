"""Figures for /library/monte-carlo-integration-and-importance-sampling.

Reads tools/experiments/statistics/data/monte-carlo-integration-and-importance-sampling.json
(run tools/experiments/statistics/monte-carlo-integration-and-importance-sampling.py first).
System Python (matplotlib). Run:  python tools/figures/monte-carlo-integration-and-importance-sampling.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'monte-carlo-integration-and-importance-sampling'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def tilt_curve():
    m = np.array([c[0] for c in D['curve']])
    rv = np.array([c[1] for c in D['curve']])
    fig, ax = new(7.0, 3.8)
    ax.plot(m, rv, color=C.series[0], linewidth=2)
    ax.set_yscale('log')
    ax.axhline(D['rv_plain160'], color=C.series[1], linestyle='--', linewidth=1.2)
    ax.text(188, D['rv_plain160'] * 1.4, 'plain Monte Carlo (127,085)', ha='right', color=C.series[1], fontsize=10)
    ax.axhline(D['rv_mix'], color=C.series[2], linestyle=':', linewidth=1.4)
    ax.text(188, D['rv_mix'] * 1.4, 'defensive mixture at 160 (12.6)', ha='right', color=C.series[2], fontsize=10)
    i = int(np.argmin(rv))
    ax.plot([m[i]], [rv[i]], 'o', color=C.series[0])
    ax.annotate(f'minimum {rv[i]:.2f} at {m[i]:.1f}', (m[i], rv[i]), xytext=(166, 1.2e3),
                color=C.text, fontsize=10, arrowprops=dict(arrowstyle='-', color=C.muted, linewidth=0.8))
    ax.axvline(160, color=C.muted, linewidth=0.8)
    ax.text(159, 2e4, 'threshold 160', ha='right', color=C.muted, fontsize=10)
    ax.set_xlim(126, 190)
    ax.set_xlabel('mean pressure of the tilted proposal (mm Hg)')
    ax.set_ylabel('relative variance per group')
    fig.tight_layout()
    out(fig, 'tilt-curve.svg')


def seeds():
    fig, (a1, a2) = new(7.4, 3.9, ncols=2, gridspec_kw={'width_ratios': [5, 3]})
    rng = np.random.default_rng(0)        # horizontal jitter only
    labels = [('est_plain', 'plain'), ('est_anti', 'antithetic'), ('est_cv', 'control\nvariate'),
              ('est_prop', 'strata,\nproportional'), ('est_ney', 'strata,\nNeyman')]
    for k, (key, lab) in enumerate(labels):
        v = np.array(D[key])
        a1.scatter(k + rng.uniform(-0.18, 0.18, v.size), v, s=14, color=C.series[0], alpha=0.85)
        a1.plot([k - 0.3, k + 0.3], [np.median(v)] * 2, color=C.text, linewidth=1.5)
    a1.axhline(D['theta140'], color=C.series[1], linestyle='--', linewidth=1.2)
    a1.text(0.02, 0.97, 'dashed: exact value; bar: median of 30 seeds', transform=a1.transAxes, va='top', color=C.muted, fontsize=9)
    a1.set_xticks(range(len(labels)), [l for _, l in labels], fontsize=9)
    a1.set_ylabel('estimate of P(mean of ten >= 140)')
    a1.set_title('Moderate event, 10,000 groups per seed', fontsize=11)
    labels2 = [('est_is', 'tilted\nIS'), ('est_snis', 'tilted\nself-norm.'), ('est_mix', 'mixture\nIS')]
    for k, (key, lab) in enumerate(labels2):
        v = np.array(D[key]) * 1e6
        a2.scatter(k + rng.uniform(-0.18, 0.18, v.size), v, s=14, color=C.series[2], alpha=0.85)
        a2.plot([k - 0.3, k + 0.3], [np.median(v)] * 2, color=C.text, linewidth=1.5)
    a2.axhline(D['theta160'] * 1e6, color=C.series[1], linestyle='--', linewidth=1.2)
    a2.set_xticks(range(len(labels2)), [l for _, l in labels2], fontsize=9)
    a2.set_ylabel('estimate of P(mean >= 160), per million')
    a2.set_title('Rare event', fontsize=11)
    fig.tight_layout()
    out(fig, 'seeds.svg')


tilt_curve()
seeds()
