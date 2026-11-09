"""Figures and worked numbers for the article simple-genetic-algorithm.

1. roulette-wheel.svg: the roulette wheel of Goldberg's x^2 example (four 5-bit strings),
   with four example spins u = 0.10, 0.35, 0.55, 0.85 (r = u * 1170), which select strings
   1, 2, 2 and 4, the mating pool used in the article. Also prints the cumulative-fitness
   intervals, the distribution of the number of copies each string receives in four
   independent spins (binomial), and the probability of the pool {1, 2, 2, 4}.
2. onemax-runs.svg: the OneMax runs of sga.py Part 3 (L = 100, N = 50, pc = 0.6,
   pm = 0.01, 200 generations, seeds 0..29) for three settings: plain, elitist, and with
   fitness + 100. Panel (a): best string in the population, median and IQR over the 30
   runs, generation by generation. Panel (b): the ratio of the best to the mean fitness as
   selection sees it (including the +100), the expected copies of the best string.
   Prints the medians at a few generations.

Run: python tools/figures/simple-genetic-algorithm.py
"""
import sys
from math import comb, cos, pi, sin
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import sga  # noqa: E402

SLUG = 'simple-genetic-algorithm'
PNG = None
if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
    PNG = Path(sys.argv[1])


def png(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')


# ------------------------------------------------------------------ the wheel

POP = ['01101', '11000', '01000', '10011']
FITS = [int(s, 2) ** 2 for s in POP]
TOTAL = sum(FITS)
SPINS = [0.10, 0.35, 0.55, 0.85]


def pick(r):
    c = 0
    for i, f in enumerate(FITS):
        c += f
        if c > r:
            return i
    return len(FITS) - 1


def wheel_numbers():
    print('Roulette wheel, f(x) = x^2, total', TOTAL)
    c = 0
    for i, (s, f) in enumerate(zip(POP, FITS), 1):
        print(f'  string {i} {s}: interval [{c}, {c + f})  p = {f / TOTAL:.4f}')
        c += f
    for u in SPINS:
        r = u * TOTAL
        print(f'  spin u = {u:.2f}: r = {r:.1f} -> string {pick(r) + 1}')
    print('Copies received in 4 independent spins, P(K = k), k = 0..4:')
    for i, f in enumerate(FITS, 1):
        p = f / TOTAL
        dist = [comb(4, k) * p ** k * (1 - p) ** (4 - k) for k in range(5)]
        print(f'  string {i}: ' + '  '.join(f'{d:.4f}' for d in dist)
              + f'   (mean {4 * p:.4f})')
    p = [f / TOTAL for f in FITS]
    pool = comb(4, 1) * comb(3, 2) * p[0] * p[1] ** 2 * p[3]
    print(f'  probability that the pool is strings 1, 2, 2, 4 in some order: {pool:.4f}')
    print(f'  probability that string 3 is not selected: {(1 - p[2]) ** 4:.4f}')
    print(f'  expected bit flips among 20 bits at pm = 0.001: {20 * 0.001:.3f}')


def wheel_figure():
    fig, ax = new(7, 5.2)
    ax.set_aspect('equal')
    ax.axis('off')
    start = 90.0  # degrees; the wheel is read clockwise from the top
    colors = C.series[:4]
    c = 0
    for i, (s, f, col) in enumerate(zip(POP, FITS, colors)):
        a0 = start - 360 * c / TOTAL
        a1 = start - 360 * (c + f) / TOTAL
        wedge = plt.matplotlib.patches.Wedge((0, 0), 1, a1, a0, facecolor=col, alpha=0.85,
                                             edgecolor=C.bg, linewidth=1.5)
        ax.add_patch(wedge)
        mid = np.radians((a0 + a1) / 2)
        if f / TOTAL > 0.1:
            # the narrow first slot gets a smaller label, nudged off the slot boundary
            small = f / TOTAL < 0.2
            ax.text(0.62 * np.cos(mid) + (0.04 if small else 0), 0.62 * np.sin(mid),
                    f'{i + 1}: {s}\nf = {f}\n{100 * f / TOTAL:.1f}%',
                    ha='center', va='center', fontsize=10 if small else 11, color='white')
        else:
            ax.annotate(f'{i + 1}: {s}, f = {f}, {100 * f / TOTAL:.1f}%',
                        xy=(0.95 * np.cos(mid), 0.95 * np.sin(mid)),
                        xytext=(-2.75, -1.35), fontsize=11, color=C.text,
                        arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
        c += f
    # spins
    for j, u in enumerate(SPINS, 1):
        ang = np.radians(start - 360 * u)
        x0, y0 = 1.04 * np.cos(ang), 1.04 * np.sin(ang)
        x1, y1 = 1.4 * np.cos(ang), 1.4 * np.sin(ang)
        ax.annotate('', xy=(x0, y0), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle='-|>', color=C.text, lw=1.4))
        sel = pick(u * TOTAL) + 1
        ax.text(1.85 * np.cos(ang), 1.65 * np.sin(ang),
                f'spin {j}, r = {u * TOTAL:.1f}\n→ string {sel}',
                ha='center', va='center', fontsize=11, color=C.text)
    ax.plot([0], [0], marker='o', color=C.bg, markersize=4)
    ax.set_xlim(-2.75, 2.75)
    ax.set_ylim(-1.95, 1.95)
    png(fig, 'roulette-wheel.svg')
    save(fig, SLUG, 'roulette-wheel.svg')


# ------------------------------------------------------------------ OneMax runs

SETTINGS = [('plain', 0, False), ('elitist', 0, True), ('fitness + 100', 100, False)]


def onemax():
    L, N, PC, PM, GENS = 100, 50, 0.6, 0.01, 200
    out = {}
    for name, shift, elit in SETTINGS:
        fit = (lambda s: sum(s)) if shift == 0 else (lambda s: sum(s) + 100)
        best, ratio = [], []
        for seed in range(30):
            _, _, hist = sga.sga(fit, L, N, PC, PM, GENS, seed, elitism=elit)
            best.append([b - shift for b, _ in hist])
            ratio.append([b / m for b, m in hist])
        out[name] = (np.array(best, float), np.array(ratio, float))
    print('\nOneMax, pm = 0.01: median [Q1, Q3] of best in population; median max/mean ratio')
    for name in out:
        b, r = out[name]
        for g in (0, 10, 25, 50, 100, 200):
            q1, m, q3 = np.percentile(b[:, g], [25, 50, 75])
            print(f'  {name:14s} gen {g:3d}: best {m:5.1f} [{q1:5.1f}, {q3:5.1f}]  '
                  f'ratio {np.median(r[:, g]):.3f}')
    b, r = out['plain']
    means = b[:, -1] / r[:, -1]
    print(f'  plain, final generation: median population mean {np.median(means):.2f}; '
          f'mutation drift at that mean 0.01 * (100 - 2 * 62) = {0.01 * (100 - 2 * 62):.2f}')
    fig, (a1, a2) = new(7, 3.6, ncols=2)
    gens = np.arange(201)
    styles = ['-', '--', ':']
    for (name, _, _), col, ls in zip(SETTINGS, C.series, styles):
        b, r = out[name]
        q1, m, q3 = np.percentile(b, [25, 50, 75], axis=0)
        a1.fill_between(gens, q1, q3, color=col, alpha=0.2, linewidth=0)
        a1.plot(gens, m, color=col, ls=ls)
        a2.plot(gens, np.median(r, axis=0), color=col, ls=ls)
    a1.text(200, 91, 'elitist', color=C.series[1], ha='right', va='bottom')
    a1.text(200, 73, 'plain', color=C.series[0], ha='right', va='bottom')
    a1.text(200, 56, 'fitness + 100', color=C.series[2], ha='right', va='bottom')
    a1.set_xlabel('generation')
    a1.set_ylabel('ones in best string')
    a1.set_title('(a) best in population', loc='left')
    a1.set_ylim(48, 100)
    a2.set_xlabel('generation')
    a2.set_ylabel('$f_{\\max} / \\bar{f}$')
    a2.set_title('(b) expected copies of the best', loc='left')
    a2.set_ylim(0.98, 1.3)
    a2.text(200, 1.185, 'elitist', color=C.series[1], ha='right', fontsize=11)
    a2.text(200, 1.095, 'plain', color=C.series[0], ha='right', fontsize=11)
    a2.text(60, 1.02,'fitness + 100', color=C.series[2], fontsize=11)
    fig.tight_layout()
    png(fig, 'onemax-runs.svg')
    save(fig, SLUG, 'onemax-runs.svg')


if __name__ == '__main__':
    wheel_numbers()
    wheel_figure()
    if "--no-onemax" not in sys.argv: onemax()
