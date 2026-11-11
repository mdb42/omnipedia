"""Figures for /library/visualizing-multiple-features.

Reads tools/experiments/data-science/data/visualizing-multiple-features.json
(run tools/experiments/data-science/visualizing-multiple-features.py first).
Run:  python tools/figures/visualizing-multiple-features.py
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'visualizing-multiple-features'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())
LABEL = {'age': 'Age (y)', 'sbp': 'Systolic (mm Hg)', 'bmi': 'BMI (kg/m²)', 'waist': 'Waist (cm)',
         'hdl': 'HDL (mg/dL)'}
SHORT = {'age': 'age', 'sbp': 'systolic', 'dbp': 'diastolic', 'height': 'height', 'weight': 'weight',
         'bmi': 'BMI', 'waist': 'waist', 'hba1c': 'HbA1c', 'chol': 'cholesterol', 'hdl': 'HDL',
         'crp': 'CRP', 'cadmium': 'cadmium'}
# diverging map for correlations: orange (negative) - dark - blue (positive), symmetric around 0
DIV = LinearSegmentedColormap.from_list('div', [C.series[1], '#5a3424', C.surface2, '#1c3f6e', C.series[0]])


def splom():
    S = D['splom']
    X, V = np.array(S['sample']), S['vars']
    p = len(V)
    fig, axs = plt.subplots(p, p, figsize=(8.0, 7.6))
    for i in range(p):
        for j in range(p):
            ax = axs[i, j]
            ax.grid(False)
            if i == j:
                ax.hist(X[:, i], bins=25, color=C.series[0], alpha=0.85)
                ax.set_yticks([])
            elif i > j:
                ax.scatter(X[:, j], X[:, i], s=3, color=C.series[0], alpha=0.25, linewidths=0)
            else:
                r = S['r'][i][j]
                ax.text(0.5, 0.5, f'{r:.2f}', transform=ax.transAxes, ha='center', va='center',
                        fontsize=11 + 10 * abs(r), color=C.text)
                ax.set_xticks([])
                ax.set_yticks([])
                for sp in ax.spines.values():
                    sp.set_visible(False)
            if i < p - 1:
                ax.set_xticklabels([])
            else:
                ax.set_xlabel(LABEL[V[j]], fontsize=10)
            if j > 0:
                ax.set_yticklabels([])
            elif i > 0:
                ax.set_ylabel(LABEL[V[i]], fontsize=10)
            ax.tick_params(labelsize=8)
    axs[0, 0].set_ylabel(LABEL[V[0]], fontsize=10)
    fig.subplots_adjust(wspace=0.08, hspace=0.08)
    save(fig, SLUG, 'splom.svg')


def overplot():
    O = D['overplot']
    a, s, jit = np.array(O['age']), np.array(O['sbp']), np.array(O['jitter'])
    fig, axs = new(10.0, 3.4, ncols=3, sharey=True)
    axs[0].scatter(a, s, s=6, color=C.series[0], linewidths=0)
    axs[0].set_title(f'Opaque: {O["n"]:,} points')
    axs[1].scatter(a + jit, s, s=6, color=C.series[0], alpha=0.12, linewidths=0)
    axs[1].set_title('Jittered, 12% opacity')
    hb = axs[2].hexbin(a, s, gridsize=(31, 20), extent=(17, 81, 70, 240), mincnt=1, cmap='Blues_r', linewidths=0.2,
                       edgecolors=C.bg)
    axs[2].set_title('Hexagonal bins')
    cb = fig.colorbar(hb, ax=axs[2], fraction=0.05, pad=0.02)
    cb.set_label('Adults per hexagon', fontsize=9)
    cb.outline.set_visible(False)
    for ax in axs:
        ax.set_xlabel('Age (years)')
        ax.set_xlim(15, 83)
        ax.set_ylim(70, 240)
    axs[0].set_ylabel('Systolic (mm Hg)')
    save(fig, SLUG, 'overplotting.svg')


def heatmap():
    R = D['corr']
    V, P, order = R['vars'], np.array(R['pearson']), R['order']
    P = P[np.ix_(order, order)].copy()
    np.fill_diagonal(P, np.nan)
    names = [SHORT[V[i]] for i in order]
    fig, ax = new(7.2, 6.2)
    im = ax.imshow(P, cmap=DIV, vmin=-1, vmax=1)
    ax.grid(False)
    ax.set_xticks(range(len(V)))
    ax.set_xticklabels(names, rotation=50, ha='right', fontsize=10)
    ax.set_yticks(range(len(V)))
    ax.set_yticklabels(names, fontsize=10)
    for i in range(len(V)):
        for j in range(len(V)):
            if i != j:
                ax.text(j, i, f'{P[i, j]:.2f}'.replace('0.', '.'), ha='center', va='center', fontsize=8,
                        color=C.text if abs(P[i, j]) < 0.7 else '#ffffff')
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.set_label('Pearson correlation', fontsize=10)
    cb.outline.set_visible(False)
    save(fig, SLUG, 'corr-heatmap.svg')


def pitfalls():
    P = D['pitfalls']
    fig, axs = new(10.6, 3.6, ncols=3)
    a, d = np.array(P['age']), np.array(P['dbp'])
    axs[0].scatter(a + np.array(P['jit']), d, s=4, color=C.series[0], alpha=0.15, linewidths=0)
    g = np.linspace(18, 80, 100)
    axs[0].plot(g, np.polyval(P['dbp_fit'], g), color=C.series[1], lw=2)
    axs[0].set_xlabel('Age (years)')
    axs[0].set_ylabel('Diastolic (mm Hg)')
    axs[0].set_ylim(30, 120)
    axs[0].set_title(f'r = {P["r_ad"]:.2f}, yet a clear curve')
    h, hd, sx = np.array(P['h_height']), np.array(P['h_hdl']), np.array(P['h_sex'])
    for s, col, mk, lab in ((2, C.series[4], 'o', 'women'), (1, C.series[0], '^', 'men')):
        m = sx == s
        axs[1].scatter(h[m], hd[m], s=4, color=col, alpha=0.25, marker=mk, linewidths=0)
        b = np.polyfit(h[m], hd[m], 1)
        gx = np.linspace(np.percentile(h[m], 2), np.percentile(h[m], 98), 10)
        axs[1].plot(gx, np.polyval(b, gx), color=col, lw=2.2)
    b = np.polyfit(h, hd, 1)
    gx = np.linspace(145, 192, 10)
    axs[1].plot(gx, np.polyval(b, gx), color=C.text, lw=1.6, ls='--')
    axs[1].text(146, 112, 'women', color=C.series[4])
    axs[1].text(180, 112, 'men', color=C.series[0])
    axs[1].text(176, 30, 'pooled', color=C.text, fontsize=10)
    axs[1].set_ylim(20, 120)
    axs[1].set_xlabel('Height (cm)')
    axs[1].set_ylabel('HDL (mg/dL)')
    axs[1].set_title(f'Pooled r = {P["r_pool"]:.2f}; within sex ≈ 0')
    axs[2].scatter(P['bmi'], P['crp'], s=4, color=C.series[0], alpha=0.25, linewidths=0)
    axs[2].set_yscale('log')
    axs[2].set_yticks([0.1, 1, 10, 100])
    axs[2].set_yticklabels(['0.1', '1', '10', '100'])
    axs[2].set_xlabel('BMI (kg/m²)')
    axs[2].set_ylabel('CRP (mg/L), log axis')
    axs[2].set_title('r = 0.27 raw, 0.48 on log CRP')
    fig.tight_layout()
    save(fig, SLUG, 'corr-pitfalls.svg')


def multiples():
    M = D['multiples']
    T = np.array(M['table'])   # race, sex, ag, mean, size
    fig, axs = plt.subplots(2, 3, figsize=(9.6, 5.6), sharex=True, sharey=True)
    for ax, rc in zip(axs.ravel(), M['races']):
        for s, col, mk, lab in ((1, C.series[0], '^', 'men'), (2, C.series[4], 'o', 'women')):
            r = T[(T[:, 0] == rc) & (T[:, 1] == s)]
            ax.plot(r[:, 2] + 5, r[:, 3], color=col, marker=mk, ms=5, lw=1.8)
        n = int(T[T[:, 0] == rc, 4].sum())
        ax.set_title(f'{M["names"][str(rc)]} (n = {n:,})', fontsize=10)
        ax.set_ylim(100, 150)
    axs[0, 0].text(18, 128, 'men', color=C.series[0], fontsize=10)
    axs[0, 0].text(42, 108, 'women', color=C.series[4], fontsize=10)
    for ax in axs[1]:
        ax.set_xlabel('Age group (midpoint)')
        ax.set_xticks([15, 35, 55, 75])
        ax.set_xticklabels(['18-19', '30s', '50s', '70+'])
    for ax in axs[:, 0]:
        ax.set_ylabel('Mean systolic (mm Hg)')
    fig.tight_layout()
    save(fig, SLUG, 'small-multiples.svg')


def parallel():
    W = D['wine']
    X, y, means = np.array(W['X']), np.array(W['y']), np.array(W['means'])
    names = [n.replace('od280/od315_of_diluted_wines', 'OD280/OD315').replace('_', ' ') for n in W['names']]
    order = np.argsort(-(means[0] - means[2]))      # axes ordered by cultivar 1 minus cultivar 3
    fig, ax = new(10.0, 4.4)
    xs = np.arange(len(names))
    cols = [C.series[0], C.series[1], C.series[2]]
    for k in range(3):
        for row in X[y == k]:
            ax.plot(xs, row[order], color=cols[k], alpha=0.2, lw=0.7)
    for k, ls in zip(range(3), ['-', '--', '-.']):
        ax.plot(xs, means[k][order], color=cols[k], lw=3, ls=ls, label=f'cultivar {k + 1} mean')
    ax.set_xticks(xs)
    ax.set_xticklabels([names[i] for i in order], rotation=35, ha='right', fontsize=9)
    ax.set_ylabel('Standardized value')
    ax.set_ylim(-3.5, 4.5)
    ax.grid(axis='y', visible=False)
    ax.legend(loc='upper right', fontsize=9, ncol=3)
    save(fig, SLUG, 'parallel-coordinates.svg')


splom()
overplot()
heatmap()
pitfalls()
multiples()
parallel()
