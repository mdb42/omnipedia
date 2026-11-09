"""Figures for /wiki/fitness-landscapes.

Data come from tools/experiments/evolution/landscape_structure.py and landscapes.py.
The two-dimensional example is defined here and its numbers are printed.

    python tools/figures/fitness-landscapes.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))

from wikifig import plt, C, new, save  # noqa: E402
import landscape_structure as ls  # noqa: E402
from landscapes import nk_table  # noqa: E402

SLUG = 'fitness-landscapes'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# ---------------------------------------------------------------------------
# A two-dimensional landscape: three Gaussian hills of different heights and widths.
HILLS = [  # (x, y, height, width)
    (0.25, 0.70, 1.00, 0.16),
    (0.72, 0.30, 0.80, 0.12),
    (0.75, 0.80, 0.55, 0.09),
]
G = 201


def surface(x, y):
    return sum(h * np.exp(-((x - a) ** 2 + (y - b) ** 2) / (2 * w ** 2)) for a, b, h, w in HILLS)


def basins():
    """Steepest ascent on the G x G grid (8-neighbourhood); label each cell by the peak it reaches."""
    xs = np.linspace(0, 1, G)
    X, Y = np.meshgrid(xs, xs)
    Z = surface(X, Y)
    nxt = np.arange(G * G).reshape(G, G)
    best = Z.copy()
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di == dj == 0:
                continue
            sh = np.full_like(Z, -np.inf)
            si = slice(max(di, 0), G + min(di, 0))
            ti = slice(max(-di, 0), G + min(-di, 0))
            sj = slice(max(dj, 0), G + min(dj, 0))
            tj = slice(max(-dj, 0), G + min(-dj, 0))
            sh[ti, tj] = Z[si, sj]
            idx = np.arange(G * G).reshape(G, G)
            shi = np.full((G, G), -1)
            shi[ti, tj] = idx[si, sj]
            better = sh > best
            best = np.where(better, sh, best)
            nxt = np.where(better, shi, nxt)
    flat = nxt.ravel()
    lab = flat.copy()
    for _ in range(2 * G):
        lab = flat[lab]
    peaks = sorted(set(lab.tolist()), key=lambda i: -Z.ravel()[i])
    label = np.array([peaks.index(v) for v in lab]).reshape(G, G)
    return X, Y, Z, label, peaks, nxt


def fig_contour():
    X, Y, Z, label, peaks, nxt = basins()
    fig, ax = new(5.6, 5.0)
    for k in range(len(peaks)):
        ax.contourf(X, Y, (label == k).astype(float), levels=[0.5, 1.5], colors=[C.series[k]], alpha=0.13)
    cs = ax.contour(X, Y, Z, levels=np.arange(0.1, 1.0, 0.1), colors=C.muted, linewidths=0.8)
    ax.clabel(cs, fmt='%.1f', fontsize=8.5, colors=C.muted)
    ax.contour(X, Y, label, levels=[0.5, 1.5], colors=C.text, linewidths=1.2, linestyles='--')
    marks = ['*', 'o', 's']
    for k, pi in enumerate(peaks):
        i, j = divmod(pi, G)
        ax.plot(X[i, j], Y[i, j], marker=marks[k], ms=14 if k == 0 else 10, color=C.series[k],
                mec=C.bg, ls='none')
        name = ['global peak', 'local peak', 'local peak'][k]
        ax.text(X[i, j] + 0.03, Y[i, j] + 0.035, f'{name}\n{Z[i, j]:.2f}', color=C.text, fontsize=9.5)
    # a few ascent paths
    starts = [(0.05, 0.05), (0.55, 0.55), (0.95, 0.55), (0.45, 0.15), (0.9, 0.98), (0.1, 0.98)]
    for sx, sy in starts:
        i, j = int(round(sy * (G - 1))), int(round(sx * (G - 1)))
        path = [(i, j)]
        cur = i * G + j
        while nxt.ravel()[cur] != cur:
            cur = nxt.ravel()[cur]
            path.append(divmod(cur, G))
        py, px = zip(*path)
        ax.plot(np.array(px) / (G - 1), np.array(py) / (G - 1), color=C.text, lw=1.3)
        ax.plot(sx, sy, marker='o', ms=4.5, color=C.text, ls='none')
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect('equal')
    ax.set_xlabel('x₁')
    ax.set_ylabel('x₂')
    ax.grid(False)
    shares = [(label == k).mean() for k in range(len(peaks))]
    print('2-D example: peaks', [(round(float(X.ravel()[p]), 3), round(float(Y.ravel()[p]), 3),
                                  round(float(Z.ravel()[p]), 3)) for p in peaks],
          'basin shares', [round(float(s), 3) for s in shares],
          'P(global within r restarts) r=1..5', [round(1 - (1 - float(shares[0])) ** r, 3) for r in range(1, 6)])
    out(fig, 'contour-basins.svg')


# ---------------------------------------------------------------------------
def fig_trap_cube():
    n = 4
    pts = list(range(2 ** n))
    ones = [bin(x).count('1') for x in pts]
    onemax = ones
    trap = [o + (n + 1) * (x == 0) for x, o in zip(pts, ones)]
    fig, axes = new(7, 3.9, ncols=2, sharey=True)
    for ax, f, title in zip(axes, (onemax, trap), ('OneMax', 'Trap')):
        # x: number of ones, jitter within a level so the strings are separate
        xpos = {}
        for lev in range(n + 1):
            members = [x for x in pts if ones[x] == lev]
            for r, x in enumerate(members):
                xpos[x] = lev + (r - (len(members) - 1) / 2) * 0.16
        for x in pts:
            for i in range(n):
                y = x ^ (1 << i)
                if y > x:
                    better, worse = (y, x) if f[y] > f[x] else (x, y)
                    ax.annotate('', xy=(xpos[better], f[better]), xytext=(xpos[worse], f[worse]),
                                arrowprops=dict(arrowstyle='-|>', color=C.muted, lw=0.8, alpha=0.7,
                                                shrinkA=5, shrinkB=5))
        for x in pts:
            loc = all(f[x] >= f[x ^ (1 << i)] for i in range(n))
            glob = f[x] == max(f)
            col = C.series[1] if loc else C.series[0]
            ax.plot(xpos[x], f[x], marker='*' if glob else ('D' if loc else 'o'), ms=13 if glob else 7,
                    color=col, mec=C.bg, ls='none', zorder=3)
            if loc:
                ax.text(xpos[x] + 0.15, f[x] + 0.12, format(x, '04b') + (' (global)' if glob else ' (local)'),
                        fontsize=9.5, color=C.text)
        # steepest-ascent basin of the global optimum (ties to the lowest bit)
        def climb(x):
            while True:
                nb = max(range(n), key=lambda i: (f[x ^ (1 << i)], -i))
                if f[x ^ (1 << nb)] <= f[x]:
                    return x
                x ^= 1 << nb
        g = max(pts, key=lambda x: f[x])
        print(title, 'steepest-ascent basin of the global optimum:',
              [format(x, '04b') for x in pts if climb(x) == g])
        ax.set_title(title)
        ax.set_xlabel('number of ones')
        ax.set_xticks(range(n + 1))
    axes[0].set_ylabel('fitness')
    axes[0].set_ylim(-0.4, 5.8)
    fig.tight_layout()
    out(fig, 'trap-cube.svg')


# ---------------------------------------------------------------------------
def fig_nk_sweep():
    N = 16
    rows = ls.nk_sweep(N)
    K = np.array([r[0] for r in rows])
    c = np.array([r[1] for r in rows])
    rho = np.array([r[2] for r in rows])
    fig, (a1, a2) = new(7, 3.5, ncols=2)
    a1.fill_between(K, c[:, 1], c[:, 2], color=C.series[0], alpha=0.25, lw=0)
    a1.plot(K, c[:, 0], marker='o', ms=4.5, color=C.series[0])
    a1.axhline(2 ** N / (N + 1), color=C.series[1], ls='--', lw=1.3)
    a1.text(0.3, 2 ** N / (N + 1) * 1.25, 'random: 2¹⁶/17 ≈ 3,855', color=C.series[1], fontsize=9.5)
    a1.set_yscale('log')
    a1.set_xlabel('K')
    a1.set_ylabel('local optima (of 65,536 points)')
    a2.plot(K, rho[:, 0], marker='o', ms=4.5, color=C.series[0], ls='none', label='measured')
    kk = np.linspace(0, 15, 100)
    a2.plot(kk, 1 - (kk + 1) / N, color=C.series[1], ls='--', lw=1.3)
    kint = np.arange(16)
    a2.plot(kint, [ls.rho1(N, k) for k in kint], color=C.series[2], lw=1.3)
    a2.text(9.0, 0.6, 'measured\n(median of 30)', color=C.series[0], fontsize=9.5)
    a2.text(5.2, 0.8, '1 − (K+1)/N', color=C.series[1], fontsize=9.5)
    a2.text(0.6, 0.47, 'with the\nwithin-table\ncorrection', color=C.series[2], fontsize=9.5)
    a2.set_xlabel('K')
    a2.set_ylabel('one-step correlation ρ(1)')
    a2.set_ylim(-0.03, 1.0)
    fig.tight_layout()
    out(fig, 'nk-sweep.svg')


def fig_fdc_scatter():
    n = 16
    xs = np.arange(2 ** n)
    bits = (xs[:, None] >> np.arange(n)) & 1
    ones = bits.sum(1)
    blocks = sum((bits[:, 4 * j:4 * j + 4].sum(1) == 4).astype(int) for j in range(4))
    panels = [('OneMax', ones.astype(float), n - ones), ('Blocks of 4', blocks.astype(float), n - ones)]
    for K in (2, 15):
        table, b = nk_table(16, K, np.random.default_rng(300 + K))
        best = int(np.argmax(table))
        panels.append((f'NK, K = {K}', table, (b ^ ((best >> np.arange(16)) & 1)).sum(1)))
    rng = np.random.default_rng(1)
    fig, axes = new(7, 5.2, nrows=2, ncols=2)
    for ax, (name, f, d) in zip(axes.ravel(), panels):
        r = np.corrcoef(f, d)[0, 1]
        jitter = rng.uniform(-0.3, 0.3, len(f))
        yj = f + (rng.uniform(-0.25, 0.25, len(f)) if name in ('OneMax', 'Blocks of 4') else 0)
        ax.scatter(d + jitter, yj, s=1.5, color=C.series[0], alpha=0.25, lw=0)
        means = [f[d == k].mean() for k in range(n + 1) if (d == k).any()]
        ax.plot([k for k in range(n + 1) if (d == k).any()], means, color=C.series[1], lw=2)
        ax.set_title(f'{name}: FDC = {r:+.3f}', fontsize=11)
        ax.set_xlim(-0.6, 16.6)
    for ax in axes[1]:
        ax.set_xlabel('Hamming distance to optimum')
    for ax in axes[:, 0]:
        ax.set_ylabel('fitness')
    fig.tight_layout()
    out(fig, 'fdc-scatter.svg')


def fig_blocks_trace():
    it, neu, acc, hist = ls.blocks_run(900, trace=True)
    # replay to get every accepted move with its fitness and distance from the start
    rng = np.random.default_rng(900)
    n, k = 32, 4
    x = rng.integers(0, 2, n)
    x0 = x.copy()
    f = lambda v: int((v.reshape(-1, k).sum(1) == k).sum())
    fx, t = f(x), 0
    moves = []
    while fx < n // k:
        y = x ^ (rng.random(n) < 1 / n)
        t += 1
        fy = f(y)
        if fy >= fx:
            if (y != x).any():
                moves.append((t, fy, fy == fx, int((y != x0).sum())))
            x, fx = y, fy
    fig, (a1, a2) = new(7, 4.2, nrows=2, sharex=True, gridspec_kw={'height_ratios': [1.3, 1]})
    T = [0] + [m[0] for m in moves] + [t]
    F = [f(x0)] + [m[1] for m in moves] + [moves[-1][1]]
    a1.step(T, F, where='post', color=C.series[0])
    a1.set_ylabel('complete blocks')
    a1.set_yticks(range(0, 9, 2))
    D = [0] + [m[3] for m in moves]
    a2.plot([m[0] for m in moves if m[2]], [m[3] for m in moves if m[2]], 'o', ms=3, color=C.series[1],
            label='neutral move accepted')
    a2.plot([m[0] for m in moves if not m[2]], [m[3] for m in moves if not m[2]], 'D', ms=6,
            color=C.series[2], label='improvement')
    a2.set_ylabel('distance from start')
    a2.set_xlabel('iteration')
    a2.legend(loc='lower right', fontsize=9.5)
    fig.tight_layout()
    print(f'blocks trace: {t} iterations, {len(moves)} accepted moves, '
          f'{sum(m[2] for m in moves)} neutral; final distance from start {D[-1]}')
    out(fig, 'blocks-trace.svg')


if __name__ == '__main__':
    fig_contour()
    fig_trap_cube()
    fig_nk_sweep()
    fig_fdc_scatter()
    fig_blocks_trace()
