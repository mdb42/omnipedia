"""Figures for Finding Similar Documents (/library/document-similarity).

Run with the system python:  python tools/figures/document-similarity.py [png_dir]
Writes SVGs to app/static/wiki/document-similarity/. With png_dir, also writes PNG previews.
The timings are read from tools/experiments/vsm/data/all_pairs_timing.json, written by
tools/experiments/vsm/all_pairs_timing.py (medians of five runs; bars from the fastest to the slowest run).
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'document-similarity'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'vsm' / 'data' / 'all_pairs_timing.json'

RESULT = json.loads(DATA.read_text(encoding='utf-8'))
N = RESULT['settings']['sizes']
METHODS = ('standard', 'parallel', 'sparse')
MEDIAN = {m: [RESULT['sizes'][str(n)]['seconds'][m]['median'] for n in N] for m in METHODS}
LOW = {m: [RESULT['sizes'][str(n)]['seconds'][m]['min'] for n in N] for m in METHODS}
HIGH = {m: [RESULT['sizes'][str(n)]['seconds'][m]['max'] for n in N] for m in METHODS}


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def benchmarks():
    fig, ax = new(7, 4.0)
    marks = {'standard': 'o-', 'parallel': 's-', 'sparse': '^-'}
    for i, name in enumerate(METHODS):
        med, lo, hi = np.array(MEDIAN[name]), np.array(LOW[name]), np.array(HIGH[name])
        ax.errorbar(N, med, yerr=[med - lo, hi - med], fmt=marks[name], color=C.series[i], ms=5,
                    capsize=3, elinewidth=1.2)
        ax.text(N[-1] * 1.12, med[-1], name, color=C.series[i], fontsize=11, va='center')
    x = np.array([N[0], N[-1]])
    ax.plot(x, MEDIAN['standard'][0] * (x / N[0]) ** 2, ':', color=C.muted, lw=1.4)
    ax.text(N[0], 150, 'dotted: slope 2, time ∝ $N^2$', color=C.muted, fontsize=11, rotation=0)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlim(800, 60000)
    ax.set_xticks([1000, 3000, 10000, 30000])
    ax.set_xticklabels(['1,000', '3,000', '10,000', '30,000'])
    ax.set_xlabel('documents $N$ (log scale)')
    ax.set_ylabel('seconds, median of 5 runs (log scale)')
    for name in METHODS:
        slope = np.polyfit(np.log(N[-3:]), np.log(MEDIAN[name][-3:]), 1)[0]
        print(f'{name}: log-log slope over the last three sizes {slope:.2f}')
    finish(fig, 'benchmarks.svg')


if __name__ == '__main__':
    benchmarks()
