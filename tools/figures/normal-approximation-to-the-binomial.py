"""Figures for /wiki/normal-approximation-to-the-binomial.

Reads tools/experiments/applied-statistics/data/normal-approximation-to-the-binomial.json
(run tools/experiments/applied-statistics/normal-approximation-to-the-binomial.py first).
Run:  python tools/figures/normal-approximation-to-the-binomial.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from matplotlib.ticker import MaxNLocator  # noqa: E402
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'normal-approximation-to-the-binomial'

PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def npdf(x, mu, s):
    return np.exp(-0.5 * ((x - mu) / s) ** 2) / (s * math.sqrt(2 * math.pi))


def shapes():
    p = D['p']
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.2))
    for ax, n in zip(axes, ('10', '30', '100')):
        nn = int(n)
        pmf = np.array(D['shapes'][n])
        x = np.arange(nn + 1)
        mu, s = nn * p, math.sqrt(nn * p * (1 - p))
        keep = (x >= mu - 4.5 * s) & (x <= mu + 4.5 * s)
        ax.bar(x[keep], pmf[keep], width=0.8, color=C.series[0], alpha=0.75)
        xx = np.linspace(max(-1, mu - 4.5 * s), mu + 4.5 * s, 300)
        ax.plot(xx, npdf(xx, mu, s), color=C.series[1], linewidth=2)
        ax.set_title(f'n = {nn}, np = {nn * p:.1f}', fontsize=12, color=C.text)
        ax.set_xlabel('hypertensive in sample, x')
        ax.set_yticks([])
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    axes[0].set_ylabel('probability (own scale)')
    fig.tight_layout()
    out(fig, 'binomial-and-normal.svg')


def errors():
    fig, ax = new(7, 3.6)
    styles = {'0.5000': (C.series[2], '-.', 'p = 0.5'), f"{D['p']:.4f}": (C.series[0], '-', f"p = {D['p']:.3f}"),
              '0.0500': (C.series[1], '--', 'p = 0.05')}
    for key, (col, ls, lab) in styles.items():
        e = D['errs'][key]
        ax.plot(e['np'], e['err'], color=col, linestyle=ls, label=lab)
    ax.axvline(5, color=C.muted, linewidth=1, linestyle=':')
    ax.text(5.6, 0.075, 'np = 5', color=C.text, fontsize=11)
    ax.set_xscale('log')
    ax.set_xlim(1, 120)
    ax.set_ylim(0, 0.1)
    ax.legend(frameon=False, fontsize=11)
    ax.set_xlabel('np (log scale)')
    ax.set_ylabel('largest CDF error,\nwith continuity correction')
    out(fig, 'approximation-error.svg')


shapes()
errors()
