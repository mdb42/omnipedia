"""Figures for /wiki/paired-samples-t-test.

Reads tools/experiments/applied-statistics/data/paired-samples-t-test.json
(run tools/experiments/applied-statistics/paired-samples-t-test.py first).
Run:  python tools/figures/paired-samples-t-test.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'paired-samples-t-test'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def sleep_paired():
    x1, x2 = np.array(D['sleep']['x1']), np.array(D['sleep']['x2'])
    fig, (ax1, ax2) = new(7, 3.6, ncols=2, sharey=True)
    for a, b in zip(x1, x2):
        ax1.plot([0, 1], [a, b], color=C.series[0], linewidth=1.4, marker='o', markersize=5)
    ax1.set_xticks([0, 1], ['drug 1', 'drug 2'])
    ax1.set_xlim(-0.3, 1.3)
    ax1.set_title('as designed: one line per patient', fontsize=11)
    ax1.set_ylabel('extra hours of sleep')
    jit = np.linspace(-0.12, 0.12, 10)
    ax2.scatter(0 + jit, x1, color=C.series[0], s=22, zorder=3)
    ax2.scatter(1 + jit, x2, color=C.series[1], s=22, zorder=3, marker='s')
    for k, xs in enumerate((x1, x2)):
        ax2.hlines(xs.mean(), k - 0.25, k + 0.25, color=C.text, linewidth=2)
        side = -1 if k == 0 else 1
        ax2.text(k + side * 0.3, xs.mean(), f'mean\n{xs.mean():.2f}', color=C.text, fontsize=11, va='center',
                 ha='right' if k == 0 else 'left')
    ax2.set_xticks([0, 1], ['drug 1', 'drug 2'])
    ax2.set_xlim(-0.95, 1.95)
    ax2.set_title('pairing ignored: two groups of ten', fontsize=11)
    ax1.grid(axis='x', visible=False)
    ax2.grid(axis='x', visible=False)
    fig.tight_layout()
    out(fig, 'sleep-paired.svg')


def pairing_power():
    rc = D['rho_curve']
    rho, pp, ind = np.array(rc['rho']), np.array(rc['paired']), rc['indep']
    fig, ax = new(7, 3.4)
    ax.plot(rho, pp, color=C.series[0])
    ax.axhline(ind, color=C.series[1], linestyle='--', linewidth=1.6)
    ax.text(0.40, ind - 0.08, f'two independent groups of 10: {ind:.2f}', color=C.text, fontsize=11)
    ax.text(0.50, 0.86, 'paired, 10 pairs', color=C.text, fontsize=11, ha='right')
    p0 = float(np.interp(0.0, rho, pp))
    ax.scatter([0.0], [p0], color=C.series[0], s=30, zorder=4)
    ax.annotate(f'ρ = 0: {p0:.2f}', xy=(0.0, p0), xytext=(0.10, 0.25), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='->', color=C.muted))
    ax.set_xlim(-0.2, 0.95)
    ax.set_ylim(0, 1.03)
    ax.set_xlabel('correlation ρ between the two measurements on a subject')
    ax.set_ylabel('power, α = 0.05, δ = σ')
    out(fig, 'pairing-power.svg')


sleep_paired()
pairing_power()
