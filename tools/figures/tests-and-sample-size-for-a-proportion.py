"""Figures for /wiki/tests-and-sample-size-for-a-proportion.

Reads tools/experiments/applied-statistics/data/tests-and-sample-size-for-a-proportion.json
(run tools/experiments/applied-statistics/tests-and-sample-size-for-a-proportion.py first).
Run:  python tools/figures/tests-and-sample-size-for-a-proportion.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'tests-and-sample-size-for-a-proportion'

PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def size():
    s = D['size']
    fig, ax = new(7.5, 3.5)
    ax.plot(s['n'], s['z'], color=C.series[0], label='z test (null SE)', linewidth=1.4)
    ax.plot(s['n'], s['exact'], color=C.series[2], linestyle='--', label='exact binomial test', linewidth=1.4)
    ax.axhline(0.05, color=C.muted, linewidth=1)
    ax.set_ylim(0, 0.08)
    ax.set_xlim(10, 200)
    ax.legend(frameon=False, fontsize=11, loc='lower right')
    ax.set_xlabel('sample size n')
    ax.set_ylabel('actual Type I error,\np0 = 0.224, α = 0.05')
    out(fig, 'actual-size.svg')


def power():
    s = D['power']
    fig, ax = new(7.5, 3.5)
    ax.plot(s['n'], s['z'], color=C.series[0], label='z test', linewidth=1.4)
    ax.plot(s['n'], s['exact'], color=C.series[2], linestyle='--', label='exact test', linewidth=1.4)
    ax.axhline(0.8, color=C.muted, linewidth=1)
    ax.axvline(s['nform'], color=C.series[3], linewidth=1, linestyle=':')
    ax.text(s['nform'] + 2, 0.66, f"formula: n = {s['nform']}", color=C.text, fontsize=11)
    ax.set_xlim(100, 260)
    ax.legend(frameon=False, fontsize=11, loc='lower right')
    ax.set_xlabel('sample size n')
    ax.set_ylabel('exact power, p1 = 0.318')
    out(fig, 'power-sawtooth.svg')


size()
power()
