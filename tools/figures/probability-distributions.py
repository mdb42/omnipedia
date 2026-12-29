"""Figures for /library/probability-distributions.

Reads tools/experiments/data-science/data/probability-distributions.json
(run tools/experiments/data-science/probability-distributions.py first).
Run:  python tools/figures/probability-distributions.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'probability-distributions'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def models():
    h = D['heights']
    x = np.array(h['h'])
    mu, sd = h['mu'], h['sd']
    c = D['counts']
    fig, (a1, a2) = new(7.2, 3.4, ncols=2)
    # 3 of the 2,630 heights lie below 150 cm, the plotted range (the caption states it)
    a1.hist(x, bins=np.arange(150, 202, 2), density=True, color=C.series[0], alpha=0.75, dropped=3)
    g = np.linspace(148, 202, 300)
    a1.plot(g, np.exp(-0.5 * ((g - mu) / sd) ** 2) / (sd * np.sqrt(2 * np.pi)), color=C.series[1], linewidth=2)
    a1.text(185, 0.045, 'normal\n' + rf'$\mu$ = {mu:.1f}' + '\n' + rf'$\sigma$ = {sd:.2f}', color=C.series[1], fontsize=10)
    a1.set_xlabel("men's height (cm)")
    a1.set_ylabel('density')
    k = np.array(c['k'])[:13]
    w = 0.27
    a2.bar(k - w, np.array(c['data'])[:13], width=w, color=C.series[0], label='data')
    a2.bar(k, np.array(c['poisson'])[:13], width=w, color=C.series[1], label='Poisson')
    a2.bar(k + w, np.array(c['nb'])[:13], width=w, color=C.series[2], label='negative binomial')
    a2.set_xticks(range(0, 13, 2))
    a2.set_xlabel('prescription medicines, past month')
    a2.set_ylabel('share of adults')
    a2.legend(loc='upper right', fontsize=10)
    fig.tight_layout()
    out(fig, 'models.svg')


models()
