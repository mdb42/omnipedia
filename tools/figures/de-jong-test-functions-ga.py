"""Figures for the article de-jong-test-functions-ga.

  functions.svg    two-variable views of F1 to F4 (F1, F3 and F4 restricted to their first two
                   variables, the others at 0; F4 without its noise)
  foxholes.svg     F5, Shekel's foxholes: a map of the whole domain on a log colour scale, and
                   a cut along x2 = -32 through holes 1 to 5
  convergence.svg  median and interquartile range, over seeds 0..29, of the best value found so
                   far per generation, 8-bit against 16-bit, for the four assignment functions
                   and the F5 extension (tools/experiments/evolution/dejong_ga.py)

Also prints the worked decoding example and the roulette-wheel example quoted in the article.

Run: python tools/figures/de-jong-test-functions-ga.py [png_dir]
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
from matplotlib.colors import LogNorm  # noqa: E402
import dejong_ga as dj  # noqa: E402

SLUG = 'de-jong-test-functions-ga'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
sys.stdout.reconfigure(encoding='utf-8')


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def functions():
    fig, axes = new(7, 6.4, nrows=2, ncols=2)
    cmap = 'Blues_r'
    # F1
    ax = axes[0, 0]
    x = np.linspace(-5.12, 5.12, 400)
    X, Y = np.meshgrid(x, x)
    Z = X ** 2 + Y ** 2
    ax.contourf(X, Y, Z, levels=20, cmap=cmap)
    ax.contour(X, Y, Z, levels=[1, 4, 9, 16, 25], colors=C.muted, linewidths=0.6)
    ax.plot([0], [0], marker='*', color=C.series[1], ms=12)
    ax.set_title('F1 sphere: x₁² + x₂² (+ x₃²)', loc='left', fontsize=11)
    # F2
    ax = axes[0, 1]
    x = np.linspace(-2.048, 2.048, 500)
    X, Y = np.meshgrid(x, x)
    Z = 100 * (X ** 2 - Y) ** 2 + (1 - X) ** 2
    ax.contourf(X, Y, Z + 1e-3, levels=np.logspace(-3, 3.6, 23), norm=LogNorm(), cmap=cmap)
    ax.contour(X, Y, Z, levels=[1, 10, 100, 1000], colors=C.muted, linewidths=0.6)
    xv = np.linspace(-1.43, 1.43, 200)
    ax.plot(xv, xv ** 2, color=C.series[2], lw=1.2, ls='--')
    ax.text(-1.95, 1.75, 'valley x₂ = x₁²', color=C.series[2], fontsize=10)
    ax.plot([1], [1], marker='*', color=C.series[1], ms=12)
    ax.set_xlim(-2.048, 2.048)
    ax.set_ylim(-2.048, 2.048)
    ax.set_title('F2 Rosenbrock (log colour scale)', loc='left', fontsize=11)
    # F3
    ax = axes[1, 0]
    x = np.linspace(-5.12, 5.12, 600)
    X, Y = np.meshgrid(x, x)
    Z = np.floor(X) + np.floor(Y)
    ax.pcolormesh(X, Y, Z, cmap=cmap, shading='auto', rasterized=False)
    for v in range(-5, 6):
        ax.axvline(v, color=C.bg, lw=0.5)
        ax.axhline(v, color=C.bg, lw=0.5)
    ax.text(-5.0, -5.0, '−12', color=C.text, fontsize=10, va='bottom')
    ax.text(4.1, 4.2, '8', color=C.bg, fontsize=10, va='bottom')
    ax.set_title('F3 step: ⌊x₁⌋ + ⌊x₂⌋ (+ …)', loc='left', fontsize=11)
    # F4
    ax = axes[1, 1]
    x = np.linspace(-1.28, 1.28, 400)
    X, Y = np.meshgrid(x, x)
    Z = X ** 4 + 2 * Y ** 4
    ax.contourf(X, Y, Z, levels=20, cmap=cmap)
    ax.contour(X, Y, Z, levels=[0.05, 0.2, 0.5, 1, 2], colors=C.muted, linewidths=0.6)
    ax.plot([0], [0], marker='*', color=C.series[1], ms=12)
    ax.set_title('F4 quartic: x₁⁴ + 2x₂⁴ (+ …), no noise', loc='left', fontsize=11)
    for ax in axes.flat:
        ax.grid(False)
        ax.set_aspect('equal')
        ax.tick_params(labelsize=10)
    axes[1, 0].set_xlabel('x₁')
    axes[1, 1].set_xlabel('x₁')
    axes[0, 0].set_ylabel('x₂')
    axes[1, 0].set_ylabel('x₂')
    fig.tight_layout()
    out(fig, 'functions.svg')


def foxholes():
    fig, (a1, a2) = new(7, 9.6, nrows=2, gridspec_kw=dict(height_ratios=[1.9, 1]))
    x = np.linspace(-65.536, 65.536, 701)
    X, Y = np.meshgrid(x, x)
    s = np.full_like(X, 1 / 500)
    for j, (a1j, a2j) in enumerate(dj.HOLES, 1):
        s += 1 / (j + (X - a1j) ** 6 + (Y - a2j) ** 6)
    Z = 1 / s
    im = a1.pcolormesh(X, Y, Z, norm=LogNorm(vmin=0.9, vmax=500), cmap='Blues_r', shading='auto')
    for j, (a1j, a2j) in enumerate(dj.HOLES, 1):
        a1.text(a1j + 2.5, a2j + 2.5, str(j), color=C.bg if j > 3 else C.series[1], fontsize=10)
    cb = fig.colorbar(im, ax=a1, fraction=0.04, pad=0.02)
    cb.set_label('F5 (log scale)', color=C.text)
    cb.ax.tick_params(colors=C.text, labelsize=10)
    a1.set_aspect('equal')
    a1.grid(False)
    a1.set_xlabel('x₁')
    a1.set_ylabel('x₂')
    a1.set_title('F5 over its domain: 25 holes, numbered j', loc='left', fontsize=11)
    xs = np.linspace(-65.536, 65.536, 20001)
    vals = np.array([dj.f5([v, -32.0]) for v in xs])
    a2.plot(xs, vals, color=C.series[0], lw=1.6)
    a2.set_yscale('log')
    for k, a in enumerate(dj.FOX):
        v = dj.f5([a, -32.0])
        a2.text(a, v * 0.62, f'{k + 1}: {v:.3f}', fontsize=10, color=C.text, ha='center', va='top')
    a2.set_xlim(-65.536, 65.536)
    a2.set_ylim(0.35, 800)
    a2.set_xlabel('x₁ (with x₂ = −32)')
    a2.set_ylabel('F5')
    a2.set_title('cut through holes 1 to 5 (hole: value at its centre)', loc='left', fontsize=11)
    fig.tight_layout()
    out(fig, 'foxholes.svg')


def convergence():
    fids = [('f1', 'sphere', True), ('f2', 'Rosenbrock', True), ('f3', 'step (n = 4)', False),
            ('f4', 'noisy quartic (n = 4)', True), ('f5', 'F5 foxholes (extension)', True)]
    fig, axes = new(7, 8.4, nrows=3, ncols=2)
    gens = np.arange(1, dj.GENS + 1)
    summary = {}
    for (fid, name, logy), ax in zip(fids, axes.flat):
        for k, bits in enumerate((8, 16)):
            best = []
            for s in range(dj.RUNS):
                tr = []
                dj.run(fid, bits, s, trace=tr)
                best.append([t[0] for t in tr])
            best = np.array(best)
            q1, med, q3 = np.percentile(best, [25, 50, 75], axis=0)
            col = C.series[k]
            ax.fill_between(gens, q1, q3, color=col, alpha=0.2, linewidth=0, step='post' if fid == 'f3' else None)
            ax.plot(gens, med, color=col, ls='-' if bits == 8 else '--', lw=1.8,
                    drawstyle='steps-post' if fid == 'f3' else 'default')
            summary[(fid, bits)] = (med[0], med[9], med[24], med[-1])
        if logy:
            ax.set_yscale('log')
        ax.set_title(name, loc='left', fontsize=11)
        ax.tick_params(labelsize=10)
        ax.set_xlim(1, dj.GENS)
    axes[0, 0].text(30, 0.05, '8-bit', color=C.series[0], fontsize=11)
    axes[0, 0].text(8, 0.0035, '16-bit (dashed)', color=C.series[1], fontsize=11)
    for ax in axes[2, :]:
        ax.set_xlabel('generation')
    for ax in axes[:, 0]:
        ax.set_ylabel('best so far')
    axes[2, 1].set_axis_off()
    axes[2, 1].text(0.0, 0.85, 'Lines: median of 30 runs.\nBands: first to third quartile.\n'
                    'Solid: 8 bits per variable.\nDashed: 16 bits per variable.\n'
                    '20 evaluations per generation.', transform=axes[2, 1].transAxes, va='top',
                    fontsize=11, color=C.text)
    fig.tight_layout()
    out(fig, 'convergence.svg')
    print('median best so far at generations 1, 10, 25, 50:')
    for (fid, bits), v in summary.items():
        print(f'  {fid} {bits:>2}-bit: ' + ', '.join(f'{x:.4g}' for x in v))


def worked_examples():
    lo, hi, b = -5.12, 5.12, 8
    step = (hi - lo) / (2 ** b - 1)
    print(f'8-bit grid on [-5.12, 5.12]: step {step:.6f}')
    for x in (0.100, 0.141, -0.100):
        k = round((x - lo) / step)
        print(f'  x = {x:+.3f}: k = {k} = {k:08b}, decodes to {lo + k * step:+.4f}')
    for k in (127, 128):
        print(f'  k = {k} = {k:08b} decodes to {lo + k * step:+.4f}')
    fs = [0.005, 0.05, 0.5, 5.0]
    w = [1 / (f + 1) for f in fs]
    print('roulette weights 1/(f+1):', ', '.join(f'f={f}: {x:.4f}' for f, x in zip(fs, w)),
          f'; share of the best among these four: {w[0] / sum(w):.3f}')
    pop = [0.005] + [0.05] * 9 + [0.5] * 10
    p = dj.roulette_probs(pop)
    print(f'  population of 20 (one at 0.005, nine at 0.05, ten at 0.5): P(best per spin) = {p[0]:.4f}, '
          f'expected copies of the best = {20 * p[0]:.3f}')


if __name__ == '__main__':
    worked_examples()
    functions()
    foxholes()
    convergence()
