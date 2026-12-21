"""Figures for /library/crawl-freshness. Formulas from tools/experiments/crawling/freshness_math.py.

Run:  python tools/figures/crawl-freshness.py [png_dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'crawling'))
from wikifig import plt, C, new, save  # noqa: E402
import freshness_math as fm  # noqa: E402

SLUG = 'crawl-freshness'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def sawtooth():
    """Expected freshness and age of one page (lam = 1 per day) revisited daily, over three days."""
    fig, (a1, a2) = new(7, 4.4, nrows=2, sharex=True)
    t = np.linspace(0, 3, 601)
    s = t % 1.0
    s[-1] = 1.0
    ef = np.exp(-s)
    ea = s - (1 - np.exp(-s))
    for k in range(3):
        m = (t >= k) & (t <= k + 1)
        a1.plot(t[m], np.exp(-(t[m] - k)), color=C.series[0])
        a2.plot(t[m], (t[m] - k) - (1 - np.exp(-(t[m] - k))), color=C.series[1])
    a1.axhline(fm.F(1, 1), color=C.series[0], linestyle=':', linewidth=1.3)
    a1.text(3.03, fm.F(1, 1), f'average\n{fm.F(1, 1):.3f}', color=C.series[0], fontsize=11, va='center')
    a2.axhline(fm.A(1, 1), color=C.series[1], linestyle=':', linewidth=1.3)
    a2.text(3.03, fm.A(1, 1), f'average\n{fm.A(1, 1):.3f} d', color=C.series[1], fontsize=11, va='center')
    a1.set_ylabel('P(copy fresh)')
    a2.set_ylabel('expected age\n(days)')
    a1.set_ylim(0, 1.05)
    a2.set_ylim(0, 0.42)
    a2.set_xlabel('days (visits at 0, 1, 2, 3)')
    a2.set_xlim(0, 3)
    for ax in (a1, a2):
        for k in range(4):
            ax.axvline(k, color=C.muted, linewidth=0.8, linestyle='--')
    fig.subplots_adjust(hspace=0.15)
    return fig


def versus_r():
    r = np.linspace(0.01, 5, 500)
    fig, ax = new(7, 3.4)
    ax.plot(r, (1 - np.exp(-r)) / r, color=C.series[0])
    ax.set_xlabel('r = λ / f  (changes per visit)')
    ax.set_ylabel('average freshness')
    ax.set_ylim(0, 1.02)
    ax.set_xlim(0, 5)
    for rr, lab, dx, dy in ((1, '1 change per visit:\n0.632', 0.12, 0.05), (0.464, 'freshness 0.8 needs\nr ≤ 0.464', 0.15, 0.04)):
        y = (1 - math.exp(-rr)) / rr
        ax.plot([rr], [y], 'o', color=C.series[1])
        ax.text(rr + dx, y + dy, lab, color=C.text, fontsize=11)
    return fig


def two_pages():
    total = 10
    f1 = np.linspace(0.01, total - 0.01, 999)
    mean = [(fm.F(9, a) + fm.F(1, total - a)) / 2 for a in f1]
    fig, ax = new(7, 3.6)
    ax.plot(f1, mean, color=C.series[0])
    fo, _ = fm.optimal_allocation([9, 1], total)
    pts = (('uniform\n5 / 5', 5, C.series[2], 's', (-1.4, -0.12)),
           ('proportional\n9 / 1', 9, C.series[1], 'o', (-1.6, -0.15)),
           (f'optimum\n{fo[0]:.2f} / {fo[1]:.2f}', fo[0], C.series[3], 'D', (-0.4, 0.03)))
    for lab, x, col, mk, (dx, dy) in pts:
        y = (fm.F(9, x) + fm.F(1, total - x)) / 2
        ax.plot([x], [y], mk, color=col, markersize=8)
        ax.text(x + dx, y + dy, f'{lab}: {y:.3f}', color=col, fontsize=11)
    ax.set_xlabel('visits a day to the fast page (the rest go to the slow page)')
    ax.set_ylabel('mean freshness')
    ax.set_xlim(0, total)
    ax.set_ylim(0.3, 0.8)
    return fig


def optimal_curve():
    lams = [1, 2, 3, 4, 5]
    fo, mu = fm.optimal_allocation(lams, 5)
    xs = np.concatenate([np.linspace(0.02, 4.5, 450), np.linspace(4.5, 4.7, 400), np.linspace(4.7, 6, 130)])
    ys = [fm.optimal_allocation.__globals__['brentq'](lambda f: fm.dF(l, f) - mu, 1e-9, 1e4) if 1 / l > mu else 0.0
          for l in xs]
    fig, ax = new(7, 3.4)
    ax.plot(xs, ys, color=C.series[0])
    ax.plot(lams, fo, 'o', color=C.series[1], markersize=8)
    for l, f in zip(lams, fo):
        ax.text(l + 0.08, f + 0.06, f'{f:.2f}', color=C.series[1], fontsize=11)
    ax.plot(xs, xs * 5 / 15, color=C.muted, linestyle='--', linewidth=1.3)
    ax.text(4.75, 1.33, 'proportional', color=C.muted, fontsize=11)
    ax.set_xlabel('change rate λ (changes a day)')
    ax.set_ylabel('optimal visits a day')
    ax.set_xlim(0, 6)
    ax.set_ylim(0, 2.0)
    return fig


if __name__ == '__main__':
    out(sawtooth(), 'freshness-age-over-time.svg')
    out(versus_r(), 'freshness-vs-r.svg')
    out(two_pages(), 'two-page-allocation.svg')
    out(optimal_curve(), 'optimal-visit-rate.svg')
