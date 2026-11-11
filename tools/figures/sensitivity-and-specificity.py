"""Figures for /wiki/sensitivity-and-specificity.

Reads tools/experiments/applied-statistics/data/sensitivity-and-specificity.json
(run tools/experiments/applied-statistics/sensitivity-and-specificity.py first).
Run:  python tools/figures/sensitivity-and-specificity.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, save  # noqa: E402

SLUG = 'sensitivity-and-specificity'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'applied-statistics' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def histograms():
    h = D['hist']
    edges = np.round(np.arange(3.75, 10.16, 0.1), 2)
    t = D['table']
    fig, axes = plt.subplots(2, 1, figsize=(7.2, 5.0), sharex=True)
    for ax, key, col, title, left, right in [
            (axes[0], 'healthy', C.series[0], f"FPG below 126 mg/dL ({t['fp'] + t['tn']:,} adults)",
             f"true negatives {t['tn']:,}", f"false positives {t['fp']}"),
            (axes[1], 'diseased', C.series[1], f"FPG 126 mg/dL or more ({t['tp'] + t['fn']} adults)",
             f"false negatives {t['fn']}", f"true positives {t['tp']}")]:
        v = np.clip(np.array(h[key]), None, 10.0)
        w = np.full(len(v), 1 / len(v))
        below = v < 6.45
        ax.hist(v[below], bins=edges, weights=w[below], color=col, alpha=0.45)
        ax.hist(v[~below], bins=edges, weights=w[~below], color=col)
        ax.axvline(6.45, color=C.text, linewidth=1.2, linestyle='--')
        ax.set_title(title, fontsize=11, loc='left')
        ax.set_ylabel('share of group')
        ax.grid(axis='x', visible=False)
        top = ax.get_ylim()[1]
        ax.text(6.35, top * 0.85, left, ha='right', va='center', fontsize=10, color=C.text)
        ax.text(6.6, top * 0.85, right, ha='left', va='center', fontsize=10, color=C.text)
    axes[1].set_xlabel('HbA1c (%), values above 10 shown at 10')
    axes[0].text(6.5, axes[0].get_ylim()[1] * 0.6, ' cut-off 6.5%', fontsize=10, color=C.text, ha='left')
    axes[1].set_xlim(3.7, 10.2)
    fig.tight_layout()
    out(fig, 'hba1c-by-status.svg')


def spectrum():
    rows = [('all ages', D['table']['tp'], D['table']['tp'] + D['table']['fn'],
             D['table']['sens'], D['sens_ci'], C.series[0])]
    for a in D['age']:
        rows.append((f"age {a['label']}", a['tp'], a['tp'] + a['fn'], a['sens'], a['sens_ci'], C.series[0]))
    for f in D['fpg']:
        rows.append((f"FPG {f['label']}", f['x'], f['n'], f['sens'], f['ci'], C.series[2]))
    s = D['spectrum']
    rows.append(('diagnosed cases', s['xc'], s['nc'], s['sens'], s['sens_ci'], C.series[3]))
    fig, ax = plt.subplots(figsize=(7.2, 3.9))
    ys = np.arange(len(rows))[::-1]
    for y, (lab, x, n, p, ci, col) in zip(ys, rows):
        ax.plot(ci, [y, y], color=col, linewidth=2)
        ax.plot([p], [y], 'o', color=col, markersize=7)
        ax.text(1.02, y, f'{x}/{n}', va='center', fontsize=10, color=C.text, transform=ax.get_yaxis_transform())
    ax.set_yticks(ys, [r[0] for r in rows])
    ax.set_xlim(0, 1)
    ax.set_xlabel('sensitivity of HbA1c 6.5% or more, with 95% Wilson interval')
    ax.grid(axis='y', visible=False)
    for yy in (ys[3] - 0.5, ys[6] - 0.5):
        ax.axhline(yy, color=C.grid, linewidth=0.8)
    fig.tight_layout()
    out(fig, 'sensitivity-spectrum.svg')


histograms()
spectrum()
