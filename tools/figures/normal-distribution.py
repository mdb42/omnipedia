"""Figures for /wiki/normal-distribution.

Reads tools/experiments/applied-statistics/data/normal-distribution.json
(run tools/experiments/applied-statistics/normal-distribution.py first).
Run:  python tools/figures/normal-distribution.py [png_dir]
"""
import json
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'normal-distribution'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())
N01 = NormalDist()


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def curve():
    men = np.array(D['men'])
    mu, sg = men.mean(), men.std()
    fig, ax = new(7.2, 3.8)
    z = np.linspace(-4, 4, 801)
    f = np.exp(-z ** 2 / 2) / np.sqrt(2 * np.pi)
    for k, a in [(3, 0.15), (2, 0.3), (1, 0.5)]:
        m = np.abs(z) <= k
        ax.fill_between(z[m], 0, f[m], color=C.series[0], alpha=a, linewidth=0)
    ax.plot(z, f, color=C.series[0], linewidth=2)
    for k, txt, y in [(1, '68.27%', 0.12), (2, '95.45%', 0.045), (3, '99.73%', 0.015)]:
        ax.annotate('', xy=(-k, y), xytext=(k, y), arrowprops=dict(arrowstyle='<->', color=C.text, lw=0.9))
        ax.text(k + 0.1 if k > 1 else 0, y + 0.012 if k == 1 else y, txt, color=C.text, fontsize=10,
                ha='center' if k == 1 else 'left', va='bottom' if k == 1 else 'center')
    ax.set_xticks(range(-3, 4))
    ax.set_xticklabels([f'{k}' for k in range(-3, 4)])
    ax.set_xlabel('z (standard deviations from the mean)')
    ax.set_ylabel('density')
    ax.set_xlim(-4, 4)
    ax.set_ylim(0, 0.43)
    sec = ax.secondary_xaxis('top', functions=(lambda v: mu + sg * v, lambda v: (v - mu) / sg))
    sec.set_xticks([round(mu + k * sg, 1) for k in range(-3, 4)])
    sec.set_xlabel("men's height (cm), mean 173.5, SD 7.68", color=C.muted)
    sec.tick_params(colors=C.muted, labelcolor=C.text)
    out(fig, 'normal-curve.svg')


def hists():
    fig, axes = plt.subplots(1, 2, figsize=(8.2, 3.5))
    for ax, key, xlab, bins in [(axes[0], 'men', "men's height (cm)", np.arange(145, 206, 2.5)),
                                (axes[1], 'sbp', 'systolic pressure (mm Hg)', np.arange(70, 245, 5))]:
        v = np.array(D[key])
        mu, sg = v.mean(), v.std()
        ax.hist(v, bins=bins, density=True, color=C.series[0], alpha=0.75)
        x = np.linspace(bins[0], bins[-1], 400)
        ax.plot(x, [NormalDist(mu, sg).pdf(t) for t in x], color=C.series[1], linewidth=2)
        ax.set_xlabel(xlab)
        ax.set_ylabel('density')
        ax.set_title(f'n = {len(v):,}, mean {mu:.1f}, SD {sg:.1f}', fontsize=11)
    fig.tight_layout()
    out(fig, 'heights-and-pressures.svg')


def filliben(n):
    u = np.empty(n)
    u[-1] = 0.5 ** (1 / n)
    u[0] = 1 - u[-1]
    i = np.arange(2, n)
    u[1:-1] = (i - 0.3175) / (n + 0.365)
    return np.array([N01.inv_cdf(v) for v in u])


def qq():
    sbp = np.array(D['sbp'])
    panels = [(np.array(D['men']), "men's height (cm)"), (sbp, 'systolic pressure (mm Hg)'),
              (np.log(sbp), 'log of systolic pressure'), (1000 / sbp, '1000 / systolic pressure')]
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 6.2))
    for ax, (v, lab) in zip(axes.flat, panels):
        v = np.sort(v)
        q = filliben(len(v))
        r = np.corrcoef(q, v)[0, 1]
        ax.scatter(q, v, s=4, color=C.series[0], linewidths=0)
        ax.plot([-4, 4], [v.mean() - 4 * v.std(), v.mean() + 4 * v.std()], color=C.series[1], linewidth=1.2)
        ax.set_xlim(-4, 4)
        ax.set_ylim(v.min() - 0.05 * np.ptp(v), v.max() + 0.05 * np.ptp(v))
        ax.set_title(f'{lab}\nPPCC {r:.4f}', fontsize=10)
        ax.set_xlabel('normal quantile')
        ax.set_ylabel('ordered value')
    fig.tight_layout()
    out(fig, 'normal-probability-plots.svg')


def boxcox():
    fig, ax = new(6.4, 3.2)
    L = np.array(D['boxcox']['lams'])
    cc = np.array(D['boxcox']['cc'])
    ax.plot(L, cc, color=C.series[0])
    for lam, txt in [(1, 'none'), (0, 'log'), (-1, 'reciprocal')]:
        i = int(np.argmin(np.abs(L - lam)))
        ax.plot([lam], [cc[i]], 'o', color=C.series[1])
        ax.text(lam, cc[i] - 0.0015, txt, ha='center', va='top', fontsize=10, color=C.text)
    ax.set_xlabel('Box-Cox parameter λ')
    ax.set_ylabel('probability plot correlation')
    out(fig, 'box-cox-normality-plot.svg')


curve()
hists()
qq()
boxcox()
