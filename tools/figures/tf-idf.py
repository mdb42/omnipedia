"""Figures for the TF-IDF article (/library/tf-idf).

Run with the system python:  python tools/figures/tf-idf.py [png_dir]
Writes SVGs to app/static/wiki/tf-idf/. With png_dir, also writes PNG previews there.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'vsm'))
from wikifig import plt, C, new, save  # noqa: E402
import running_example as rx  # noqa: E402

SLUG = 'tf-idf'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def idf_curve():
    """idf against df on a log axis for Reuters RCV1 (N = 806,791), with bits on the right."""
    N = 806_791
    df = np.logspace(0, math.log10(N), 400)
    fig, (lin, ax) = new(7, 3.9, ncols=2, gridspec_kw={'width_ratios': [1, 2.1]})
    # left: linear df axis, where the curve is a steep drop and then nearly flat
    dl = np.linspace(1, N, 4000)
    dl = np.concatenate([np.linspace(1, 2000, 400), dl])
    dl.sort()
    lin.plot(dl / 1000, np.log10(N / dl), color=C.series[0])
    lin.set_xlim(0, N / 1000)
    lin.set_ylim(0, 6.4)
    lin.set_xlabel('$df_t$ (thousands)')
    lin.set_ylabel(r'$idf_t = \log_{10}(N/df_t)$')
    lin.set_title('linear axis', fontsize=11)
    lin.set_xticks([0, 400, 800])
    ax.set_title('logarithmic axis', fontsize=11)
    ax.plot(df, np.log10(N / df), color=C.series[0])
    ax.set_xscale('log')
    ax.set_xlim(0.7, N * 1.6)
    ax.set_ylim(0, 6.4)
    ax.set_xlabel('document frequency $df_t$ (log scale)')
    ax.set_xticks([1, 1e2, 1e4, 1e6])
    pts = {'auto': 6723, 'car': 18165, 'insurance': 19241, 'best': 25235}
    for i, (t, d) in enumerate(pts.items()):
        y = math.log10(N / d)
        ax.plot([d], [y], 'o', color=C.series[1], ms=5, zorder=3)
    ax.annotate('auto, car, insurance, best\n(idf 2.08 to 1.50)', xy=(6723, 2.08), xytext=(40, 3.4),
                color=C.text, fontsize=11, arrowprops=dict(arrowstyle='->', color=C.muted, lw=0.8))
    ax.plot([1], [math.log10(N)], 's', color=C.series[2], ms=6, zorder=3)
    ax.annotate(f'a term in one document:\nidf {math.log10(N):.2f}', xy=(1, math.log10(N)), xytext=(4, 5.35),
                color=C.text, fontsize=11, va='center')
    ax.plot([N], [0], 'D', color=C.series[3], ms=6, zorder=3, clip_on=False)
    ax.annotate('a term in every\ndocument: idf 0', xy=(N, 0), xytext=(1.3, 0.55), color=C.text, fontsize=11,
                arrowprops=dict(arrowstyle='->', color=C.muted, lw=0.8))
    sec = ax.secondary_yaxis('right', functions=(lambda y: y * math.log2(10), lambda b: b / math.log2(10)))
    sec.set_ylabel('the same quantity in bits, $\\log_2(N/df_t)$', color=C.text)
    sec.tick_params(colors=C.muted, labelcolor=C.text)
    sec.spines['right'].set_visible(True)
    sec.spines['right'].set_color(C.muted)
    fig.tight_layout(w_pad=0.6)
    finish(fig, 'idf-curve.svg')


def score_bars():
    """Running example: overlap score against tf-idf score for best car insurance."""
    ov = rx.scores('nnn.bnn')
    ti = rx.scores('ntn.bnn')
    fig, axes = new(7, 2.9, ncols=2)
    for ax, sc, title, fmt in [(axes[0], ov, 'overlap score: sum of term frequencies', '{:.0f}'),
                               (axes[1], ti, 'TF-IDF score: sum of tf × idf', '{:.3f}')]:
        names = rx.NAMES[::-1]
        vals = [sc[d] for d in names]
        cols = [C.series[0] if d in ('d1', 'd3') else C.series[1] for d in names]
        hatches = ['' if d in ('d1', 'd3') else '///' for d in names]
        bars = ax.barh(names, vals, color=cols, height=0.6)
        for b, h in zip(bars, hatches):
            b.set_hatch(h)
            b.set_edgecolor(C.bg)
        for y, v in enumerate(vals):
            ax.text(v + max(vals) * 0.02, y, fmt.format(v), va='center', color=C.text, fontsize=11)
        ax.set_xlim(0, max(vals) * 1.3)
        ax.set_title(title, fontsize=11)
        ax.grid(axis='y', visible=False)
        ax.tick_params(axis='y', length=0)
    axes[0].set_yticks(range(4))
    axes[0].set_yticklabels(['d4 (car loans)', 'd3 (auto insurance)', 'd2 (car review)', 'd1 (car insurance)'])
    axes[1].set_yticks(range(4))
    axes[1].set_yticklabels(['d4', 'd3', 'd2', 'd1'])
    fig.tight_layout(w_pad=1.0)
    finish(fig, 'running-scores.svg')


if __name__ == '__main__':
    idf_curve()
    score_bars()
