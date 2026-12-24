"""Figures for /library/bootstrap-method.

Reads tools/experiments/data-science/data/bootstrap-method.json
(run tools/experiments/data-science/bootstrap-method.py first).
Run:  python tools/figures/bootstrap-method.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'bootstrap-method'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def slopes():
    d = D['dia']
    b = np.array(d['boot_slopes'])
    fig, ax = new(7, 3.4)
    ax.hist(b, bins=50, density=True, color=C.series[0], alpha=0.7)
    g = np.linspace(b.min() - 0.3, b.max() + 0.3, 300)
    ax.plot(g, np.exp(-0.5 * ((g - d['slope']) / d['se_cl']) ** 2) / (d['se_cl'] * np.sqrt(2 * np.pi)),
            color=C.series[1], linewidth=1.8)
    for v in d['ci_pct']:
        ax.axvline(v, color=C.series[2], linestyle='--', linewidth=1.4)
    ax.axvline(d['slope'], color=C.text, linewidth=1.2)
    ax.text(d['ci_pct'][1] + 0.08, 0.55, f'2.5th and 97.5th\npercentiles\n{d["ci_pct"][0]:.2f} and {d["ci_pct"][1]:.2f}',
            color=C.series[2], fontsize=11)
    ax.text(11.55, 0.24, 'normal curve with\nthe textbook SE', color=C.series[1], fontsize=11)
    ax.text(d['slope'] + 0.05, 0.69, f'slope {d["slope"]:.2f}', color=C.text, fontsize=11)
    ax.set_xlabel('slope of progression on BMI in a bootstrap sample')
    ax.set_ylabel('density')
    out(fig, 'slope-bootstrap.svg')


def median_check():
    m = D['medsim']
    v = np.array(m['all'])
    fig, ax = new(7, 3.2)
    ax.hist(v, bins=40, color=C.series[0], alpha=0.7)
    ax.axvline(m['true'], color=C.series[1], linewidth=2)
    ax.text(m['true'] + 0.12, 55, f'true SD of the\nsample median {m["true"]:.3f}', color=C.series[1], fontsize=11)
    ax.set_xlabel('bootstrap SE of the median, one per sample of 25')
    ax.set_ylabel('samples (of 1,000)')
    out(fig, 'median-check.svg')


def coverage():
    c = D['cov']['mean']
    ns = sorted(int(k) for k in c)
    fig, ax = new(6.5, 3.2)
    ax.plot(ns, [c[str(k)][0] for k in ns], color=C.series[0], marker='o')
    ax.plot(ns, [c[str(k)][1] for k in ns], color=C.series[1], marker='s')
    ax.axhline(0.95, color=C.muted, linestyle=':', linewidth=1.5)
    ax.text(82, 0.952, 'nominal 0.95', color=C.muted, fontsize=11, va='bottom', ha='right')
    ax.text(19, c['20'][0] + 0.012, 't interval', color=C.series[0], fontsize=11)
    ax.text(22, c['20'][1] - 0.016, 'bootstrap percentile', color=C.series[1], fontsize=11)
    ax.set_xscale('log')
    ax.set_xticks(ns)
    ax.minorticks_off()
    ax.set_xticklabels([str(k) for k in ns])
    ax.set_xlabel('sample size n (exponential population)')
    ax.set_ylabel('coverage of the mean')
    ax.set_ylim(0.83, 0.97)
    out(fig, 'coverage.svg')


def estimators():
    keys = ['train', 'naive', 'err1', 'e632', 'e632p', 'cv10']
    labs = ['training\nerror', 'naive\nbootstrap', 'leave-one-out\nbootstrap', '.632', '.632+', '10-fold\nCV']
    fig, axes = new(9, 6.4, nrows=2, ncols=1, sharey=False)
    for ax, meth, title in zip(axes, ('cubic', '1nn'), ('cubic', '1-nearest neighbor')):
        p = D['pe'][meth]
        means = [p[k]['mean'] for k in keys]
        sds = [p[k]['sd'] for k in keys]
        x = np.arange(len(keys))
        ax.errorbar(x, means, yerr=sds, fmt='o', color=C.series[0], ecolor=C.series[0], capsize=3)
        ax.axhline(p['Err'], color=C.series[2], linestyle='--', linewidth=1.4)
        ax.set_xticks(x)
        ax.set_xticklabels(labs, fontsize=11)
        ax.set_title(f'{title}: true expected error {p["Err"]:.3f}', fontsize=11)
        ax.set_ylim(bottom=-0.005)
    axes[0].set_ylabel('estimate (mean, ± 1 SD)')
    fig.tight_layout()
    out(fig, 'error-estimators.svg')


slopes()
median_check()
coverage()
estimators()
