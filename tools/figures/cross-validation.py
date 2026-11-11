"""Figures for /library/cross-validation.

Reads tools/experiments/data-science/data/cross-validation.json
(run tools/experiments/data-science/cross-validation.py first).
Run:  python tools/figures/cross-validation.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'cross-validation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def folds():
    fig, ax = new(7, 2.6)
    ax.grid(False)
    ax.axis('off')
    K = 5
    for r in range(K):
        for c in range(K):
            held = c == r
            ax.add_patch(Rectangle((c * 1.0, K - 1 - r), 0.94, 0.78,
                                   facecolor=C.series[1] if held else C.surface2,
                                   edgecolor=C.series[1] if held else C.muted, linewidth=1))
            ax.text(c + 0.47, K - 1 - r + 0.39, 'validate' if held else 'train', ha='center', va='center',
                    color=C.text, fontsize=10)
        ax.text(-0.15, K - 1 - r + 0.39, f'round {r + 1}', ha='right', va='center', color=C.text, fontsize=11)
        ax.text(K + 0.1, K - 1 - r + 0.39, f'error on fold {r + 1}', ha='left', va='center', color=C.muted, fontsize=11)
    for c in range(K):
        ax.text(c + 0.47, K + 0.05, f'fold {c + 1}', ha='center', va='bottom', color=C.muted, fontsize=11)
    ax.set_xlim(-1.3, K + 1.9)
    ax.set_ylim(-0.1, K + 0.5)
    out(fig, 'k-fold.svg')


def estimates():
    s = D['sim']['cubic']
    fig, (a1, a2) = new(9, 3.6, ncols=2, gridspec_kw=dict(width_ratios=[1, 1.25]))
    lc = {int(k): v for k, v in s['lc'].items()}
    m = sorted(lc)
    a1.plot(m, [lc[k] for k in m], color=C.series[0], marker='o', markersize=4)
    for k, lab in ((20, '2-fold'), (32, '5-fold'), (36, '10-fold'), (39, 'LOOCV')):
        a1.text(k + (0.6 if k == 20 else 0), lc[k] + 0.0015, lab, color=C.text, fontsize=11,
                rotation=0 if k == 20 else 90, va='bottom', ha='left' if k == 20 else 'center')
    a1.set_xlabel('training points')
    a1.set_ylabel('expected test error')
    a1.set_title('cubic: learning curve', fontsize=11)
    a1.set_xlim(18, 42)
    a1.set_ylim(0.104, 0.1325)
    keys = ['K2', 'K5', 'K10', 'LOO']
    labs = ['2-fold', '5-fold', '10-fold', 'LOOCV']
    data = [np.array(s['est'][k]) for k in keys]
    bp = a2.boxplot(data, whis=(10, 90), showfliers=False, patch_artist=True, widths=0.55)
    for b in bp['boxes']:
        b.set_facecolor(C.surface2)
        b.set_edgecolor(C.series[0])
    for part in ('whiskers', 'caps'):
        for l_ in bp[part]:
            l_.set_color(C.series[0])
    for l_ in bp['medians']:
        l_.set_color(C.series[1])
    for i, d in enumerate(data, 1):
        a2.scatter([i], [d.mean()], marker='D', color=C.series[3], s=26, zorder=5)
    a2.axhline(s['Err'], color=C.series[2], linestyle='--', linewidth=1.4)
    a2.text(4.45, s['Err'], f'true expected\nerror {s["Err"]:.3f}', color=C.series[2], fontsize=11, va='center')
    a2.set_xticks(range(1, 5))
    a2.set_xticklabels(labs)
    a2.set_xlim(0.5, 5.6)
    a2.set_ylabel('CV estimate')
    a2.set_title('estimates over 2,000 training sets', fontsize=11)
    a2.text(0.6, 0.205, 'box: middle half; whiskers: 10th-90th\npercentile; diamond: mean', color=C.muted, fontsize=11)
    a2.set_ylim(0.05, 0.235)
    fig.tight_layout()
    out(fig, 'cv-estimates.svg')


def versus_true():
    fig, axes = new(9, 3.6, ncols=2)
    for ax, meth, title in zip(axes, ('cubic', '1nn'), ('cubic', '1-nearest neighbor')):
        s = D['sim'][meth]
        et, cv = np.array(s['ET']), np.array(s['est']['K10'])
        ax.scatter(et, cv, s=5, color=C.series[0], alpha=0.35, edgecolors='none')
        both = np.concatenate([et, cv])
        lo, hi = np.percentile(both, 0.5), np.percentile(both, 99.5)
        ax.plot([lo, hi], [lo, hi], color=C.muted, linestyle='--', linewidth=1.2)
        ax.set_xlabel('true error of this training set')
        ax.set_title(f'{title}: correlation {s["rows"]["K10"]["corr"]:+.2f}', fontsize=11)
        ax.set_xlim(lo, hi)
        ax.set_ylim(lo, hi)
    axes[0].set_ylabel('10-fold CV estimate')
    fig.tight_layout()
    out(fig, 'cv-vs-true.svg')


folds()
estimates()
versus_true()
