"""Figure for /library/maximum-likelihood-estimation.

Reads tools/experiments/statistics/data/maximum-likelihood-estimation.json
(run tools/experiments/statistics/maximum-likelihood-estimation.py first).
Run:  python tools/figures/maximum-likelihood-estimation.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'maximum-likelihood-estimation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def profile():
    fig, ax = new(7.2, 4.0)
    k = np.array(D['kgrid'])
    ax.plot(k, D['profile'], color=C.series[0])
    ax.axhline(D['lpois'], color=C.series[1], linestyle='--', linewidth=1.4)
    ax.text(24, D['lpois'] + 6, f"Poisson: {D['lpois']:,.2f}".replace('-', '−'), color=C.text, fontsize=10)
    it = D['newton_50']
    ax.plot([p[0] for p in it], [p[1] for p in it], 'o', color=C.series[3], markersize=6, zorder=3)
    for i, (kk, ll) in enumerate(it[:5]):
        ax.text(kk * 1.07, ll - 5, str(i), color=C.text, fontsize=10, ha='left', va='top')
    ax.text(D['khat'], D['lnb'] + 8, f"maximum at k = {D['khat']:.2f}", color=C.text, fontsize=10, ha='center')
    ax.set_xscale('log')
    ax.set_xlim(20, 3000)
    ax.set_ylim(D['lpois'] - 20, D['lnb'] + 30)
    ax.set_xlabel('shape k (logarithmic scale)')
    ax.set_ylabel('profile log-likelihood')
    ax.set_xticks([20, 50, 100, 200, 500, 1000, 3000])
    ax.set_xticklabels(['20', '50', '100', '200', '500', '1,000', '3,000'])
    ax.minorticks_off()
    out(fig, 'negative-binomial-profile.svg')


profile()
