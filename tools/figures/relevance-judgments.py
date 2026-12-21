"""Figures for /library/relevance-judgments.

Reads tools/experiments/cranfield/data/pooling.json (run pooling.py there first).
Run:  python tools/figures/relevance-judgments.py [png_dir]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'relevance-judgments'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'cranfield' / 'data'
                   / 'pooling.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def pool_depth():
    rows = DATA['depth']
    k = [r['k'] for r in rows]
    fig, (a1, a2) = new(7, 3.5, ncols=2)
    a1.plot(k, [r['found_frac'] for r in rows], color=C.series[0], marker='o', markersize=4)
    a1.plot(k, [r['best_single_frac'] for r in rows], color=C.series[1], marker='D', markersize=4,
            linestyle='--')
    a1.set_xscale('log')
    a1.set_xticks([1, 10, 100])
    a1.set_xticklabels(['1', '10', '100'])
    a1.set_ylim(0, 1)
    a1.set_xlabel('pool depth k')
    a1.set_ylabel('share of relevant documents found')
    a1.text(12, 0.30, 'best single run', color=C.series[1], fontsize=11)
    a1.text(1.3, 0.62, 'pool of\n12 runs', color=C.series[0], fontsize=11)
    a2.plot(k, [r['pool_mean'] for r in rows], color=C.series[2], marker='o', markersize=4)
    a2.plot(k, [r['pool_max_possible'] for r in rows], color=C.muted, linestyle=':', linewidth=1.5)
    a2.set_xscale('log')
    a2.set_yscale('log')
    a2.set_xticks([1, 10, 100])
    a2.set_xticklabels(['1', '10', '100'])
    a2.set_xlabel('pool depth k')
    a2.set_ylabel('documents to judge per query')
    a2.text(1.0, 450, '12 x k if the runs\nnever overlapped', color=C.muted, fontsize=11)
    a2.text(12, 15, 'actual pool', color=C.series[2], fontsize=11)
    fig.tight_layout()
    out(fig, 'pool-depth.svg')


SHORT = {'BM25 k1=3': 'BM25 k1=3', 'BM25': 'BM25', 'BM25 stop words kept': 'stop words kept',
         'TF-IDF': 'TF-IDF', 'BM25 unstemmed': 'BM25 unstemmed', 'QL Dirichlet': 'QL',
         'TF-IDF unstemmed': 'TF-IDF unstemmed', 'BM25 b=0': 'BM25 b=0', 'QL unstemmed': 'QL unstemmed',
         'BIM': 'BIM', 'Coordination': 'coordination', 'Raw TF': 'raw TF'}


def assessors():
    true = DATA['true_map']
    alt = DATA['assessor']['median_run_maps']
    bia = DATA['biased_assessor']['median_run_maps']
    names = [n for n in DATA['true_order'] if n != 'Raw TF']
    fig, axes = new(7, 3.9, ncols=2, sharey=True)
    for ax, other, title, col in ((axes[0], alt, 'second assessor, random disagreement', C.series[0]),
                                  (axes[1], bia, 'second assessor favouring one run', C.series[1])):
        tr = sorted(names, key=lambda n: -true[n])
        orr = sorted(names, key=lambda n: -other[n])
        for n in names:
            y1, y2 = tr.index(n) + 1, orr.index(n) + 1
            hl = n == 'TF-IDF unstemmed' and ax is axes[1]
            kin = 'unstemmed' in n and ax is axes[1] and not hl
            ax.plot([0, 1], [y1, y2], color=col if (hl or kin) else C.muted,
                    linewidth=2.4 if hl else 1.2, linestyle='--' if kin else '-',
                    marker='o', markersize=4)
            ax.text(-0.05, y1, SHORT[n], ha='right', va='center', fontsize=10,
                    color=C.text)
            ax.text(1.05, y2, f'{other[n]:.3f}', ha='left', va='center', fontsize=10,
                    color=col if (hl or kin) else C.muted)
        ax.set_xlim(-0.95, 1.4)
        ax.set_ylim(len(names) + 0.6, 0.4)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(['original', 'second'])
        ax.grid(False)
        ax.spines['left'].set_visible(False)
        ax.set_yticks([])
        ax.set_title(title, fontsize=11, loc='left')
    fig.tight_layout()
    out(fig, 'assessor-substitution.svg')


if __name__ == '__main__':
    pool_depth()
    assessors()
