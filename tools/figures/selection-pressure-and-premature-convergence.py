"""Figures and worked numbers for the article selection-pressure-and-premature-convergence.

1. Prints the comparison table: expected copies of four individuals with fitness 1, 2, 3, 4
   and with fitness 101..104 under fitness-proportional selection, sigma scaling (c = 2,
   population standard deviation), linear ranking (s = 1.5 and 2), binary tournament (with
   replacement) and truncation (T = 0.5). Also the steps of the mean-gain calculation.
2. sampling.svg: independent spins against stochastic universal sampling on the expected
   copies of Goldberg's x^2 population (strings 1..4 expect 0.578, 1.969, 0.219, 1.234),
   with the spins u = 0.10, 0.35, 0.55, 0.85 used in the simple-genetic-algorithm article
   and an SUS offset of 0.4 (pointers 0.4, 1.4, 2.4, 3.4). Prints the distribution of
   copies under each sampler.
3. copies-by-rank.svg: expected copies against rank in a population of n = 100 with one
   individual per fitness class i/n (i = 1..n), for proportional selection on f = i/n and
   on f = 1 + i/n, linear ranking s = 1.5, tournaments k = 2 and 4, and truncation T = 0.5.
   Tournament (with replacement): n ((i/n)^k - ((i-1)/n)^k).
4. takeover-curves.svg: proportion of the best class against generation, n = 100,
   deterministic recursion (lines) and the median over the 30 seeded runs of takeover.py
   in which the best survived (markers), for tournament k = 2 and 4, linear ranking s = 1.5
   and proportional selection with SUS. Also prints the steps of the tournament takeover
   derivation for n = 100 and k = 2.

Run: python tools/figures/selection-pressure-and-premature-convergence.py [png dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import takeover as tk  # noqa: E402

SLUG = 'selection-pressure-and-premature-convergence'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def png(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')


def fmt(xs):
    return ', '.join(f'{x:.3f}' for x in xs)


# ------------------------------------------------------------ 1. the table

def schemes_table():
    print('1. Expected copies, four individuals')
    for shift in (0, 100):
        f = np.array([1, 2, 3, 4], float) + shift
        n = len(f)
        mean, sd = f.mean(), f.std()  # population standard deviation
        prop = n * f / f.sum()
        fs = np.maximum(f - (mean - 2 * sd), 0)
        sigma = n * fs / fs.sum()
        print(f'  fitness {f.astype(int).tolist()}: mean {mean}, sd {sd:.4f}, '
              f'sigma-scaled values {fmt(fs)}')
        print(f'    proportional     {fmt(prop)}')
        print(f'    sigma scaling    {fmt(sigma)}')
        sel_mean = (f ** 2).sum() / f.sum()
        print(f'    mean after proportional selection sum f^2 / sum f = {sel_mean:.4f}; '
              f'mean + var/mean = {mean + sd ** 2 / mean:.4f}; gain / sd = {sd / mean:.4f}')
    r = np.arange(4)
    for s in (1.5, 2.0):
        p = (2 - s) / 4 + 2 * r * (s - 1) / (4 * 3)
        print(f'    ranking s = {s}  {fmt(4 * p)}')
    i = np.arange(1, 5)
    print(f'    tournament k = 2 {fmt(4 * ((i / 4) ** 2 - ((i - 1) / 4) ** 2))}')
    print(f'    tournament k = 3 {fmt(4 * ((i / 4) ** 3 - ((i - 1) / 4) ** 3))}')
    print('    truncation T = 0.5  0, 0, 2, 2')


# ------------------------------------------------------------ 2. sampling

EXP = np.array([169, 576, 64, 361]) * 4 / 1170
SPINS = np.array([0.10, 0.35, 0.55, 0.85]) * 4
SUS0 = 0.4


def which(x):
    return int(np.searchsorted(np.cumsum(EXP), x, side='right'))


def sampling():
    print('\n2. Sampling the x^2 population; expected copies', fmt(EXP))
    print('   independent spins at', fmt(SPINS), '->', [which(x) + 1 for x in SPINS])
    ptr = SUS0 + np.arange(4)
    print('   SUS pointers at', fmt(ptr), '->', [which(x) + 1 for x in ptr])
    print('   SUS distribution of copies: string i gets floor(e) or floor(e)+1, '
          'P(ceil) = e - floor(e)')
    for k, e in enumerate(EXP, 1):
        print(f'     string {k}: e = {e:.3f}: P({math.floor(e)}) = {1 - (e - math.floor(e)):.3f}, '
              f'P({math.floor(e) + 1}) = {e - math.floor(e):.3f}')
    # check by enumerating the offset
    us = (np.arange(100000) + 0.5) / 100000
    counts = np.array([[sum(which(u + j) == k for j in range(4)) for k in range(4)]
                       for u in us[::100]])
    print('   check over 1000 offsets, mean copies:', fmt(counts.mean(axis=0)))

    fig, axes = new(7, 3.8, nrows=2, sharex=True)
    cum = np.concatenate([[0], np.cumsum(EXP)])
    rows = [('independent spins', SPINS), ('SUS, one spin', SUS0 + np.arange(4))]
    for ax, (title, marks) in zip(axes, rows):
        for k in range(4):
            ax.barh(0, EXP[k], left=cum[k], height=1.0, color=C.series[k], alpha=0.85,
                    edgecolor=C.bg, linewidth=1.5)
            if EXP[k] > 0.4:
                ax.text(cum[k] + EXP[k] / 2, 0, f'string {k + 1}\n{EXP[k]:.2f}', ha='center',
                        va='center', fontsize=11, color='white')
            else:
                ax.text(cum[k] + EXP[k] / 2, 0.6, f'string {k + 1}: {EXP[k]:.2f}',
                        ha='center', va='bottom', fontsize=11, color=C.text)
        for x in marks:
            ax.annotate('', xy=(x, -0.52), xytext=(x, -1.05),
                        arrowprops=dict(arrowstyle='-|>', color=C.text, lw=1.4))
        ax.set_ylim(-1.1, 1.15)
        ax.set_yticks([])
        ax.grid(False)
        ax.spines['left'].set_visible(False)
        ax.set_title(title, loc='left', fontsize=11)
    axes[1].set_xlim(0, 4)
    axes[1].set_xticks([0, 1, 2, 3, 4])
    axes[1].set_xlabel('cumulative expected copies')
    fig.tight_layout()
    png(fig, 'sampling.svg')
    save(fig, SLUG, 'sampling.svg')


# ------------------------------------------------------------ 3. copies by rank

def copies_by_rank():
    n = 100
    i = np.arange(1, n + 1)
    curves = [
        ('proportional, f = i/n', 2 * i / (n + 1), '-'),
        ('proportional, f = 1 + i/n', n * (1 + i / n) / (1 + i / n).sum(), '--'),
        ('ranking, s = 1.5', n * tk.ranking_probs(n, 1.5), '-.'),
        ('tournament, k = 2', n * ((i / n) ** 2 - ((i - 1) / n) ** 2), ':'),
        ('tournament, k = 4', n * ((i / n) ** 4 - ((i - 1) / n) ** 4), (0, (5, 1, 1, 1))),
        ('truncation, T = 0.5', np.where(i > n / 2, 2.0, 0.0), (0, (1, 1))),
    ]
    print('\n3. Expected copies of the best (rank n) and the median individual (rank 50), n = 100')
    for name, y, _ in curves:
        print(f'   {name:28s} best {y[-1]:.3f}  rank 50 {y[49]:.3f}  worst {y[0]:.4f}')
    fig, ax = new(7, 4.2)
    for (name, y, ls), col in zip(curves, C.series):
        ax.plot(i, y, color=col, ls=ls, lw=2 if name.startswith('trunc') is False else 1.8,
                drawstyle='steps-mid' if name.startswith('trunc') else 'default')
    ax.text(101, 2.12, 'proportional, f = i/n,\nand tournament, k = 2', color=C.text,
            va='center', fontsize=11)
    ax.text(101, 1.55, 'ranking, s = 1.5', color=C.series[2], va='center', fontsize=11)
    ax.text(101, 1.27, 'proportional, f = 1 + i/n', color=C.series[1], va='center', fontsize=11)
    ax.text(101, 3.94, 'tournament, k = 4', color=C.series[4], va='center', fontsize=11)
    ax.text(52, 2.25, 'truncation, T = 0.5', color=C.series[5], va='bottom', fontsize=11)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 4.1)
    ax.set_xlabel('rank i (1 = worst, 100 = best)')
    ax.set_ylabel('expected copies')
    fig.tight_layout()
    png(fig, 'copies-by-rank.svg')
    save(fig, SLUG, 'copies-by-rank.svg')


# ------------------------------------------------------------ 4. takeover curves

def trajectory(n, scheme, seed):
    rng = np.random.default_rng(seed)
    pop = np.arange(1, n + 1)
    props = [1 / n]
    while True:
        pop = pop[tk.select(pop, scheme, rng)]
        best = int(np.sum(pop == n))
        props.append(best / n)
        if best == 0:
            return None
        if best >= n - 1:
            return props


def recursion_curve(n, scheme, tmax):
    name, p = scheme
    if name == 'roulette-SUS':
        logs = np.log(np.arange(1, n + 1))
        return [math.exp(t * logs[-1] - np.logaddexp.reduce(t * logs)) for t in range(tmax + 1)]
    P, out = 1 / n, [1 / n]
    for _ in range(tmax):
        if name == 'rank':
            P = P * (p - (p - 1) * P)
        elif name == 'tourn':
            P = 1 - (1 - P) ** p
        out.append(P)
    return out


def takeover_curves():
    n = 100
    print('\n4. Tournament takeover derivation, n = 100, k = 2')
    Q0 = 1 - 1 / n
    target = 1 / n
    t_exact = math.log(math.log(target) / math.log(Q0)) / math.log(2)
    t_approx = (math.log(n) + math.log(math.log(n))) / math.log(2)
    print(f'   Q_t = Q_0^(k^t); exact solution of Q_0^(2^t) = 1/n: t = {t_exact:.3f}; '
          f'approximation (ln n + ln ln n)/ln 2 = {t_approx:.3f}')
    print(f'   -ln(1 - 1/n) = {-math.log(Q0):.5f} vs 1/n = {1 / n:.5f}')
    for t in range(0, 11):
        print(f'   t = {t:2d}: P_t = {1 - Q0 ** (2 ** t):.4f}')
    schemes = [(('tourn', 2), 'tournament, k = 2'), (('tourn', 4), 'tournament, k = 4'),
               (('rank', 1.5), 'ranking, s = 1.5'), (('roulette-SUS', None), 'proportional, SUS')]
    markers = ['o', 's', '^', 'D']
    fig, ax = new(7, 4.0)
    for (scheme, name), col, mk in zip(schemes, C.series, markers):
        runs = [trajectory(n, scheme, s) for s in tk.SEEDS]
        runs = [r for r in runs if r is not None]
        tmax = max(len(r) for r in runs) - 1
        mat = np.array([r + [r[-1]] * (tmax + 1 - len(r)) for r in runs])
        med = np.median(mat, axis=0)
        rec = recursion_curve(n, scheme, tmax)
        t = np.arange(tmax + 1)
        ax.plot(t + 1, rec, color=col, lw=1.6)
        step = 1 if tmax < 40 else max(1, tmax // 25)
        sel = np.unique(np.concatenate([np.arange(0, tmax + 1, step), [tmax]]))
        ax.plot(t[sel] + 1, med[sel], ls='none', marker=mk, color=col, markersize=5,
                markerfacecolor='none')
        print(f'   {name}: {len(runs)} surviving runs, median proportion at t = 5: '
              f'{med[min(5, tmax)]:.3f}, recursion {rec[min(5, tmax)]:.3f}')
    ax.set_xscale('log')
    ax.set_xlabel('generation t + 1 (log scale)')
    ax.set_ylabel('proportion of best class')
    ax.annotate('k = 4', xy=(4.5, 0.75), xytext=(2.0, 0.8), color=C.series[1], fontsize=11, va='center', arrowprops=dict(arrowstyle='-', color=C.series[1], lw=0.8))
    ax.annotate('k = 2', xy=(7.2, 0.55), xytext=(2.0, 0.6), color=C.series[0], fontsize=11, va='center', arrowprops=dict(arrowstyle='-', color=C.series[0], lw=0.8))
    ax.text(14, 0.45, 'ranking\ns = 1.5', color=C.series[2], ha='left', fontsize=11)
    ax.text(65, 0.6, 'proportional,\nSUS', color=C.series[3], ha='right', fontsize=11)
    ax.text(800, 0.04, 'lines: expected-proportion recursion\nmarkers: median of simulated runs',
            color=C.muted, fontsize=11, va='bottom', ha='right')
    ax.set_ylim(0, 1.02)
    fig.tight_layout()
    png(fig, 'takeover-curves.svg')
    save(fig, SLUG, 'takeover-curves.svg')


if __name__ == '__main__':
    schemes_table()
    sampling()
    copies_by_rank()
    takeover_curves()
