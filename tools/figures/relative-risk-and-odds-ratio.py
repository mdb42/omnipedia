"""Figures for /wiki/relative-risk-and-odds-ratio.

Reads tools/experiments/applied-statistics/data/relative-risk-and-odds-ratio.json
(run tools/experiments/applied-statistics/relative-risk-and-odds-ratio.py first).
Run:  python tools/figures/relative-risk-and-odds-ratio.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'relative-risk-and-odds-ratio'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def or_vs_rr():
    """OR / RR = (1 - p2) / (1 - RR p2) against the risk p2 in the unexposed, for three RRs."""
    fig, ax = new(7, 3.8)
    for i, rr in enumerate([1.5, 2.0, 3.0]):
        top = (3.0 - 1) / (3.0 * rr - 1)       # p2 at which the ratio reaches 3
        p2 = np.linspace(0.0005, top, 300)
        ax.plot(p2, (1 - p2) / (1 - rr * p2), color=C.series[i], linewidth=1.6)
        ax.text(top + 0.008, 2.9, f'RR = {rr:g}', color=C.series[i], va='center', fontsize=11)
    for pt, mk in zip(D['points'], ['o', 's', '^', 'D', 'v', 'P']):
        ax.plot(pt['p2'], pt['orr'] / pt['rr'], mk, color=C.text, markersize=6, markerfacecolor='none')
    short = {'obesity, diabetes, 18-39': 'O, D 18-39', 'obesity, diabetes, 40-59': 'O, D 40-59',
             'obesity, diabetes, 60+': 'O, D 60+', 'obesity, diabetes, all': 'O, D all ages',
             'obesity, hypertension, all': 'O, H', 'diabetes, hypertension, all': 'D, H'}
    nudge = {'O, D 18-39': (0.004, -0.12), 'O, D 40-59': (0.004, 0.12), 'O, D 60+': (0.012, -0.06),
             'O, D all ages': (0.012, -0.1), 'O, H': (0.012, 0.0), 'D, H': (0.012, 0.0)}
    for pt in D['points']:
        lab = short[pt['label']]
        dx, dy = nudge[lab]
        ax.text(pt['p2'] + dx, pt['orr'] / pt['rr'] + dy, lab, color=C.text, fontsize=10,
                ha='left' if dx > 0 else ('right' if dx < 0 else 'center'), va='center')
    ax.axhline(1, color=C.muted, linewidth=1)
    ax.set_xlim(0, 0.72)
    ax.set_ylim(0.8, 3.0)
    ax.set_xlabel('risk in the unexposed group, $p_2$')
    ax.set_ylabel('odds ratio / relative risk')
    out(fig, 'or-over-rr.svg')


def case_control():
    pop = D['pop']
    fig, ax = new(7, 3.4)
    rows = [('odds ratio, 1:1', D['cc_150']['ors'], C.series[0]),
            ('"relative risk", 1:1', D['cc_150']['rrs'], C.series[1]),
            ('odds ratio, 1:3', D['cc_450']['ors'], C.series[0]),
            ('"relative risk", 1:3', D['cc_450']['rrs'], C.series[1])]
    for i, (lab, vals, col) in enumerate(rows):
        y = len(rows) - 1 - i
        jitter = (np.arange(len(vals)) % 5 - 2) * 0.06
        ax.plot(vals, y + jitter, 'o', color=col, markersize=4.5, alpha=0.85)
        ax.plot([np.median(vals)] * 2, [y - 0.3, y + 0.3], color=C.text, linewidth=2)
    ax.axvline(pop['orr'], color=C.series[0], linestyle='--', linewidth=1.2)
    ax.axvline(pop['rr'], color=C.series[1], linestyle=':', linewidth=1.4)
    ax.text(pop['orr'] + 0.03, 3.55, f"population OR {pop['orr']:.2f}", color=C.series[0], fontsize=10)
    ax.text(pop['rr'] - 0.03, 3.55, f"population RR {pop['rr']:.2f}", color=C.series[1], fontsize=10,
            ha='right')
    ax.set_yticks(range(len(rows)), [r[0] for r in rows][::-1])
    ax.set_ylim(-0.6, 3.85)
    ax.set_xlabel('estimate from 150 cases and 150 or 450 controls (30 samples each)')
    ax.grid(axis='y', visible=False)
    out(fig, 'case-control.svg')


or_vs_rr()
case_control()
