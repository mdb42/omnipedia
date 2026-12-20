"""Figures for the Variants of TF-IDF Weighting article (/library/tf-idf-variants).

Run with the system python:  python tools/figures/tf-idf-variants.py [png_dir]
Writes SVGs to app/static/wiki/tf-idf-variants/. With png_dir, also writes PNG previews.
The Cranfield figure runs tools/experiments/vsm/cranfield_pivot.py (about 10 seconds).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'vsm'))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'tf-idf-variants'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def tf_components():
    tf = np.arange(1, 21)
    fig, (a, b) = new(7, 3.4, ncols=2)
    a.plot(tf, tf, 'o-', color=C.series[0], ms=3.5)
    a.plot(tf, 1 + np.log10(tf), 's-', color=C.series[1], ms=3.5)
    a.plot(tf, np.ones_like(tf), '^-', color=C.series[2], ms=3.5)
    a.text(1.5, 17.5, 'natural (n): tf', color=C.series[0], fontsize=11)
    a.text(6, 4.2, r'logarithm (l): $1+\log_{10} tf$', color=C.series[1], fontsize=11)
    a.text(9, -1.6, 'Boolean (b): 1', color=C.series[2], fontsize=11)
    a.set_ylim(-2.4, 21)
    a.set_xlabel('term frequency $tf$')
    a.set_ylabel('term frequency weight')
    a.set_xticks([1, 5, 10, 15, 20])
    a.set_title('raw count against two dampened forms', fontsize=11)
    # right: log and augmented on their own scale
    b.plot(tf, 1 + np.log10(tf), 's-', color=C.series[1], ms=3.5)
    b.text(2.0, 2.35, 'logarithm (l)', color=C.series[1], fontsize=11)
    for tmax, ls, col, ytxt in [(20, '-', C.series[3], 0.62), (5, '--', C.series[4], 1.08)]:
        x = np.arange(1, tmax + 1)
        b.plot(x, 0.5 + 0.5 * x / tmax, ls, marker='D', color=col, ms=3.5)
        b.text(tmax + 0.4 if tmax == 5 else 11.5, ytxt if tmax == 5 else 0.3,
               f'augmented (a),\n$tf_{{\\max}}={tmax}$', color=col, fontsize=11)
    b.set_ylim(0, 2.6)
    b.set_xticks([1, 5, 10, 15, 20])
    b.set_xlabel('term frequency $tf$')
    b.set_title('the dampened forms close up', fontsize=11)
    fig.tight_layout(w_pad=1.2)
    finish(fig, 'tf-components.svg')


def pivot_geometry():
    """Normalization factor: cosine (slope 1 through the origin) against pivoted (slope s through the pivot)."""
    p, s = 10, 0.75
    x = np.linspace(0, 42, 100)
    fig, ax = new(7, 3.9)
    ax.plot(x, x, color=C.series[0], ls='--')
    ax.plot(x, (1 - s) * p + s * x, color=C.series[1])
    ax.text(31, 36, 'cosine: divide by $|\\vec V(d)|$', color=C.series[0], fontsize=11, ha='right')
    ax.text(41, 20.0, 'pivoted: $(1-s)\\,p + s\\,|\\vec V(d)|$', color=C.series[1], fontsize=11, ha='right')
    ax.axvline(p, color=C.muted, lw=0.8, ls=':')
    ax.plot([p], [p], 'o', color=C.text, ms=5)
    ax.annotate('pivot $p = 10$: average length,\nfactor unchanged', xy=(p, p), xytext=(12.5, 3.2),
                color=C.text, fontsize=11, arrowprops=dict(arrowstyle='->', color=C.muted, lw=0.8))
    for L in (5, 20, 40):
        piv = (1 - s) * p + s * L
        ax.annotate('', xy=(L, piv), xytext=(L, L),
                    arrowprops=dict(arrowstyle='->', color=C.series[2], lw=1.4, shrinkA=1, shrinkB=1))
    ax.text(0.8, 19.5, 'raised: short\ndocuments score less', color=C.series[2], fontsize=11, va='top', ha='left')
    ax.text(25.8, 12.5, 'lowered: long documents score more', color=C.series[2], fontsize=11)
    ax.set_xlim(0, 42)
    ax.set_ylim(0, 42)
    ax.set_xlabel('old normalization factor: vector length $|\\vec V(d)|$')
    ax.set_ylabel('normalization factor used')
    finish(fig, 'pivot.svg')
    for L in (5, 10, 20, 40):
        piv = (1 - s) * p + s * L
        print(f'length {L}: pivoted divisor {piv:.2f}, score multiplier {L / piv:.2f}')


def cranfield_bins():
    import cranfield_pivot as cp
    med, prel, pret = cp.bins('cosine', 1.0)
    _, _, ppiv = cp.bins('cosine', 0.5)
    fig, (a, b) = new(7, 3.5, ncols=2, sharey=True)
    x = np.arange(1, len(med) + 1)
    for ax, ret, name in [(a, pret, 'cosine (lnc.ltc)'), (b, ppiv, 'pivoted cosine, slope 0.5')]:
        ax.plot(x, [100 * v for v in prel], 'o-', color=C.series[0], ms=4)
        ax.plot(x, [100 * v for v in ret], 's--', color=C.series[1], ms=4)
        ax.set_title(name, fontsize=11)
        ax.set_xticks([1, 4, 7, 10, 14])
        ax.set_xticklabels([f'{med[i - 1]:.0f}' for i in [1, 4, 7, 10, 14]])
        ax.set_xlabel('median distinct terms in bin')
    a.set_ylabel('% of documents in bin')
    a.text(9.2, 9.0, 'relevant', color=C.series[0], fontsize=11)
    a.text(1.5, 11.6, 'retrieved', color=C.series[1], fontsize=11)
    b.text(9.2, 9.6, 'relevant', color=C.series[0], fontsize=11)
    b.text(8.3, 4.3, 'retrieved', color=C.series[1], fontsize=11)
    a.set_ylim(3, 13.5)
    fig.tight_layout(w_pad=1.0)
    print('bins median distinct:', med)
    print('P(rel)       ', ' '.join(f'{v:.3f}' for v in prel))
    print('P(ret) cosine', ' '.join(f'{v:.3f}' for v in pret))
    print('P(ret) pivot ', ' '.join(f'{v:.3f}' for v in ppiv))
    finish(fig, 'cranfield-length-bins.svg')


if __name__ == '__main__':
    tf_components()
    pivot_geometry()
    cranfield_bins()
