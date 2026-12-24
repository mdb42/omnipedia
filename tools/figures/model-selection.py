"""Figures for /library/model-selection.

Reads tools/experiments/data-science/data/model-selection.json
(run tools/experiments/data-science/model-selection.py first).
Run:  python tools/figures/model-selection.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'model-selection'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def criteria():
    rows = D['dia']
    k = np.array([r['k'] for r in rows])
    fig, ax = new(7, 3.6)
    sel = k >= 2
    for key, col, lab, dy in (('aic', C.series[0], 'AIC', 0), ('bic', C.series[1], 'BIC', 0)):
        v = np.array([r[key] for r in rows])
        v = v - v.min()
        ax.plot(k[sel], v[sel], color=col, marker='o', markersize=4)
        j = int(np.argmin(v))
        ax.scatter([k[j]], [0], s=110, facecolors='none', edgecolors=col, linewidths=1.6, zorder=5)
    cp = np.array([r['cp'] for r in rows])
    s2 = (rows[-1]['rss'] / (442 - 11))
    cpv = (cp - cp.min()) * 442 / s2          # Cp on the scale of AIC differences
    ax.plot(k[sel], cpv[sel], color=C.series[2], marker='s', markersize=4, linestyle='--')
    ax.text(2.1, 27, 'BIC', color=C.series[1], fontsize=11)
    ax.text(3.15, 28, 'AIC', color=C.series[0], fontsize=11)
    ax.text(8.6, 9, 'Cp (rescaled)', color=C.series[2], fontsize=11)
    ax.set_xticks(k[sel])
    ax.set_ylim(-2, 45)
    ax.set_xlabel('number of inputs in the best subset')
    ax.set_ylabel('difference from the minimum')
    out(fig, 'criteria.svg')


def cv_one_se():
    c = D['cv']
    m, se = np.array(c['mean']), np.array(c['se'])
    k = np.arange(len(m))
    fig, ax = new(7, 3.6)
    sel = k >= 1
    ax.errorbar(k[sel], m[sel], yerr=se[sel], fmt='o', color=C.series[0], ecolor=C.series[0], capsize=3)
    thr = m[c['kmin']] + se[c['kmin']]
    ax.axhline(thr, color=C.series[1], linestyle='--', linewidth=1.3)
    ax.axhline(m[c['kmin']], color=C.muted, linestyle=':', linewidth=1.2)
    ax.text(6.1, thr + 30, f'minimum + 1 SE = {thr:,.0f}', color=C.series[1], fontsize=11)
    ax.scatter([c['k1se']], [m[c['k1se']]], s=150, facecolors='none', edgecolors=C.series[1], linewidths=1.8, zorder=5)
    ax.scatter([c['kmin']], [m[c['kmin']]], s=150, facecolors='none', edgecolors=C.text, linewidths=1.4, zorder=5)
    ax.text(c['k1se'] - 0.2, m[c['k1se']] - 300, 'one-SE\nchoice', color=C.series[1], fontsize=11, ha='center')
    ax.text(c['kmin'], m[c['kmin']] - 230, 'minimum', color=C.text, fontsize=11, ha='center')
    ax.set_xticks(k[sel])
    ax.set_ylim(2500, 4300)
    ax.set_xlabel('number of inputs (best subset found within each training part)')
    ax.set_ylabel('10-fold CV MSE')
    out(fig, 'cv-one-se.svg')


def sim_sizes():
    s = D['sim']['rules']
    rules = ['Cp', 'AIC', 'BIC', 'adjR2', 'CV min', 'CV 1SE']
    labels = ['Cp', 'AIC', 'BIC', 'adjusted R²', 'CV minimum', 'CV one-SE']
    fig, axes = new(9, 4.2, nrows=2, ncols=3, sharex=True, sharey=True)
    for ax, r, lab in zip(axes.flat, rules, labels):
        cnt = np.array(s[r]['counts']) / 1000
        cols = [C.series[2] if i == 3 else C.series[0] for i in range(len(cnt))]
        ax.bar(np.arange(len(cnt)), cnt, color=cols, width=0.8)
        # the true size is also hatched, so it does not rest on colour alone
        ax.bar([3], [cnt[3]], color='none', edgecolor=C.text, hatch='///', width=0.8, linewidth=0)
        ax.set_title(f'{lab}: error {s[r]["pe"]:.2f}', fontsize=11)
        ax.set_xticks([0, 2, 4, 6, 8, 10])
    for ax in axes[1]:
        ax.set_xlabel('size chosen')
    for ax in axes[:, 0]:
        ax.set_ylabel('share')
    fig.tight_layout()
    out(fig, 'simulation-sizes.svg')


criteria()
cv_one_se()
sim_sizes()
