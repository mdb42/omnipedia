"""Figures for /wiki/two-sample-t-test.

Reads tools/experiments/applied-statistics/data/two-sample-t-test.json
(run tools/experiments/applied-statistics/two-sample-t-test.py first).
Run:  python tools/figures/two-sample-t-test.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'two-sample-t-test'  # the experiment script and its data file
PAGE = 'welch-t-test'       # both figures illustrate sections that moved to /wiki/welch-t-test
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, PAGE, name)


def age_groups():
    y, o = np.array(D['pops']['young']), np.array(D['pops']['old'])
    bins = np.arange(70, 232, 4)
    fig, ax = new(7, 3.4)
    ax.hist(y, bins=bins, density=True, color=C.series[0], alpha=0.75, label='aged 18–39')
    # one reading of the older group, 238 mm Hg, lies above 230, the plotted range (the caption states it)
    ax.hist(o, bins=bins, density=True, histtype='step', color=C.series[1], linewidth=2,
            label='aged 60 and over', dropped=1)
    ax.text(125, 0.026, f'aged 18–39 (filled): {len(y):,} adults\nmean {y.mean():.1f}, SD {y.std():.1f}',
            color=C.text, fontsize=11)
    ax.text(165, 0.011, f'aged 60+ (outline): {len(o):,} adults\nmean {o.mean():.1f}, SD {o.std():.1f}',
            color=C.text, fontsize=11)
    ax.set_xlim(70, 230)
    ax.set_xlabel('systolic blood pressure (mm Hg), NHANES 2017–2018')
    ax.set_ylabel('density')
    out(fig, 'age-groups.svg')


def type_i_curve():
    cv = D['curve']
    r = np.array(cv['ratio'])
    fig, ax = new(7, 3.6)
    ax.plot(r, cv['small_big']['pooled'], color=C.series[1], marker='o')
    ax.plot(r, cv['small_big']['welch'], color=C.series[0], marker='s', linestyle='--')
    ax.axhline(0.05, color=C.muted, linewidth=1, linestyle=':')
    ax.set_xscale('log')
    ax.set_xticks(r, [f'{x:g}' for x in r])
    ax.minorticks_off()
    ax.text(2.1, 0.135, 'pooled t', color=C.text, fontsize=11)
    ax.text(2.9, 0.068, 'Welch t', color=C.text, fontsize=11, ha='right')
    ax.text(0.34, 0.062, 'nominal 0.05', color=C.text, fontsize=11)
    ax.text(0.34, 0.16, 'smaller group has\nthe smaller SD:\npooled too cautious', color=C.text, fontsize=11)
    ax.text(1.05, 0.16, 'smaller group has\nthe larger SD:\npooled too liberal', color=C.text, fontsize=11)
    ax.set_ylim(0, 0.28)
    ax.set_xlabel('SD of the group of 10 ÷ SD of the group of 40')
    ax.set_ylabel('Type I error rate, α = 0.05')
    out(fig, 'type-i-error-by-sd-ratio.svg')


age_groups()
type_i_curve()
