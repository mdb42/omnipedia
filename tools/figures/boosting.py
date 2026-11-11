"""Figures for /library/boosting.

Reads tools/experiments/data-science/data/boosting.json
(run tools/experiments/data-science/boosting.py first).
Run:  python tools/figures/boosting.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import ListedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'boosting'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def hand():
    h = D['hand']
    x, y = np.array(h['x']), np.array(h['y'])
    fig, axes = new(8.6, 5.2, nrows=4, sharex=True)
    for m, ax in enumerate(axes[:3]):
        r = h['rounds'][m]
        w = np.array(r['w'])
        for xi, yi, wi in zip(x, y, w):
            col = C.series[0] if yi > 0 else C.series[1]
            mk = 'o' if yi > 0 else 's'
            ax.scatter([xi], [0], s=2400 * wi, color=col, marker=mk, zorder=3)
            ax.text(xi, -0.62, f'{wi:.3f}', ha='center', va='center', fontsize=9, color=C.muted)
        ax.axvline(r['t'], color=C.text, lw=1.2, ls='--')
        left = '+' if r['s'] == 1 else '−'
        right = '−' if r['s'] == 1 else '+'
        ax.text(r['t'] - 0.15, 0.62, f'{left} ←', ha='right', va='center', fontsize=10, color=C.text)
        ax.text(r['t'] + 0.15, 0.62, f'→ {right}', ha='left', va='center', fontsize=10, color=C.text)
        ax.text(-0.35, 0, f'round {m + 1}\nerror {r["err"]:.4f}\nβ = {r["beta"]:.4f}', ha='right', va='center',
                fontsize=9.5, color=C.text)
        ax.set_ylim(-0.9, 0.9)
        ax.set_yticks([])
        ax.grid(False)
        ax.spines['left'].set_visible(False)
    ax = axes[3]
    F = np.array(h['rounds'][2]['F'])
    ax.bar(x, F, width=0.5, color=[C.series[0] if f > 0 else C.series[1] for f in F])
    ax.axhline(0, color=C.muted, lw=0.8)
    ax.text(-0.35, 0, 'combined\nscore F(x)', ha='right', va='center', fontsize=9.5, color=C.text)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines['left'].set_visible(False)
    ax.set_xticks(x)
    ax.set_xlim(-2.6, 10.6)
    ax.set_xlabel('x  (circles: class +1, squares: class −1; marker area proportional to weight)')
    fig.tight_layout(h_pad=0.4)
    out(fig, 'adaboost-by-hand.svg')


def diagonal():
    d = D['diag']
    g = np.array(d['grid'])
    Xtr, ytr = np.array(d['Xtr']), np.array(d['ytr'])
    cmap = ListedColormap([C.surface2, '#1b2c45'])
    fig, axes = new(9.6, 3.5, ncols=3, sharey=True)
    titles = [f'one stump (test error {d["stump_test"]:.3f})',
              f'400 bagged stumps ({d["bag_test"]:.3f})',
              f'AdaBoost, 400 stumps ({d["test_err"][-1]:.3f})']
    for ax, key, title in zip(axes, ('stump', 'bag', 'ada'), titles):
        Z = np.array(d[key]).reshape(len(g), len(g))
        ax.pcolormesh(g, g, Z, cmap=cmap, shading='auto')
        ax.plot([0, 1], [1, 0], color=C.muted, ls='--', lw=1.2)
        pos = ytr > 0
        ax.scatter(Xtr[pos, 0], Xtr[pos, 1], s=9, color=C.series[0], marker='o')
        ax.scatter(Xtr[~pos, 0], Xtr[~pos, 1], s=9, color=C.series[1], marker='s')
        ax.set_title(title, fontsize=10)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_aspect('equal')
        ax.grid(False)
        ax.set_xlabel('x₁')
    axes[0].set_ylabel('x₂')
    fig.tight_layout()
    out(fig, 'diagonal-boundary.svg')


def training_curves():
    d = D['diag']
    M = np.arange(1, len(d['train_err']) + 1)
    fig, axes = new(9.6, 3.7, ncols=2)
    ax = axes[0]
    ax.plot(M, d['exp_loss'], color=C.series[2], lw=1.8)
    ax.plot(M, d['train_err'], color=C.series[1], lw=1.4, ls='--')
    ax.plot(M, d['test_err'], color=C.series[0], lw=1.8)
    ax.text(5.5, 0.55, 'exponential loss = bound ∏Z', color=C.series[2], fontsize=9.5)
    ax.text(2.3, 0.30, 'training error (dashed)', color=C.series[1], fontsize=9.5)
    ax.text(40, 0.10, 'test error', color=C.series[0], fontsize=9.5)
    ax.set_xscale('log')
    ax.set_xlim(1, 400)
    ax.set_ylim(0, 0.85)
    ax.set_xlabel('rounds (stumps)')
    ax.set_title('clean labels, one training set', fontsize=10.5)
    ax = axes[1]
    n = D['noise']
    Mn = np.arange(1, len(n['ada_clean']) + 1)
    ax.plot(Mn, n['ada_clean'], color=C.series[0], lw=1.8)
    ax.plot(Mn, n['ada_noisy'], color=C.series[3], lw=1.8, ls='-.')
    ax.text(300, n['ada_clean'][299] + 0.012, 'clean labels', color=C.series[0], fontsize=9.5, ha='center')
    ax.text(300, 0.225, '20% of labels flipped', color=C.series[3], fontsize=9.5, ha='center')
    ax.set_xscale('log')
    ax.set_xlim(1, len(Mn))
    ax.set_ylim(0, 0.3)
    ax.set_xlabel('rounds (stumps)')
    ax.set_ylabel('test error')
    ax.set_title('median over 20 training sets', fontsize=10.5)
    fig.tight_layout()
    out(fig, 'adaboost-training.svg')


def eight():
    g = D['gbhand']
    X, y = np.array(g['X']), np.array(g['y'])
    s5 = X[:, 1]
    order = np.argsort(s5)
    fig, ax = new(7.2, 3.8)
    ax.scatter(s5, y, color=C.text, s=30, zorder=4)
    for i in range(8):
        ax.text(s5[i] + 0.012, y[i] + 4, str(i + 1), fontsize=9, color=C.muted)
    grid = np.linspace(3.8, 5.0, 600)
    ax.axhline(np.mean(y), color=C.muted, lw=1.2, ls=':')
    ax.text(3.81, np.mean(y) + 3, 'F₀ = 125.75', color=C.muted, fontsize=9.5)
    styles = ['--', '-.', '-']
    F = np.full_like(grid, np.mean(y))
    for m, r in enumerate(g['rounds']):
        assert r['j'] == 1  # every stump in the three rounds splits on S5
        F = F + 0.5 * np.where(grid <= r['t'], r['gl'], r['gr'])
        ax.step(grid, F, where='post', color=C.series[m], ls=styles[m], lw=1.8)
        ax.text(5.005, F[-1], f'F{["₁", "₂", "₃"][m]}', color=C.series[m], va='center', fontsize=10)
    ax.set_xlim(3.8, 5.07)
    ax.set_xlabel('S5')
    ax.set_ylabel('disease progression')
    out(fig, 'eight-patients.svg')


def learning_rate():
    L = D['lr']
    fig, ax = new(7.6, 4.0)
    styles = {'1.0': ':', '0.5': '-.', '0.1': '--', '0.05': '-', '0.01': '-'}
    for k, (nu, c) in enumerate(L['curves'].items()):
        med = np.array(c['median'])
        M = np.arange(1, len(med) + 1)
        ax.plot(M, med, color=C.series[k], ls=styles[nu], lw=1.7, label=f'ν = {float(nu):g}')
        ax.scatter([c['best_M']], [c['best']], color=C.series[k], s=22, zorder=4)
    ax.axhline(L['rf'], color=C.muted, lw=1.1, ls=':')
    ax.text(1.2, L['rf'] + 0.15, f'random forest {L["rf"]:.2f}', color=C.muted, fontsize=9.5)
    ax.axhline(1, color=C.muted, lw=0.8)
    ax.text(1.2, 1.15, 'noise variance', color=C.muted, fontsize=9.5)
    ax.set_xscale('log')
    ax.set_xlim(1, 5000)
    ax.set_ylim(0, 12)
    ax.legend(loc='upper right', fontsize=9.5, handlelength=2.6)
    ax.set_xlabel('number of trees, M')
    ax.set_ylabel('test MSE (median of 30 runs)')
    out(fig, 'learning-rate.svg')


hand()
diagonal()
training_curves()
eight()
learning_rate()
