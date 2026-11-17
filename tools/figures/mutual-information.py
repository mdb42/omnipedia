"""Figure for /library/mutual-information.

distance.svg: mutual information between two characters of the Tiny Shakespeare text d positions
apart, d = 1..64, on a logarithmic scale, with the range of the same quantity for adjacent
characters in 30 shuffles of the text (seeds 0..29) as a band.

Run with the system python:  python tools/figures/mutual-information.py
Reads tools/experiments/statistics/data/mutual-information.json, written by
tools/experiments/statistics/mutual-information.py (run that first).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'mutual-information'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))
ds, mi, sh = d['d'], d['mi_bits'], d['shuffled']

fig, ax = new(7, 4.2)
ax.axhspan(sh['min'], sh['max'], color=C.series[1], alpha=0.45, lw=0)
ax.plot(ds, mi, color=C.series[0], marker='o', ms=3.5, lw=1.6)
ax.set_yscale('log')
ax.set_xlim(0, 66)
ax.set_ylim(0.0015, 2.2)
ax.set_xlabel('distance d between the two characters')
ax.set_ylabel('mutual information (bits, log scale)')
ax.set_xticks([1, 8, 16, 24, 32, 40, 48, 56, 64])
ax.set_yticks([0.01, 0.1, 1])
ax.set_yticks([0.002, 0.005, 0.02, 0.05, 0.2, 0.5], minor=True)
ax.set_yticklabels(['0.01', '0.1', '1'])
ax.set_yticklabels(['0.002', '0.005', '0.02', '0.05', '0.2', '0.5'], minor=True)
ax.tick_params(axis='y', which='minor', labelsize=11, labelcolor=C.text, color=C.muted)
ax.text(3.0, mi[0], f'd = 1: {mi[0]:.4f} bits', color=C.series[0], fontsize=11, va='center')
dmin = min(range(len(mi)), key=mi.__getitem__)
ax.annotate(f'lowest: {mi[dmin]:.4f} at d = {ds[dmin]}', (ds[dmin], mi[dmin]), xytext=(15, 0.03), color=C.text, fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
dpk = max(range(dmin, len(mi)), key=mi.__getitem__)
ax.annotate(f'second hump, highest: {mi[dpk]:.4f} at d = {ds[dpk]}', (ds[dpk], mi[dpk]), xytext=(30, 0.06), color=C.text, fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.text(65.5, sh['min'] * 0.93, f'30 shuffles, adjacent characters: {sh["min"]:.4f} to {sh["max"]:.4f} bits',
        color=C.series[1], fontsize=11, ha='right', va='top')
if PNG:
    fig.savefig(Path(PNG) / 'distance.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'distance.svg')
