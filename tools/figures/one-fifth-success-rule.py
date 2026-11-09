"""Figures for /wiki/one-fifth-success-rule.

  geometry.svg          one mutation step drawn in two dimensions for three step sizes
  progress-rate.svg     phi*(sigma*) and P_s(sigma*), with finite-n Monte Carlo points, and
                        phi* plotted against P_s
  run-trace.svg         seed 0, n = 10: f and sigma* = sigma n / R for four step-size rules
  ellipsoid-axes.svg    seed 0, kappa = 1e6: distance to the optimum along three axes, and sigma

Data: tools/experiments/evolution/one_fifth_worked.py and one_plus_one_es.py.
Run: python tools/figures/one-fifth-success-rule.py [png-dir]
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
from one_plus_one_es import phi_star  # noqa: E402
from one_fifth_worked import trace_sphere, ellipsoid_trace  # noqa: E402

SLUG = 'one-fifth-success-rule'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def geometry():
    fig, axes = new(7.0, 2.9, ncols=3)
    rng = np.random.default_rng(4)
    t = np.linspace(0, 2 * np.pi, 300)
    for ax, sigma, title in zip(axes, (0.06, 0.6, 2.0), ('small step', 'moderate step', 'large step')):
        z = rng.standard_normal((150, 2))
        y = np.array([1.0, 0.0]) + sigma * z
        ok = np.sum(y * y, axis=1) <= 1.0
        ax.fill(np.cos(t), np.sin(t), color=C.surface2, zorder=0)
        ax.plot(np.cos(t), np.sin(t), color=C.muted, lw=1)
        ax.plot(1 + sigma * np.cos(t), sigma * np.sin(t), color=C.series[0], lw=1.2, ls='--')
        ax.scatter(y[~ok, 0], y[~ok, 1], s=10, facecolors='none', edgecolors=C.muted, linewidths=0.8, zorder=2)
        ax.scatter(y[ok, 0], y[ok, 1], s=12, color=C.series[1], marker='o', zorder=3)
        ax.plot([0], [0], marker='+', color=C.text, ms=10, mew=1.5)
        ax.plot([1], [0], marker='o', color=C.series[2], ms=6, zorder=4)
        ax.set_aspect('equal')
        lim = 1.0 + max(2.2 * sigma, 0.25)
        if sigma < 0.1:
            ax.set_xlim(0.72, 1.28)
            ax.set_ylim(-0.28, 0.28)
        else:
            ax.set_xlim(1 - lim - 0.2, 1 + lim)
            ax.set_ylim(-lim, lim)
        ax.grid(False)
        ax.set_xticks([])
        ax.set_yticks([])
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_title(f'{title}, σ = {sigma}R\n{ok.sum()} of 150 succeed', fontsize=11)
    fig.text(0.5, -0.02, 'Shaded disk: points better than the parent (green dot); + optimum; dashed circle: one σ around the parent.\n'
             'Filled orange: successful offspring; hollow: failures. The left panel is zoomed in.',
             ha='center', va='top', fontsize=10, color=C.muted)
    out(fig, 'geometry.svg')


def progress_rate():
    fig, (a1, a2) = new(7.0, 3.4, ncols=2)
    s = np.linspace(0.001, 4.5, 400)
    phi = np.array([phi_star(v) for v in s])
    ps = 1 - norm.cdf(s / 2)
    band = s[phi >= 0.9 * phi.max()]
    a1.axvspan(band.min(), band.max(), color=C.surface2, zorder=0)
    a1.plot(s, phi, color=C.series[0], label='φ* (n → ∞)')
    a1.plot(s, ps, color=C.series[1], ls='--', label='P_s')
    # Monte Carlo at n = 10 (seed 7, 20,000 mutations per point)
    rng = np.random.default_rng(7)
    pts = np.array([0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0])
    n = 10
    mc_phi, mc_ps = [], []
    for v in pts:
        x = np.zeros(n)
        x[0] = 1
        y = x + (v / n) * rng.standard_normal((20_000, n))
        r = np.linalg.norm(y, axis=1)
        mc_phi.append(n * np.mean(np.where(r <= 1, 1 - r, 0)))
        mc_ps.append(np.mean(r <= 1))
    a1.plot(pts, mc_phi, 'o', color=C.series[0], ms=5, mfc='none', mew=1.3)
    a1.plot(pts, mc_ps, 's', color=C.series[1], ms=5, mfc='none', mew=1.3)
    a1.axvline(1.224, color=C.muted, lw=1, ls=':')
    a1.text(1.27, 0.43, 'σ* = 1.224\nφ* = 0.202\nP_s = 0.27', fontsize=10, color=C.text, va='top')
    a1.text(band.mean(), 0.005, 'evolution\nwindow', fontsize=10, color=C.muted, ha='center', va='bottom')
    a1.text(3.05, 0.125, 'φ*', color=C.series[0], fontsize=11)
    a1.text(2.45, 0.215, 'P_s', color=C.series[1], fontsize=11)
    a1.set_xlabel('normalized step size σ* = σn / R')
    a1.set_ylim(0, 0.52)
    a1.set_xlim(0, 4.5)
    a1.set_title('Progress and success against step size', fontsize=11)
    # phi* against P_s
    a2.plot(ps, phi, color=C.series[0])
    for p, lab, xy in ((0.27, 'P_s = 0.27: φ* = 0.202', (0.30, 0.214)), (0.2, 'P_s = 1/5: φ* = 0.188', (0.25, 0.145)),
                       (1 / (2 * math.e), 'P_s = 0.184: φ* = 0.181', (0.12, 0.100))):
        v = 2 * norm.ppf(1 - p)
        a2.plot([p], [phi_star(v)], 'o', color=C.series[1] if p == 0.2 else C.text, ms=5)
        a2.annotate(lab, (p, phi_star(v)), xytext=xy,
                    fontsize=10, color=C.text, va='center',
                    arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8, relpos=(0, 0.5)))
    a2.set_xlabel('success probability P_s')
    a2.set_ylabel('φ*')
    a2.set_xlim(0, 0.5)
    a2.set_ylim(0, 0.235)
    a2.set_title('Progress against success probability', fontsize=11)
    fig.tight_layout()
    out(fig, 'progress-rate.svg')


def run_trace():
    fig, (a1, a2) = new(7.0, 5.6, nrows=2, sharex=True)
    rules = [('fixed 1.2', 'σ = 1.2 fixed', C.series[3], ':'), ('fixed 0.01', 'σ = 0.01 fixed', C.series[4], '-.'),
             ('per-step', '1/5 rule (per generation)', C.series[0], '-'), ('oracle', 'oracle σ* = 1.224', C.series[2], '--')]
    ev = np.arange(3001)
    for rule, lab, col, ls in rules:
        t = trace_sphere(10, 0, rule, 3000)
        a1.plot(ev, np.log10(t['f']), color=col, ls=ls, lw=1.8)
        a2.plot(ev, t['star'], color=col, ls=ls, lw=0.9 if rule == 'per-step' else 1.8)
        yend = math.log10(t['f'][-1])
    lab_pos = {'fixed 1.2': (2950, 3.0, 'bottom'), 'fixed 0.01': (2950, -6.0, 'top'), 'per-step': (2250, -24.0, 'bottom'),
               'oracle': (1100, -42.0, 'top')}
    for rule, lab, col, ls in rules:
        x, y, va = lab_pos[rule]
        a1.text(x, y, lab, color=col, fontsize=10, ha='right' if x > 2900 else 'left', va=va)
    a1.set_ylabel('log10 f(parent)')
    a1.set_title('Seed 0, n = 10: value of the parent', fontsize=11)
    phi = np.array([phi_star(v) for v in np.linspace(0.001, 6, 2000)])
    grid = np.linspace(0.001, 6, 2000)
    band = grid[phi >= 0.9 * phi.max()]
    a2.axhspan(band.min(), band.max(), color=C.surface2, zorder=0)
    a2.annotate('evolution window (φ* ≥ 90% of best)', (150, 0.8), xytext=(60, 0.035), fontsize=10, color=C.muted,
                arrowprops=dict(arrowstyle='->', color=C.muted, lw=0.8))
    a2.set_yscale('log')
    a2.set_ylim(0.02, 3e2)
    a2.set_ylabel('σ* = σn / R')
    a2.set_xlabel('evaluations')
    a2.set_title('Normalized step size', fontsize=11)
    a2.text(1250, 0.12, 'σ = 0.01: σ* grows as R shrinks', color=C.series[4], fontsize=10)
    a2.text(2950, 25, 'σ = 1.2: σ* above the window throughout', color=C.series[3], fontsize=10, ha='right')
    a2.text(2950, 0.6, '1/5 rule: σ* fluctuates around 2', color=C.series[0], fontsize=10, ha='right', va='top')
    fig.tight_layout()
    out(fig, 'run-trace.svg')


def ellipsoid_axes():
    e = ellipsoid_trace()
    fig, ax = new(7.0, 3.8)
    t = np.maximum(e['t'], 1)
    for i, lab, col, ls in ((0, 'flattest axis, |x₁|', C.series[0], '-'), (4, 'middle axis, |x₅|', C.series[2], '--'),
                            (9, 'steepest axis, |x₁₀|', C.series[1], '-.')):
        ax.plot(t, np.log10(e['absx'][:, i]), color=col, ls=ls, lw=1.5, label=lab)
    ax.plot(t, np.log10(e['sigma']), color=C.muted, lw=1.5, ls=':', label='step size σ')
    ax.set_xscale('log')
    ax.set_xlim(1, 1e6)
    ax.set_ylim(-9, 1)
    ax.set_xlabel('evaluations')
    ax.set_ylabel('log10')
    ax.legend(loc='lower left', fontsize=10, handlelength=3)
    ax.set_title('Ellipsoid with condition number 10⁶, n = 10, seed 0', fontsize=11)
    out(fig, 'ellipsoid-axes.svg')


if __name__ == '__main__':
    geometry()
    progress_rate()
    run_trace()
    ellipsoid_axes()
