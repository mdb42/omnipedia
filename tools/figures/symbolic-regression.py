"""Figures for the article symbolic-regression.

All data come from tools/experiments/evolution/data/gp_curves.json, written by
tools/experiments/evolution/gp_curves.py (the runs of symbolic_regression.py, recorded per
generation).

  quartic-run.svg     seed 11 of the quartic: the best program of generations 0, 1, 5, 16 and
                      45 against the target and the 20 fitness cases, and the best error per
                      generation
  effort.svg          cumulative probability of success P(M, i) for both problems over 30
                      runs, and Koza's computational effort I(M, i, z = 0.99), minimum marked
  extrapolation.svg   seeds 28 and 5 of the quartic against the target on [-2, 2], with the
                      sampled interval shaded and the fitness cases marked
  overfitting.svg     noisy quadratic: training and test MAE of each generation's best
                      program, and its size, median and interquartile band over 30 runs

Run: python tools/figures/symbolic-regression.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'evolution'))
from wikifig import plt, C, new, save  # noqa: E402
import gp  # noqa: E402
import symbolic_regression as sr  # noqa: E402
from gp_curves import forward_fill  # noqa: E402

SLUG = 'symbolic-regression'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = json.load(open(HERE.parent / 'experiments' / 'evolution' / 'data' / 'gp_curves.json'))
for _run in DATA['quartic']:
    _run['best_program'] = forward_fill(_run['best_program'])


def out(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def ev(prog, xs):
    with np.errstate(all='ignore'):
        return np.broadcast_to(sr.evaluate_vec(prog, xs), xs.shape)


def quartic_run():
    r = DATA['quartic'][11]
    assert r['solved_at'] == 45
    kp = sr.koza_pset()
    gens = [0, 1, 5, 16, 45]
    xs = np.linspace(-1, 1, 401)
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.7), gridspec_kw={'width_ratios': [1.25, 1]})
    ax = axes[0]
    ax.plot(xs, sr.quartic(xs), color=C.text, lw=3.2, alpha=0.35, label='target')
    styles = ['--', '-.', ':', '-', '-']
    for k, g in enumerate(gens[:-1]):
        prog = gp.parse(r['best_program'][g], kp)
        ax.plot(xs, ev(prog, xs), color=C.series[k], lw=1.7, ls=styles[k])
        print(f'  gen {g}: error {r["best_error"][g]:.4f}  {r["best_program"][g]}')
    ax.plot(sr.QUART_X, sr.QUART_Y, 'o', color=C.text, ms=4, zorder=5)
    # direct labels at the right edge
    ends = {0: 'gen 0', 1: 'gen 1', 5: 'gen 5', 16: 'gen 16'}
    ypos = {0: 0.0, 1: 0.0, 5: 0.0, 16: 0.0}
    for k, g in enumerate(gens[:-1]):
        prog = gp.parse(r['best_program'][g], kp)
        ypos[g] = float(ev(prog, np.array([1.0]))[0])
    order = sorted(ypos, key=ypos.get)
    placed = []
    for g in order:
        y = ypos[g]
        while placed and y - placed[-1] < 0.32:
            y = placed[-1] + 0.32
        placed.append(y)
        ax.text(1.03, y, ends[g], color=C.series[gens.index(g)], fontsize=10, va='center')
    ax.text(-0.98, 4.1, 'wide grey: target, and also\ngeneration 45 (identical)', fontsize=9.5,
            color=C.muted)
    ax.set_xlim(-1.05, 1.32)
    ax.set_ylim(-0.6, 4.6)
    ax.set_xlabel('x')
    ax.set_title('Best program of selected generations', fontsize=11)
    ax = axes[1]
    err = np.array(r['best_error'])
    ax.step(range(len(err)), err, where='post', color=C.series[0])
    ax.plot(gens, err[gens], 'o', color=C.series[0], ms=5)
    for g in gens:
        ax.annotate(f'{err[g]:.2f}', (g, err[g]), textcoords='offset points', xytext=(4, 6),
                    fontsize=9.5, color=C.text)
    ax.set_xlabel('generation')
    ax.set_ylabel('best error (sum of |error|)')
    ax.set_title('Best error, seed 11', fontsize=11)
    ax.set_ylim(-0.2, 6.6)
    fig.tight_layout(w_pad=1.2)
    out(fig, 'quartic-run.svg')


def effort():
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    for k, prob in enumerate(('quadratic', 'quartic')):
        solved = [r['solved_at'] for r in DATA[prob]]
        gens = np.arange(51)
        P = np.array([sum(1 for g in solved if g is not None and g <= i) / 30 for i in gens])
        I = np.array([np.nan if p == 0 else 500 * (i + 1) * (1 if p >= 1 else
                      math.ceil(math.log(0.01) / math.log(1 - p))) for i, p in zip(gens, P)])
        lab = '$x^2 + x + 1$' if prob == 'quadratic' else '$x^4 + x^3 + x^2 + x$'
        ls = '-' if k == 0 else '--'
        axes[0].step(gens, P, where='post', color=C.series[k], ls=ls)
        axes[0].text(50.5, P[-1], lab, color=C.series[k], fontsize=10, va='center')
        axes[1].plot(gens, I / 1000, color=C.series[k], ls=ls)
        i = int(np.nanargmin(I))
        axes[1].plot([i], [I[i] / 1000], 'o', color=C.series[k], ms=6)
        if k == 0:
            axes[1].annotate(f'{int(I[i]):,} at i = {i}', (i, I[i] / 1000), textcoords='offset points',
                             xytext=(6, -14), fontsize=9.5, color=C.series[k])
        else:
            axes[1].annotate(f'{int(I[i]):,} at i = {i}', (i, I[i] / 1000), xytext=(22, 365),
                             fontsize=9.5, color=C.series[k],
                             arrowprops=dict(arrowstyle='->', color=C.series[k], lw=1))
        print(f'  {prob}: min effort {int(I[i]):,} at i = {i}, P = {P[i]:.3f}')
    axes[0].set_xlabel('generation i')
    axes[0].set_ylabel('P(M, i)')
    axes[0].set_title('Fraction of runs solved by generation i', fontsize=11)
    axes[0].set_xlim(0, 50)
    axes[0].set_ylim(0, 0.55)
    axes[1].set_xlabel('generation i')
    axes[1].set_ylabel('I(M, i, 0.99), thousands')
    axes[1].set_title('Evaluations to succeed with 99%', fontsize=11)
    axes[1].set_xlim(0, 50)
    axes[1].set_ylim(0, 420)
    fig.tight_layout(w_pad=1.5)
    out(fig, 'effort.svg')


def extrapolation():
    kp = sr.koza_pset()
    xs = np.linspace(-2, 2, 801)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5), sharey=True)
    for ax, seed in zip(axes, (28, 5)):
        prog = gp.parse(DATA['quartic'][seed]['best'], kp)
        ax.axvspan(-1, 1, color=C.surface2, zorder=0)
        ax.plot(xs, sr.quartic(xs), color=C.text, lw=3, alpha=0.35)
        ax.plot(xs, ev(prog, xs), color=C.series[0] if seed == 28 else C.series[1], lw=1.8)
        ax.plot(sr.QUART_X, np.full(20, -4.2), '|', color=C.text, ms=9, mew=1.4)
        ax.set_xlabel('x')
        ax.set_title(f'seed {seed}', fontsize=11)
        ax.set_ylim(-7.5, 31)
        ax.text(-0.95, 27.5, 'sampled\ninterval', fontsize=9.5, color=C.muted, va='top')
    axes[0].text(1.25, 21, 'quartic and\nprogram agree', fontsize=9.5, color=C.text, ha='center')
    axes[0].text(-1.55, 3.5, 'program', fontsize=10, color=C.series[0], ha='center')
    axes[0].text(-1.55, 13, 'quartic', fontsize=10, color=C.muted, ha='center')
    axes[1].text(1.55, 3.0, 'program', fontsize=10, color=C.series[1], ha='center')
    axes[1].text(1.3, 25, 'quartic', fontsize=10, color=C.muted, ha='center')
    fig.tight_layout(w_pad=1.0)
    out(fig, 'extrapolation.svg')


def overfitting():
    runs = DATA['overfit']
    true = DATA['overfit_true_train_mae']
    gens = np.arange(51)
    tr = np.array([r['train'] for r in runs])
    te = np.array([r['test'] for r in runs])
    sz = np.array([r['size'] for r in runs], dtype=float)
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5))
    ax = axes[0]
    for k, (arr, lab, ls) in enumerate(((tr, 'training MAE', '-'), (te, 'test MAE', '--'))):
        q1, m, q3 = np.percentile(arr, [25, 50, 75], axis=0)
        ax.fill_between(gens, q1, q3, color=C.series[k], alpha=0.18, lw=0)
        ax.plot(gens, m, color=C.series[k], ls=ls)
        ax.text(51, 0.097 if k else 0.048, lab, color=C.series[k], fontsize=10, va='center')
    ax.axhline(true, color=C.muted, lw=1, ls=':')
    ax.text(51, true, 'true function', fontsize=10, color=C.muted, va='center')
    ax.set_ylim(0, 0.3)
    ax.set_xlim(0, 50)
    ax.set_xlabel('generation')
    ax.set_ylabel('mean absolute error')
    ax.set_title('Error of the best training program', fontsize=11)
    ax = axes[1]
    q1, m, q3 = np.percentile(sz, [25, 50, 75], axis=0)
    ax.fill_between(gens, q1, q3, color=C.series[2], alpha=0.2, lw=0)
    ax.plot(gens, m, color=C.series[2])
    ax.set_xlim(0, 50)
    ax.set_xlabel('generation')
    ax.set_ylabel('nodes')
    ax.set_title('Its size', fontsize=11)
    for g in (10, 50):
        print(f'  gen {g}: train {np.median(tr[:, g]):.4f} test {np.median(te[:, g]):.4f} size {np.median(sz[:, g])}')
    fig.tight_layout(w_pad=4.0)
    out(fig, 'overfitting.svg')


if __name__ == '__main__':
    quartic_run()
    effort()
    extrapolation()
    overfitting()
