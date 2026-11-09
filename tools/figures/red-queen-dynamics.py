"""Figures for the article red-queen-dynamics.

Data: red_queen.py (rerun here: 30 seeds per game, a few seconds) and
data/red_queen_two_pop.json from red_queen_extra.py.

  lotka-volterra.svg   phase portrait of the article's Lotka-Volterra system for the starts
                       (10, 5), (15, 8), (19, 10), and the time series from (10, 5)
  relative-absolute.svg  per generation, median and interquartile band over 30 runs: the best
                       subjective fitness (what the algorithm sees) and the external measure
                       (mean genome value; exploitability of the mean strategy) for the arms
                       race and rock-paper-scissors
  two-populations.svg  red_queen_extra.py part 1: the two populations' mean values and the
                       hosts' mean relative fitness, engaged and disengaged starts
  rps-simplex.svg      seed 0: the mean strategy of the rock-paper-scissors population near
                       the centre of the simplex, and its three shares, generations 200 to 299
  ciao.svg             seed 0: CIAO matrices of both games (all 300 generations) and of
                       rock-paper-scissors for generations 220 to 299

Run: python tools/figures/red-queen-dynamics.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
EVO = HERE.parent / 'experiments' / 'evolution'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVO))
from wikifig import plt, C, new, save  # noqa: E402
import red_queen as rq  # noqa: E402

SLUG = 'red-queen-dynamics'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def lotka_volterra():
    dt, T = 0.01, 20.0
    steps = int(T / dt)
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.6), gridspec_kw={'width_ratios': [1, 1.25]})
    for k, start in enumerate(((10, 5), (15, 8), (19, 10))):
        tr = rq.rk4(start, dt, steps)
        a.plot(tr[:, 0], tr[:, 1], color=C.series[k], lw=1.8, ls=['-', '--', '-.'][k])
        a.plot(*start, 'o', color=C.series[k], ms=5)
    a.plot(20, 10, '+', color=C.text, ms=10, mew=1.8)
    a.text(28, 9.4, 'equilibrium\n(20, 10)', fontsize=9, color=C.text)
    a.text(10, 5 - 1.6, 'start (10, 5)', fontsize=9, color=C.series[0], ha='center')
    a.set_xlabel('prey x')
    a.set_ylabel('predators y')
    a.set_title('orbits are closed', fontsize=10.5)
    tr = rq.rk4((10, 5), dt, steps)
    t = np.arange(steps + 1) * dt
    b.plot(t, tr[:, 0], color=C.series[0], lw=1.8, label='prey x')
    b.plot(t, tr[:, 1], color=C.series[1], lw=1.8, ls='--', label='predators y')
    b.set_xlabel('time')
    b.set_ylabel('population')
    b.set_title('from (10, 5): predator peaks lag prey peaks', fontsize=10.5)
    b.legend(fontsize=9, loc='upper right')
    b.set_ylim(0, 50)
    fig.tight_layout()
    out(fig, 'lotka-volterra.svg')


def runs():
    return {game: [rq.run(game, s) for s in range(30)] for game in ('arms', 'rps')}


def band(ax, x, A, col, ls, lab=None):
    q1, m, q3 = np.percentile(A, [25, 50, 75], axis=0)
    ax.fill_between(x, q1, q3, color=col, alpha=0.15, lw=0)
    ax.plot(x, m, color=col, ls=ls, lw=1.8, label=lab)


def relative_absolute(R):
    g = np.arange(rq.G)
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 4.8), sharex=True)
    for col, game, title in ((0, 'arms', 'arms race (larger number wins)'),
                             (1, 'rps', 'rock-paper-scissors')):
        best = np.array([r['best'] for r in R[game]])
        ext = np.array([r['ext'] for r in R[game]])
        band(axes[0, col], g, best, C.series[1], '-')
        band(axes[1, col], g, ext, C.series[0], '--')
        axes[0, col].set_title(title, fontsize=10.5)
        print(f'  {game}: median best fitness g100-299 {np.median(best[:, 100:].mean(axis=1)):.3f}; '
              f'external at 299 {np.median(ext[:, -1]):.3f}')
    axes[0, 0].set_ylabel("champion's fitness\n(what the algorithm sees)")
    axes[1, 0].set_ylabel('mean genome value\n(external)')
    axes[1, 1].set_ylabel('exploitability of the\nmean strategy (external)')
    axes[0, 0].set_ylim(0, 1.05)
    axes[0, 1].set_ylim(0, 0.3)
    axes[1, 1].set_ylim(0, 0.6)
    for ax in axes[1]:
        ax.set_xlabel('generation')
    fig.tight_layout()
    out(fig, 'relative-absolute.svg')


def two_populations():
    d = json.loads((EVO / 'data' / 'red_queen_two_pop.json').read_text())
    g = np.arange(len(d['engaged']['host_mean']['median']))
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 4.8), sharex=True)
    for col, cond, title in ((0, 'engaged', 'start level: an arms race'),
                             (1, 'disengaged', 'parasites start far ahead')):
        ax = axes[0, col]
        for k, (key, lab, ls) in enumerate((('host_mean', 'hosts', '-'), ('para_mean', 'parasites', '--'))):
            s = d[cond][key]
            ax.fill_between(g, s['q1'], s['q3'], color=C.series[k], alpha=0.15, lw=0)
            ax.plot(g, s['median'], color=C.series[k], ls=ls, lw=1.8, label=lab)
        ax.set_title(title, fontsize=10.5)
        ax.legend(fontsize=9, loc='upper left')
        s = d[cond]['host_fit']
        ax = axes[1, col]
        ax.fill_between(g, s['q1'], s['q3'], color=C.series[2], alpha=0.15, lw=0)
        ax.plot(g, s['median'], color=C.series[2], lw=1.8)
        ax.axhline(0.5, color=C.muted, lw=1, ls=':')
        ax.set_ylim(-0.03, 1.03)
        ax.set_xlabel('generation')
    axes[0, 0].set_ylabel('mean value (absolute)')
    axes[1, 0].set_ylabel("hosts' mean relative\nfitness")
    axes[0, 1].set_ylim(-0.5, 5)
    fig.tight_layout()
    out(fig, 'two-populations.svg')


def to_xy(p):
    # rock at the bottom left, paper at the bottom right, scissors at the top
    corners = np.array([[0.0, 0.0], [1.0, 0.0], [0.5, math.sqrt(3) / 2]])
    return np.asarray(p) @ corners


def rps_simplex(R):
    r = R['rps'][0]
    m = r['means']
    xy = to_xy(m)
    c = to_xy((1 / 3, 1 / 3, 1 / 3))
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.6), gridspec_kw={'width_ratios': [1, 1.3]})
    seg = xy[200:300]
    a.plot(seg[:, 0], seg[:, 1], color=C.series[1], lw=1.2, alpha=0.9)
    for i in range(205, 296, 9):
        a.annotate('', xy=xy[i + 1], xytext=xy[i],
                   arrowprops=dict(arrowstyle='-|>', color=C.series[1], lw=1.2, mutation_scale=10))
    a.plot(*c, '*', color='white', ms=12, mec=C.bg)
    # directions of the three pure strategies from the centre
    for name, p in (('toward rock', (1, 0, 0)), ('toward paper', (0, 1, 0)), ('toward scissors', (0, 0, 1))):
        v = to_xy(p) - c
        v = v / np.linalg.norm(v)
        a.annotate('', xy=c + 0.2 * v, xytext=c + 0.155 * v,
                   arrowprops=dict(arrowstyle='-|>', color=C.muted, lw=1))
        a.text(*(c + 0.23 * v), name, ha='center', va='center', fontsize=9, color=C.muted)
    a.set_xlim(c[0] - 0.29, c[0] + 0.29)
    a.set_ylim(c[1] - 0.27, c[1] + 0.27)
    a.set_aspect('equal')
    a.axis('off')
    a.set_title('mean strategy, generations 200 to 299', fontsize=10)
    g = np.arange(200, 300)
    for k, (name, ls) in enumerate((('rock', '-'), ('paper', '--'), ('scissors', '-.'))):
        b.plot(g, m[200:300, k], color=C.series[k], ls=ls, lw=1.7, label=name)
    b.legend(loc='upper center', ncol=3, fontsize=9, borderaxespad=0.1)
    b.axhline(1 / 3, color=C.muted, lw=1, ls=':')
    b.set_ylim(0.1, 0.68)
    b.set_xlabel('generation')
    b.set_ylabel('share in the mean strategy')
    b.set_title('rock, then paper, then scissors', fontsize=10)
    fig.tight_layout()
    print(f'  rps seed 0 turns: {rq.turns(m):.2f}')
    out(fig, 'rps-simplex.svg')


def ciao(R):
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list('div', [C.series[1], C.surface2, C.series[0]])
    cmap.set_bad(alpha=0)
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 3.0))
    panels = ((axes[0], 'arms', 0, rq.G, 'arms race'),
              (axes[1], 'rps', 0, rq.G, 'rock-paper-scissors'),
              (axes[2], 'rps', 220, rq.G, 'rock-paper-scissors, zoom'))
    for ax, game, lo, hi, title in panels:
        full = R[game][0]['full'][lo:hi, lo:hi]
        M = np.where(np.tri(hi - lo, dtype=bool), full, np.nan)
        im = ax.imshow(M, origin='lower', cmap=cmap, vmin=-0.3, vmax=0.3, interpolation='nearest',
                       extent=(lo - 0.5, hi - 0.5, lo - 0.5, hi - 0.5))
        ax.set_title(title, fontsize=10)
        ax.set_xlabel('ancestor generation h')
        ax.grid(False)
    axes[0].set_ylabel('current generation g')
    cb = fig.colorbar(im, ax=list(axes), fraction=0.025, pad=0.02)
    cb.set_label('score of champion g\nagainst champion h', fontsize=9)
    cb.set_ticks([-0.3, 0, 0.3])
    cb.set_ticklabels(['-0.3 or less', '0', '0.3 or more'])
    out(fig, 'ciao.svg')


if __name__ == '__main__':
    lotka_volterra()
    R = runs()
    relative_absolute(R)
    two_populations()
    rps_simplex(R)
    ciao(R)
