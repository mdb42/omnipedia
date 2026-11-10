"""Figures for /library/linear-regression-assumptions.

Reads tools/experiments/data-science/data/linear-regression-assumptions.json
(run tools/experiments/data-science/linear-regression-assumptions.py first).
Run:  python tools/figures/linear-regression-assumptions.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'linear-regression-assumptions'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def gallery():
    G = D['gallery']
    fig, axes = new(8, 5.4, nrows=2, ncols=2)
    spec = [('curved', 'fitted value', 'curve: the form is wrong'),
            ('fan', 'fitted value', 'fan: variance grows'),
            ('tracking', 'observation order (time)', 'tracking: errors correlated'),
            ('heavy', 'fitted value', 'a few extreme errors: heavy tails')]
    for ax, (k, xl, title) in zip(axes.flat, spec):
        g = G[k]
        xv = np.arange(len(g['resid'])) if k == 'tracking' else np.array(g['fitted'])
        ax.axhline(0, color=C.muted, linewidth=1)
        if k == 'tracking':
            ax.plot(xv, g['resid'], color=C.series[0], linewidth=0.8, alpha=0.6)
        ax.scatter(xv, g['resid'], s=14, color=C.series[0], linewidths=0)
        ax.set_title(title, fontsize=11)
        ax.set_xlabel(xl)
        ax.set_ylabel('residual')
    fig.tight_layout()
    out(fig, 'residual-patterns.svg')


def diabetes():
    d = D['diabetes']
    f, e = np.array(d['fitted']), np.array(d['resid'])
    fig, (a1, a2) = new(9, 3.6, ncols=2)
    a1.scatter(f, e, s=9, color=C.series[0], alpha=0.6, linewidths=0)
    a1.axhline(0, color=C.muted, linewidth=1)
    g = np.linspace(f.min(), f.max(), 50)
    a1.plot(g, 25 - g, color=C.series[1], linestyle='--', linewidth=1.3)
    a1.text(222, -178, 'dashed: floor', color=C.series[1], fontsize=11)
    for lo, hi, sd in d['thirds']:
        a1.plot([lo, hi], [2 * sd, 2 * sd], color=C.series[3], linewidth=1.6)
        a1.plot([lo, hi], [-2 * sd, -2 * sd], color=C.series[3], linewidth=1.6)
    a1.text(60, 205, 'yellow: plus and minus 2 SD in each third', color=C.series[3], fontsize=11)
    a1.set_ylim(-190, 235)
    a1.set_xlabel('fitted value')
    a1.set_ylabel('residual')
    a1.set_title('residuals against fitted values', fontsize=11)
    qt, qs = np.array(d['qq_theory']), np.array(d['qq_sample'])
    a2.scatter(qt, qs, s=9, color=C.series[0], linewidths=0)
    s = np.std(e, ddof=1)
    a2.plot([-3.2, 3.2], [-3.2 * s, 3.2 * s], color=C.series[1], linewidth=1.3)
    a2.set_xlabel('standard normal quantile')
    a2.set_ylabel('residual quantile')
    a2.set_title('normal Q-Q plot', fontsize=11)
    a2.text(-3, 120, 'line: normal with\nthe residual SD', color=C.series[1], fontsize=11)
    fig.tight_layout()
    out(fig, 'diabetes-diagnostics.svg')


def coverage():
    S = D['sim']
    names = list(S)
    short = ['all assumptions hold', 'variance grows with x', 'errors correlated in time',
             'heavy tails (t, 3 df)', 'skewed errors']
    fig, ax = new(7, 3.4)
    yy = np.arange(len(names))[::-1]
    for yi, nm in zip(yy, names):
        c, h = S[nm]['cover'], S[nm]['cover_hc3']
        ax.plot([c, 1], [yi + 0.12, yi + 0.12], color=C.grid, linewidth=0)
        ax.scatter([c], [yi + 0.12], s=50, color=C.series[0], zorder=3)
        ax.scatter([h], [yi - 0.12], s=50, marker='D', color=C.series[1], zorder=3)
        ax.text(c - 0.012, yi + 0.12, f'{c:.3f}', ha='right', va='center', fontsize=11, color=C.text)
    ax.axvline(0.95, color=C.muted, linestyle='--', linewidth=1.2)
    ax.set_yticks(yy)
    ax.set_yticklabels(short)
    ax.set_xlim(0.4, 1.0)
    ax.set_xlabel('share of 10,000 intervals that contain the true slope')
    ax.scatter([], [], s=50, color=C.series[0], label='textbook interval')
    ax.scatter([], [], s=50, marker='D', color=C.series[1], label='HC3 interval')
    ax.legend(loc='lower left', fontsize=11)
    out(fig, 'interval-coverage.svg')


gallery()
diabetes()
coverage()
