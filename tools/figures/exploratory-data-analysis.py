"""Figures for /library/exploratory-data-analysis.

Reads tools/experiments/data-science/data/exploratory-data-analysis.json
(run tools/experiments/data-science/exploratory-data-analysis.py first).
Run:  python tools/figures/exploratory-data-analysis.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'exploratory-data-analysis'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
NAMES = {'age': 'Age (years)', 'sbp': 'Systolic (mm Hg)', 'dbp': 'Diastolic (mm Hg)', 'height': 'Height (cm)',
         'weight': 'Weight (kg)', 'bmi': 'BMI (kg/m²)', 'waist': 'Waist (cm)', 'hba1c': 'HbA1c (%)',
         'chol': 'Cholesterol (mg/dL)', 'hdl': 'HDL (mg/dL)', 'crp': 'CRP (mg/L), log', 'cadmium': 'Cadmium (µg/L), log',
         'lead': 'Lead (µg/dL), log', 'n_rx': 'Prescription medicines'}
LOG = {'crp', 'cadmium', 'lead'}


def missing():
    M = D['missing']
    cols, cnt, n = M['cols'], np.array(M['counts']), M['n']
    order = np.argsort(cnt)
    fig, (a1, a2) = new(9.6, 3.8, ncols=2, gridspec_kw=dict(width_ratios=[1, 1.2]))
    a1.barh(range(len(cols)), 100 * cnt[order] / n, color=C.series[0], height=0.65)
    a1.set_yticks(range(len(cols)))
    a1.set_yticklabels([cols[i] for i in order], fontsize=9)
    for k, i in enumerate(order):
        a1.text(100 * cnt[i] / n + 0.1, k, f'{cnt[i]}', va='center', fontsize=8)
    a1.set_xlabel(f'Percent of {n:,} adults missing')
    a1.set_xlim(0, 8.5)
    a1.grid(axis='y', visible=False)
    a1.set_title('Missing values by column')
    x = np.arange(len(M['age_groups']))
    sty = {'sbp': ('o', '-', C.series[0], 'systolic'), 'waist': ('s', '--', C.series[1], 'waist'),
           'chol': ('^', '-.', C.series[2], 'cholesterol'), 'cadmium': ('D', ':', C.series[3], 'cadmium')}
    for k, (mk, ls, col, lab) in sty.items():
        y = 100 * np.array(M['by_age'][k])
        a2.plot(x, y, marker=mk, ls=ls, color=col, ms=5)
        dy = {'sbp': 0.45, 'chol': -0.45}.get(k, 0)
        a2.text(x[-1] + 0.12, y[-1] + dy, lab, color=col, va='center', fontsize=9)
    a2.set_xticks(x)
    a2.set_xticklabels(M['age_groups'])
    a2.set_xlim(-0.3, 6.3)
    a2.set_ylim(0, 12.5)
    a2.set_xlabel('Age group')
    a2.set_ylabel('Percent missing')
    a2.set_title('Who is missing, by age')
    fig.tight_layout()
    save(fig, SLUG, 'missingness.svg')


def univariate():
    U = D['univariate']
    cols = list(U)
    fig, axs = plt.subplots(4, 4, figsize=(10.0, 8.0))
    for ax, c in zip(axs.ravel(), cols):
        x = np.array(U[c])
        if c in LOG:
            bins = np.logspace(np.log10(x.min()), np.log10(x.max()), 40)
            # Pin the end edges to the data: 10**log10(m) can land a hair above m and drop the minimum.
            bins[0], bins[-1] = x.min(), x.max()
            n, _, _ = ax.hist(x, bins=bins, color=C.series[1])
            assert n.sum() == len(x), (c, n.sum(), len(x))
            ax.set_xscale('log')
            tk = [t for t in (0.1, 1, 10, 100) if x.min() * 0.9 <= t <= x.max() * 1.1]
            ax.set_xticks(tk)
            ax.set_xticklabels([f'{t:g}' for t in tk])
        elif c == 'n_rx':
            v, k = np.unique(x, return_counts=True)
            ax.bar(v, k, width=0.8, color=C.series[0])
        else:
            # Whole-number ages get one bin per year; 40 equal bins over 63 ages would draw a comb.
            bins = np.arange(x.min() - 0.5, x.max() + 1.0, 1.0) if c == 'age' else 40
            n, _, _ = ax.hist(x, bins=bins, color=C.series[0])
            assert n.sum() == len(x), (c, n.sum(), len(x))
        ax.set_title(NAMES[c], fontsize=10)
        ax.set_yticks([])
        ax.tick_params(labelsize=8)
        ax.grid(axis='y', visible=False)
    for ax in axs.ravel()[len(cols):]:
        ax.axis('off')
    fig.tight_layout()
    save(fig, SLUG, 'univariate-grid.svg')


def cadmium():
    Cd = D['cadmium']
    lod = D['cd_lod']
    bins = np.logspace(np.log10(0.05), np.log10(14), 45)
    fig, axs = plt.subplots(3, 1, figsize=(7.4, 5.4), sharex=True)
    for ax, (g, col) in zip(axs, (('never', C.series[0]), ('former', C.series[2]), ('current', C.series[1]))):
        x = np.array(Cd[g]['x'])
        w = np.full(len(x), 100 / len(x))
        ax.hist(x, bins=bins, weights=w, color=col)
        ax.axvline(lod, color=C.muted, ls=':', lw=1)
        ax.axvline(Cd[g]['median'], color=C.text, lw=1.2)
        ax.text(0.99, 0.8, f'{g} smokers (n = {Cd[g]["n"]:,}), median {Cd[g]["median"]:.2f}',
                transform=ax.transAxes, ha='right', fontsize=10)
        ax.set_ylabel('% of group')
        ax.set_ylim(0, 25)
    axs[0].text(lod * 1.05, 20, 'detection limit 0.10', color=C.muted, fontsize=9)
    axs[-1].set_xscale('log')
    axs[-1].set_xticks([0.07, 0.1, 0.3, 1, 3, 10])
    axs[-1].set_xticklabels(['0.07', '0.1', '0.3', '1', '3', '10'])
    axs[-1].set_xlabel('Blood cadmium (µg/L), log axis')
    fig.tight_layout()
    save(fig, SLUG, 'cadmium-smoking.svg')


missing()
univariate()
cadmium()
