"""Figures for the library page near-duplicate-detection. Numbers from tools/experiments/crawling/nearduplicate_math.py.

Run:  python tools/figures/near-duplicate-detection.py [png_dir]
"""
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'crawling'))
from wikifig import plt, C, new, save  # noqa: E402
import nearduplicate_math as nd  # noqa: E402

SLUG = 'near-duplicate-detection'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def convergence():
    s1, s2 = nd.shingles(nd.D1), nd.shingles(nd.D2)
    J = nd.jaccard(s1, s2)
    runs = nd.convergence(s1, s2)
    ms = list(range(1, nd.M_MAX + 1))
    med, lo, hi = [], [], []
    for m in ms:
        a, b, c = nd.quartiles([r[m - 1] for r in runs])
        lo.append(a); med.append(b); hi.append(c)
    fig, ax = new(7, 3.8)
    ax.fill_between(ms, lo, hi, color=C.series[0], alpha=0.25, linewidth=0)
    ax.plot(ms, med, color=C.series[0])
    band_lo = [J - math.sqrt(J * (1 - J) / m) for m in ms]
    band_hi = [J + math.sqrt(J * (1 - J) / m) for m in ms]
    ax.plot(ms, band_lo, color=C.series[1], linestyle='--', linewidth=1.3)
    ax.plot(ms, band_hi, color=C.series[1], linestyle='--', linewidth=1.3)
    ax.axhline(J, color=C.muted, linewidth=1)
    ax.set_xscale('log')
    ax.set_xlim(1, nd.M_MAX)
    ax.set_ylim(0, 1)
    ax.set_xlabel('number of hash functions m (log scale)')
    ax.set_ylabel('estimated Jaccard')
    ax.text(1.01, J, 'true J\n= 1/3',color=C.muted, fontsize=11, va='center', transform=ax.get_yaxis_transform())
    ax.text(14, 0.62, 'median of 30 runs,\nshaded: middle 50%', color=C.series[0], fontsize=11)
    ax.text(60, 0.48, 'J ± one standard error', color=C.series[1], fontsize=11)
    return fig


def banding():
    """Probability that a pair with Jaccard J shares at least one band, 200 values in b bands of r rows."""
    js = [i / 500 for i in range(501)]
    fig, ax = new(7, 3.6)
    styles = (((40, 5), '-', 0.33, 0.62), ((20, 10), '--', 0.60, 0.30), ((10, 20), ':', 0.955, 0.10))
    for i, ((b, r), ls, lx, ly) in enumerate(styles):
        ax.plot(js, [1 - (1 - j ** r) ** b for j in js], color=C.series[i], linestyle=ls)
        ax.text(lx, ly, f'{b} bands\nof {r}', color=C.series[i], fontsize=11, ha='center')
    ax.set_xlabel('Jaccard coefficient J of the pair')
    ax.set_ylabel('P(pair is compared)')
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    return fig


if __name__ == '__main__':
    out(convergence(), 'minhash-convergence.svg')
    out(banding(), 'banding-s-curves.svg')
