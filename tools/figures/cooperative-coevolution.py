"""Figures for the article cooperative-coevolution.

Data: tools/experiments/evolution/data/coop_curves.json and coop_best_response.json, written
by tools/experiments/evolution/cooperative_examples.py (parts 1 and 2); the payoff surface of
part 3 is recomputed here from the same function.

  architecture.svg      how CCGA-1 evaluates an individual: the current species' members are
                        each combined with the best member of every other species
  curves.svg            best value against evaluations, median and interquartile band over
                        30 runs, GA, CCGA-1 and CCGA-2, on Rastrigin, rotated Rastrigin and
                        Rosenbrock
  best-response.svg     coordinate-wise best response on 2-D Rastrigin, separable and
                        rotated by 30 degrees, from (3.3, -2.7)
  overgeneralization.svg  the two-agent payoff surface and its two projections, the mean
                        over partners and the maximum over partners

Run: python tools/figures/cooperative-coevolution.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import FancyBboxPatch

HERE = Path(__file__).resolve().parent
EVO = HERE.parent / 'experiments' / 'evolution'
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(EVO))
from wikifig import plt, C, new, save  # noqa: E402
import cooperative_examples as ce  # noqa: E402

SLUG = 'cooperative-coevolution'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def box(ax, x, y, w, h, text, fc, ec, fs=10.5, color=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.08',
                                fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h / 2, text, ha='center', va='center', fontsize=fs, color=color or C.text)


def architecture():
    fig, ax = plt.subplots(figsize=(7.2, 3.5))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis('off')
    names = ['species 1\n(x₁)', 'species 2\n(x₂)', 'species 3\n(x₃)', 'species 4\n(x₄)']
    for k, nm in enumerate(names):
        x = 0.3 + k * 2.4
        cur = k == 1
        box(ax, x, 3.3, 2.0, 1.3, nm, C.surface2 if not cur else C.surface,
            C.series[1] if cur else C.grid, fs=10.5)
        # population dots
        for m in range(6):
            ax.plot(x + 0.3 + m * 0.28, 3.5, 'o', ms=4.5,
                    color=C.series[1] if cur else C.muted)
        if not cur:
            ax.plot(x + 0.3, 3.5, '*', ms=12, color=C.series[3])
            ax.annotate('', xy=(3.2 + k * 0.55 - 0.3, 2.05), xytext=(x + 0.3, 3.35),
                        arrowprops=dict(arrowstyle='-|>', color=C.series[3], lw=1.2))
    ax.annotate('', xy=(3.2 + 0.25, 2.05), xytext=(2.7 + 0.3 + 0.28 * 2, 3.35),
                arrowprops=dict(arrowstyle='-|>', color=C.series[1], lw=1.4))
    box(ax, 2.7, 1.2, 3.4, 0.85, '( x₁*,  x₂,  x₃*,  x₄* )', C.surface, C.text, fs=11.5)
    ax.text(4.4, 0.95, 'complete solution', ha='center', va='top', fontsize=9.5, color=C.muted)
    ax.annotate('', xy=(7.4, 1.62), xytext=(6.15, 1.62),
                arrowprops=dict(arrowstyle='-|>', color=C.text, lw=1.3))
    box(ax, 7.45, 1.2, 2.3, 0.85, 'f( · ) = fitness\nof this x₂', C.surface2, C.grid, fs=10)
    ax.text(0.3, 2.6, '★ = current best of\neach other species,\nheld fixed', fontsize=9.5,
            color=C.series[3], va='center')
    ax.text(5.1, 4.82, 'species being evolved (round robin)', fontsize=9.5, color=C.series[1], ha='center')
    out(fig, 'architecture.svg')


def curves():
    data = json.loads((EVO / 'data' / 'coop_curves.json').read_text())
    grid = np.array(data['grid'])
    fig, axes = plt.subplots(1, 3, figsize=(7.6, 3.4))
    titles = {'rastrigin': 'Rastrigin (separable)', 'rotated': 'Rastrigin, rotated',
              'rosenbrock': 'Rosenbrock, 10 variables'}
    styles = {'GA': '-', 'CCGA-1': '--', 'CCGA-2': '-.'}
    for ax, name in zip(axes, ('rastrigin', 'rotated', 'rosenbrock')):
        for k, alg in enumerate(('GA', 'CCGA-1', 'CCGA-2')):
            d = data[name][alg]
            ax.fill_between(grid / 1000, d['q1'], d['q3'], color=C.series[k], alpha=0.15, lw=0)
            ax.plot(grid / 1000, d['median'], color=C.series[k], ls=styles[alg], lw=1.8, label=alg)
        ax.set_yscale('log')
        ax.set_title(titles[name], fontsize=10.5)
        ax.set_xlabel('evaluations (thousands)')
    axes[0].set_ylabel('best value found')
    axes[0].legend(fontsize=9, loc='lower left')
    fig.tight_layout()
    out(fig, 'curves.svg')


def best_response():
    paths = json.loads((EVO / 'data' / 'coop_best_response.json').read_text())
    g = np.linspace(-5.12, 5.12, 401)
    X, Y = np.meshgrid(g, g)
    P = np.stack([X, Y], axis=-1)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.7))
    for ax, name, title in zip(axes, ('separable', 'rotated'), ('separable', 'rotated by 30°')):
        Z = ce.f2(name, P)
        ax.contourf(X, Y, Z, levels=14, cmap='Blues_r', alpha=0.9)
        p = np.array(paths[name])
        ax.plot(p[:, 0], p[:, 1], '-', color=C.series[1], lw=2)
        ax.plot(p[:, 0], p[:, 1], 'o', color=C.series[1], ms=5)
        ax.plot(p[0, 0], p[0, 1], 's', color=C.series[3], ms=8)
        ax.plot(0, 0, '*', color='white', ms=12, mec=C.bg)
        fend = ce.f2(name, p[-1][None, :])[0]
        ax.set_title(f'{title}: ends at f = {fend:.2f}', fontsize=10.5)
        ax.set_aspect('equal')
        ax.set_xlabel('$x_1$')
        ax.grid(False)
    axes[0].set_ylabel('$x_2$')
    fig.tight_layout()
    out(fig, 'best-response.svg')


def overgeneralization():
    g = np.linspace(0, 1, 301)
    X, Y = np.meshgrid(g, g, indexing='ij')
    F = ce.payoff(X, Y)
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.6))
    cs = a.contourf(Y, X, F, levels=np.linspace(0, 10, 11), cmap='Blues_r')
    a.contour(Y, X, F, levels=[2, 4, 6, 8], colors=[C.grid], linewidths=0.6)
    a.plot(0.8, 0.8, '*', color='white', ms=12, mec=C.bg)
    a.text(0.8, 0.9, 'optimum, 10', color=C.text, fontsize=9.5, ha='center')
    a.text(0.25, 0.25, 'broad hill, 6', color=C.bg, fontsize=9.5, ha='center', va='center')
    a.set_xlabel("partner's action y")
    a.set_ylabel('my action x')
    a.set_aspect('equal')
    a.grid(False)
    a.set_title('joint payoff f(x, y)', fontsize=10.5)
    fig.colorbar(cs, ax=a, fraction=0.046, pad=0.03)
    G = ce.G
    XX, YY = np.meshgrid(G, G, indexing='ij')
    FF = ce.payoff(XX, YY)
    mean, mx = FF.mean(axis=1), FF.max(axis=1)
    b.plot(G, mx, color=C.series[1], lw=2)
    b.plot(G, mean, color=C.series[0], lw=2, ls='--')
    b.plot(G[mx.argmax()], mx.max(), 'o', color=C.series[1])
    b.plot(G[mean.argmax()], mean.max(), 'o', color=C.series[0])
    b.text(0.52, 8.2, 'best partner\n(optimistic)', color=C.series[1], fontsize=9.5)
    b.text(0.38, 3.3, 'average partner\n(hedge)', color=C.series[0], fontsize=9.5)
    b.set_xlabel('my action x')
    b.set_ylabel('credit for x')
    b.set_ylim(0, 10.8)
    b.set_title('two ways to credit x', fontsize=10.5)
    fig.tight_layout()
    out(fig, 'overgeneralization.svg')


if __name__ == '__main__':
    architecture()
    best_response()
    overgeneralization()
    if (EVO / 'data' / 'coop_curves.json').exists():
        curves()
