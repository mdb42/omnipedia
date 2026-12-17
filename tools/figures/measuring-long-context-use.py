"""Figures for the library article measuring-long-context-use.

Reads tools/experiments/long-context/data/measuring-long-context-use/summary.json, written by
tools/experiments/long-context/measuring-long-context-use.py, and saves SVGs to
app/static/wiki/measuring-long-context-use/. Run with the system Python:

    python tools/figures/measuring-long-context-use.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import C, new, plt, save  # noqa: E402

SLUG = 'measuring-long-context-use'
ROOT = Path(__file__).resolve().parents[2]
S = json.loads((ROOT / 'tools' / 'experiments' / 'long-context' / 'data' / SLUG / 'summary.json').read_text())
LENGTHS = S['lengths']
X = np.log2(np.array(LENGTHS) / 1000)
XT = [f'{L // 1000}k' for L in LENGTHS]
MODELS = [m for m in ['0.5b', '1.5b', '3b'] if m in S['models']]
NAME = {'0.5b': '0.5B', '1.5b': '1.5B', '3b': '3B'}
TASK_NAME = {'niah': 'single needle', 'mk_niah': 'multi-key', 'mv_niah': 'multi-value', 'mq_niah': 'multi-query',
             'vt': 'variable tracking', 'cwe': 'common words', 'qa': 'QA (SQuAD)'}
MARK = {'0.5b': 'o', '1.5b': 's', '3b': '^'}


def eff_x(L):
    return -0.6 if L == 0 else float(np.log2(L / 1000))


def fig_suite():
    fig, axes = plt.subplots(1, 2, figsize=(7.6, 3.9), sharey=True)
    tau = S['tau']
    for ax, key, title in [(axes[0], 'niah', 'Single needle'), (axes[1], 'suite', 'Mean of seven tasks')]:
        for i, m in enumerate(MODELS):
            r = S['models'][m][key]
            mu, se = np.array(r['pooled']), np.array(r['se'])
            ax.errorbar(X + (i - 1) * 0.06, mu, yerr=1.96 * se, color=C.series[i], marker=MARK[m], capsize=2,
                        lw=1.8, ms=5)
            ax.annotate(NAME[m], (X[-1] + (i - 1) * 0.06, mu[-1]), xytext=(8, 0), textcoords='offset points',
                        color=C.series[i], va='center', fontsize=11)
        ax.axhline(tau, color=C.muted, lw=1, ls='--')
        ax.text(X[0], tau + 0.015, f'threshold {tau:.3f}', color=C.muted, fontsize=10)
        ax.set_xticks(X, XT)
        ax.set_xlim(X[0] - 0.3, X[-1] + 0.9)
        ax.set_title(title)
        ax.set_xlabel('context length (tokens)')
    axes[0].set_ylabel('mean score over 30 seeds')
    axes[0].set_ylim(0, 1.05)
    fig.tight_layout()
    save(fig, SLUG, 'needle-versus-suite.svg')


def fig_tasks():
    fig, axes = plt.subplots(2, 4, figsize=(8.4, 4.8), sharex=True, sharey=True)
    tasks = S['tasks']
    for ax, t in zip(axes.flat, tasks):
        for i, m in enumerate(MODELS):
            if t == 'qa':
                mu = np.array(S['models'][m]['qa']['with'])
            elif t == 'niah':
                mu = np.array(S['models'][m]['niah']['pooled'])
            else:
                mu = np.array(S['models'][m]['tasks'][t])
            ax.plot(X, mu, color=C.series[i], marker=MARK[m], ms=4, lw=1.5, label=NAME[m])
        ax.set_title(TASK_NAME[t], fontsize=11)
        ax.set_ylim(-0.03, 1.05)
        ax.set_xticks(X[::2], XT[::2])
    ax = axes.flat[-1]
    ax.axis('off')
    for i, m in enumerate(MODELS):
        ax.plot([], [], color=C.series[i], marker=MARK[m], label=f'Qwen2.5-{NAME[m]}-Instruct')
    ax.legend(loc='center', fontsize=10)
    fig.supxlabel('context length (tokens)', fontsize=11)
    fig.supylabel('mean score over 30 seeds', fontsize=11)
    fig.tight_layout()
    save(fig, SLUG, 'tasks-by-length.svg')


def fig_per_seed():
    fig, ax = new(7.0, 3.4)
    levels = [0] + LENGTHS
    lab = ['<1k'] + XT
    for i, m in enumerate(MODELS):
        r = S['models'][m]['suite']
        vals = r['per_seed']
        counts = {L: vals.count(L) for L in levels}
        for j, L in enumerate(levels):
            if counts[L]:
                ax.scatter([j], [i], s=18 * counts[L], color=C.series[i], alpha=0.85)
                ax.annotate(str(counts[L]), (j, i), xytext=(0, 9), textcoords='offset points', ha='center',
                            color=C.text, fontsize=10)
        pooled = r['L_max']
        ax.scatter([levels.index(pooled)], [i], s=160, facecolors='none', edgecolors=C.text, lw=1.5)
    ax.set_yticks(range(len(MODELS)), [f'{NAME[m]}' for m in MODELS])
    ax.set_xticks(range(len(levels)), lab)
    ax.set_ylim(-0.6, len(MODELS) - 0.3)
    ax.set_xlabel('effective length reported by one seed (seven examples per length)')
    ax.set_ylabel('model')
    fig.tight_layout()
    save(fig, SLUG, 'per-seed-effective-length.svg')


def fig_threshold():
    fig, ax = new(7.0, 3.6)
    taus = np.array(S['sensitivity']['tau'])
    for i, m in enumerate(MODELS):
        for key, ls in [('suite', '-'), ('niah', ':')]:
            y = [eff_x(L) for L in S['sensitivity']['models'][m][key]]
            ax.step(taus, np.array(y) + (i - 1) * 0.05, where='post', color=C.series[i], ls=ls, lw=1.8)
        ax.plot([], [], color=C.series[i], lw=1.8, label=NAME[m])
    ax.axvline(S['tau'], color=C.muted, lw=1, ls='--')
    ax.set_yticks([eff_x(0)] + list(X), ['<1k'] + XT)
    ax.set_xlabel('threshold $\\tau$')
    ax.set_ylabel('effective length')
    ax.plot([], [], color=C.text, ls='-', label='seven-task mean')
    ax.plot([], [], color=C.text, ls=':', label='single needle')
    ax.legend(loc='lower left', fontsize=9, ncol=2)
    fig.tight_layout()
    save(fig, SLUG, 'threshold-sensitivity.svg')


if __name__ == '__main__':
    fig_suite()
    fig_tasks()
    fig_per_seed()
    fig_threshold()
