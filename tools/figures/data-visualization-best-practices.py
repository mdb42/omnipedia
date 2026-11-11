"""Figures for /library/data-visualization-best-practices.

Reads tools/experiments/data-science/data/data-visualization-best-practices.json
(run tools/experiments/data-science/data-visualization-best-practices.py first).
Run:  python tools/figures/data-visualization-best-practices.py
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'data-visualization-best-practices'
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def perception():
    B = D['bp']
    S = np.array(B['shares'])
    names, groups = B['names'], B['groups']
    cols = [C.seq[8], C.seq[6], C.seq[3], C.seq[0]]
    fig, (a1, a2, a3) = new(10.4, 3.8, ncols=3, gridspec_kw=dict(width_ratios=[1, 1.1, 1.3]))
    a1.pie(S[1], colors=cols, startangle=90, counterclock=False,
           wedgeprops=dict(edgecolor=C.bg, linewidth=1.2))
    a1.set_title(f'Ages {groups[1]}: angle and area')
    for k, nm in enumerate(names):
        a1.text(1.25 if k < 2 else -1.25, 0.9 - 0.25 * k if k < 2 else -0.6 + 0.25 * (k - 2), '', fontsize=9)
    x = np.arange(len(groups))
    bottom = np.zeros(len(groups))
    for k, nm in enumerate(names):
        a2.bar(x, 100 * S[:, k], bottom=100 * bottom, color=cols[k], width=0.6, edgecolor=C.bg, lw=1)
        bottom += S[:, k]
    for k, nm in enumerate(names):
        y = 100 * (S[-1, :k].sum() + S[-1, k] / 2)
        a2.text(2.36, y, nm, va='center', fontsize=9, color=C.text)
    a2.set_xticks(x)
    a2.set_xticklabels(groups)
    a2.set_xlim(-0.5, 3.2)
    a2.set_ylabel('Percent of age group')
    a2.set_xlabel('Age group')
    a2.set_title('Stacked: lengths, no common base')
    a2.grid(axis='x', visible=False)
    mk = ['o', 's', '^']
    for g in range(len(groups)):
        a3.plot(100 * S[g], np.arange(4) + (g - 1) * 0.18, mk[g], color=C.series[g], ms=7, label=f'ages {groups[g]}')
    a3.set_yticks(range(4))
    a3.set_yticklabels(names)
    a3.set_xlim(0, 70)
    a3.set_xlabel('Percent of age group')
    a3.invert_yaxis()
    a3.legend(fontsize=9, loc='lower right')
    a3.set_title('Dot chart: position on one scale')
    leg_h = [plt.Rectangle((0, 0), 1, 1, color=c) for c in cols]
    a1.legend(leg_h, names, loc='lower center', bbox_to_anchor=(0.5, -0.22), ncol=2, fontsize=9)
    fig.tight_layout()
    save(fig, SLUG, 'perception.svg')


def colormaps_fig():
    M = D['maps']
    t = np.linspace(0, 1, 256)
    fig = plt.figure(figsize=(9.0, 4.6))
    gs = fig.add_gridspec(5, 2, width_ratios=[1.6, 1], hspace=0.6, wspace=0.25)
    ax = fig.add_subplot(gs[:, 0])
    sty = {'jet': ('-', C.series[1]), 'hsv': (':', C.series[4]), 'viridis': ('-', C.series[2]),
           'cividis': ('--', C.series[3]), 'gray': ('-.', C.muted)}
    for name, (ls, col) in sty.items():
        ax.plot(t, M[name]['L'], ls=ls, color=col, lw=2)
    ax.text(0.62, 99, 'jet', color=C.series[1])
    ax.text(0.12, 99, 'hsv', color=C.series[4])
    ax.text(0.8, 60, 'viridis', color=C.series[2])
    ax.text(0.5, 40, 'cividis', color=C.series[3])
    ax.text(0.1, 5, 'gray', color=C.muted)
    ax.set_xlabel('Position along the colour map (data value, scaled 0 to 1)')
    ax.set_ylabel('CIELAB lightness L*')
    ax.set_ylim(0, 105)
    ax.set_title('Lightness should rise steadily with the value')
    for i, name in enumerate(['jet', 'hsv', 'viridis', 'cividis', 'gray']):
        a = fig.add_subplot(gs[i, 1])
        rgb = np.array(M[name]['rgb'])[None, :, :]
        a.imshow(rgb, aspect='auto', extent=(0, 1, 0, 1))
        a.set_xticks([])
        a.set_yticks([])
        a.grid(False)
        for sp in a.spines.values():
            sp.set_visible(False)
        a.set_ylabel(name, rotation=0, ha='right', va='center', fontsize=10)
    save(fig, SLUG, 'colormaps.svg')


def lstar_to_gray(L):
    y = ((L + 16) / 116) ** 3 if L > 8 else L / 903.3
    c = 12.92 * y if y <= 0.0031308 else 1.055 * y ** (1 / 2.4) - 0.055
    return (c, c, c)


def cvd_fig():
    P = D['cvd']
    rows = ['normal', 'protanopia', 'deuteranopia', 'lightness only']
    fig, ax = new(8.4, 3.6)
    ax.set_xlim(0, len(P) * 3)
    ax.set_ylim(len(rows), -0.6)
    ax.axis('off')
    labels = ['red / green\n(tab:red, tab:green)', 'pure red / green', 'blue / orange\n(this site)',
              'blue / vermilion\n(Okabe and Ito)']
    for j, (name, row) in enumerate(P.items()):
        for i, r in enumerate(rows):
            if r == 'normal':
                cs, de = row['hex'], row['normal']
            elif r == 'lightness only':
                cs, de = [lstar_to_gray(L) for L in row['L']], abs(row['L'][0] - row['L'][1])
            else:
                cs, de = row[r + '_hex'], row[r]
            for k in range(2):
                ax.add_patch(plt.Rectangle((3 * j + 0.25 + 1.15 * k, i + 0.1), 1.05, 0.62, color=cs[k]))
            ax.text(3 * j + 1.4, i + 0.95, f'ΔE {de:.0f}', ha='center', va='center', fontsize=9, color=C.text)
        ax.text(3 * j + 1.4, -0.35, labels[j], ha='center', va='center', fontsize=9.5)
    for i, r in enumerate(rows):
        ax.text(-0.1, i + 0.42, r, ha='right', va='center', fontsize=10)
    save(fig, SLUG, 'cvd.svg')


perception()
colormaps_fig()
cvd_fig()
