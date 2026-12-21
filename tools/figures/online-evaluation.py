"""Figures for /library/online-evaluation.

Reads tools/experiments/online/online.json (online_examples.py) and
tools/experiments/cranfield/data/interleaving.json (interleaving_sim.py); run those first.
Run:  python tools/figures/online-evaluation.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'online-evaluation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
EXP = Path(__file__).resolve().parents[1] / 'experiments'
ONLINE = json.loads((EXP / 'online' / 'online.json').read_text())
SIM = json.loads((EXP / 'cranfield' / 'data' / 'interleaving.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def position_bias():
    rel = np.array(SIM['relevant_by_rank'])
    clk = np.array(SIM['click_rate_by_rank'])
    r = np.arange(1, len(rel) + 1)
    fig, ax = new(7, 3.4)
    ax.bar(r, rel, width=0.6, color=C.series[0], alpha=0.9)
    ax.plot(r, clk, color=C.series[1], marker='D', markersize=5)
    ax.set_xticks(r)
    ax.set_xlabel('rank in the BM25 results')
    ax.set_ylabel('share of queries')
    ax.set_ylim(0, 0.5)
    ax.text(4.7, 0.45, 'result at this rank is relevant (bars)', color=C.series[0], fontsize=11)
    ax.text(4.7, 0.39, 'result at this rank is clicked (line, simulated)', color=C.series[1], fontsize=11)
    out(fig, 'position-bias.svg')


def sample_sizes():
    S = ONLINE['sample_size']
    p0 = S['p0']
    z = S['z_alpha'] + S['z_beta']
    d = np.logspace(np.log10(0.001), np.log10(0.05), 100)
    n = 2 * z ** 2 * (p0 * (1 - p0) + (p0 + d) * (1 - p0 - d)) / 2 / d ** 2
    fig, (a1, a2) = new(7, 3.6, ncols=2, gridspec_kw={'width_ratios': [1.2, 1]})
    a1.plot(d * 100, n, color=C.series[0])
    for row in S['rows']:
        a1.plot(row['delta'] * 100, row['n_exact'], 'o', color=C.series[0], markersize=5)
        a1.text(row['delta'] * 100 * 1.12, row['n_exact'], f"{row['n_exact']:,.0f}", fontsize=10,
                color=C.text, va='bottom')
    a1.set_xscale('log')
    a1.set_yscale('log')
    a1.set_xticks([0.1, 0.2, 0.5, 1, 2, 5])
    a1.set_xticklabels(['0.1', '0.2', '0.5', '1', '2', '5'])
    a1.set_xlabel('difference to detect (points of click rate)')
    a1.set_ylabel('users per group')
    a1.set_title('A/B test, click rate 40%', fontsize=11, loc='left')
    D = SIM['designs']
    labels = ['identical\nusers', 'varied\nusers']
    x = np.arange(2)
    ab = [D['uniform']['n_ab']['median'], D['varied']['n_ab']['median']]
    il = [D['uniform']['n_il']['median'], D['varied']['n_il']['median']]
    a2.bar(x - 0.18, [v / 1000 for v in ab], width=0.34, color=C.series[1], label='A/B test')
    a2.bar(x + 0.18, [v / 1000 for v in il], width=0.34, color=C.series[2], hatch='//',
           edgecolor=C.bg, label='interleaving')
    for xi, v in zip(x, ab):
        a2.text(xi - 0.18, v / 1000 + 1.5, f'{v / 1000:.0f}k', ha='center', fontsize=10, color=C.text)
    for xi, v in zip(x, il):
        a2.text(xi + 0.18, v / 1000 + 1.5, f'{v / 1000:.0f}k', ha='center', fontsize=10, color=C.text)
    a2.set_xticks(x)
    a2.set_xticklabels(labels)
    a2.set_ylabel('impressions for 80% power (thousands)')
    a2.set_title('simulated, stemmed vs. unstemmed', fontsize=11, loc='left')
    a2.legend(loc='upper left', fontsize=10)
    a2.set_ylim(0, max(ab) / 1000 * 1.35)
    a2.grid(axis='x', visible=False)
    fig.tight_layout()
    out(fig, 'sample-sizes.svg')


if __name__ == '__main__':
    position_bias()
    sample_sizes()
