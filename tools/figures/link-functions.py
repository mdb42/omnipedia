"""Figure for /library/link-functions.

Reads tools/experiments/statistics/data/link-functions.json
(run tools/experiments/statistics/link-functions.py first). System Python.
Run:  python tools/figures/link-functions.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'link-functions'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def links():
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.9), sharey=True)
    ages = np.array(D['ages'])
    styles = [('logit', '-', 'logit'), ('cloglog', (0, (5, 2)), 'complementary log-log'),
              ('log', (0, (2, 2)), 'log'), ('identity', (0, (6, 2, 1, 2)), 'identity')]
    for o, ax in zip((0, 1), axes):
        pts = [p for p in D['points'] if p['obese'] == o]
        x = [p['mid'] for p in pts]
        pr = [p['cases'] / p['n'] for p in pts]
        se = [np.sqrt(v * (1 - v) / p['n']) for v, p in zip(pr, pts)]
        ax.errorbar(x, pr, yerr=[1.96 * s for s in se], fmt='o', color=C.text, ecolor=C.muted,
                    elinewidth=1, capsize=2, markersize=5, zorder=5, label='observed, age band')
        for (key, ls, lab), c in zip(styles, [C.series[0], C.series[2], C.series[3], C.series[4]]):
            ax.plot(ages, D['curves'][key][str(o)], linestyle=ls, color=c, linewidth=1.8, label=lab)
        ax.set_title('not obese (BMI under 30)' if o == 0 else 'obese (BMI 30 or more)', fontsize=11)
        ax.set_xlabel('age (years)')
        ax.set_xlim(16, 82)
        ax.set_ylim(-0.01, 0.6)
    axes[0].set_ylabel('share with diabetes')
    axes[1].legend(fontsize=9, loc='upper left')
    fig.tight_layout()
    out(fig, 'links-by-age.svg')


links()
