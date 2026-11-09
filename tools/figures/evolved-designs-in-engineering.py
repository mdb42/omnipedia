"""Figures for /wiki/evolved-designs-in-engineering.

1. st5-penalty.svg: the revised ST5 gain penalty of Hornby, Globus, Linden and Lohn (2006,
   section II.B): for elevation index i (theta = 5 i degrees) and a computed gain g (dBic),
       penalty = 0                                         if g >= target[i]
               = target[i] - g                             if outlier[i] <= g < target[i]
               = (target[i] - outlier[i]) + 3 (outlier[i] - g)   if g < outlier[i]
   times weight[i]; target = 2.0 and outlier = 0.0 dBic for i = 0..16, -3.0 and -5.0 for
   i = 17, 18. Weights as printed in the paper (low band and high band). Also prints the
   worked values quoted in the article.
2. budget-curves.svg: best value found against evaluations for the experiment in
   tools/experiments/evolution/budget_bo_vs_es.py (re-run here with every evaluation
   recorded; the values at 25, 50, 100 and 200 evaluations are those in the article's table).

Run: python tools/figures/evolved-designs-in-engineering.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import budget_bo_vs_es as bb  # noqa: E402

SLUG = 'evolved-designs-in-engineering'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None

TARGET = [2.0] * 17 + [-3.0] * 2
OUTLIER = [0.0] * 17 + [-5.0] * 2
W_LOW = [0.1] * 8 + [1.0] * 9 + [0.05] * 2
W_HIGH = [0.4] * 8 + [3.0] * 5 + [3.5, 4.0, 3.5, 3.0] + [0.2] * 2


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg)
    save(fig, SLUG, name)


def gain_penalty(i, gain, weight):
    t, o = TARGET[i], OUTLIER[i]
    if gain >= t:
        p = 0.0
    elif gain >= o:
        p = t - gain
    else:
        p = (t - o) + 3.0 * (o - gain)
    return p * weight[i]


def fig_penalty():
    g = np.linspace(-4, 4, 801)
    fig, ax = new(7.0, 3.6)
    for i, w, col, ls, lab in ((14, W_HIGH, C.series[0], '-', 'θ = 70°, high, w = 4.0'),
                               (10, W_LOW, C.series[1], '--', 'θ = 50°, low, w = 1.0'),
                               (3, W_HIGH, C.series[2], ':', 'θ = 15°, high, w = 0.4')):
        ax.plot(g, [gain_penalty(i, x, w) for x in g], color=col, ls=ls, label=lab)
    ax.axvline(2.0, color=C.muted, lw=0.8)
    ax.axvline(0.0, color=C.muted, lw=0.8)
    ax.text(2.08, 26, 'target\n2.0 dBic', fontsize=10, color=C.text)
    ax.text(0.08, 26, 'outlier\n0.0 dBic', fontsize=10, color=C.text)
    ax.set_xlabel('computed gain at one sample direction (dBic)')
    ax.set_ylabel('weighted penalty')
    ax.set_ylim(-1, 32)
    ax.legend(loc='center left', fontsize=9.5, bbox_to_anchor=(0.745, 0.5))
    out(fig, 'st5-penalty.svg')
    print('Worked penalties:')
    for i, w, name in ((14, W_HIGH, 'theta 70, high'), (10, W_LOW, 'theta 50, low'),
                       (17, W_HIGH, 'theta 85, high')):
        for gain in (2.5, 1.0, -1.0, -6.0):
            print(f'  {name}, gain {gain:+.1f}: {gain_penalty(i, gain, w):.2f}')


def fig_budget():
    bb.CHECK = tuple(range(1, bb.BUDGET + 1))   # record the best-so-far after every evaluation
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.5))
    styles = {'random': ('Random search', ':', C.series[2]), 'es': ('(1+1)-ES', '--', C.series[1]),
              'bo': ('Bayesian optimization', '-', C.series[0])}
    for ax, (fname, f) in zip(axes, (('Ellipsoid', bb.ellipsoid), ('Rastrigin', bb.rastrigin))):
        for m, runner in (('random', bb.run_random), ('es', bb.run_es), ('bo', bb.run_bo)):
            R = np.array([runner(f, np.random.default_rng(s)) for s in range(30)])
            q1, med, q3 = np.percentile(R, [25, 50, 75], axis=0)
            x = np.arange(1, bb.BUDGET + 1)
            lab, ls, col = styles[m]
            ax.fill_between(x, q1, q3, color=col, alpha=0.22, lw=0)
            ax.plot(x, med, ls=ls, color=col, label=lab)
            print(f'  {fname} {m}: median at 25/50/100/200 = '
                  + ', '.join(f'{med[c - 1]:.3g}' for c in (25, 50, 100, 200)))
        ax.set_yscale('log')
        ax.set_title(fname)
        ax.set_xlabel('evaluations')
    axes[0].set_ylabel('best value found (log scale)')
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc='upper center', ncol=3, fontsize=9.5, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    out(fig, 'budget-curves.svg')


if __name__ == '__main__':
    fig_penalty()
    if '--no-budget' not in sys.argv:
        fig_budget()
