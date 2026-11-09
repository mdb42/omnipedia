"""Figures for Finding Similar Documents (/wiki/document-similarity).

Run with the system python:  python tools/figures/document-similarity.py [png_dir]
Writes SVGs to app/static/wiki/document-similarity/. With png_dir, also writes PNG previews.
The timings are the HW03 benchmark table in the article (seconds, the author's machine).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'document-similarity'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None

N = [1000, 2000, 3000, 4000, 5000, 15000, 30000]
TIMES = {
    'standard': [2.84, 9.90, 18.52, 31.82, 48.57, 449.50, 1928.29],
    'parallel': [11.96, 15.17, 18.06, 22.33, 25.76, 101.26, 368.93],
    'sparse': [1.01, 1.99, 3.00, 4.07, 4.97, 20.97, 55.89],
}


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def benchmarks():
    fig, ax = new(7, 4.0)
    marks = {'standard': 'o-', 'parallel': 's-', 'sparse': '^-'}
    for i, (name, t) in enumerate(TIMES.items()):
        ax.plot(N, t, marks[name], color=C.series[i], ms=5)
        ax.text(N[-1] * 1.12, t[-1], name, color=C.series[i], fontsize=11, va='center')
    x = np.array([1000, 30000])
    ax.plot(x, TIMES['standard'][0] * (x / 1000) ** 2, ':', color=C.muted, lw=1.4)
    ax.text(1000, 300, 'dotted: slope 2, time ∝ $N^2$', color=C.muted, fontsize=11, rotation=0)
    ax.set_xscale('log')
    ax.set_yscale('log')
    ax.set_xlim(800, 60000)
    ax.set_xticks([1000, 3000, 10000, 30000])
    ax.set_xticklabels(['1,000', '3,000', '10,000', '30,000'])
    ax.set_xlabel('documents $N$ (log scale)')
    ax.set_ylabel('seconds (log scale)')
    for name, t in TIMES.items():
        slope = np.polyfit(np.log(N[-3:]), np.log(t[-3:]), 1)[0]
        print(f'{name}: log-log slope over the last three sizes {slope:.2f}')
    finish(fig, 'benchmarks.svg')


if __name__ == '__main__':
    benchmarks()
