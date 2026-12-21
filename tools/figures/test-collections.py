"""Figures for /library/test-collections.

Reads tools/experiments/cranfield/data/collection_stats.json (run collection_stats.py there first).
Run:  python tools/figures/test-collections.py [png_dir]
"""
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'test-collections'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'cranfield' / 'data'
                   / 'collection_stats.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def relevant_per_query():
    s = DATA['structure']
    fig, (a1, a2) = new(7, 3.4, ncols=2, gridspec_kw={'width_ratios': [2.3, 1]})
    xs = [k for k, _ in s['rel_hist']]
    ys = [v for _, v in s['rel_hist']]
    a1.bar(xs, ys, width=0.8, color=C.series[0])
    med = s['rel_per_query_quartiles'][1]
    a1.axvline(med, color=C.text, linestyle=':', linewidth=1.3)
    a1.text(med + 0.6, max(ys) * 0.97, f'median {med}', color=C.text, fontsize=11, va='top')
    a1.axvline(s['rel_per_query_mean'], color=C.series[1], linestyle='--', linewidth=1.3)
    a1.text(s['rel_per_query_mean'] + 0.6, max(ys) * 0.82, f"mean {s['rel_per_query_mean']:.1f}",
            color=C.series[1], fontsize=11, va='top')
    a1.set_xlabel('relevant documents for the query')
    a1.set_ylabel('number of queries')
    a1.set_title('225 queries', loc='left')
    a1.set_xlim(0, 41)
    g = dict(s['grades'])
    labels = ['1', '2', '3', '4']
    vals = [g[1], g[2], g[3], g[4]]
    a2.bar(range(4), vals, color=[C.series[2]] * 4, width=0.7)
    for i, v in enumerate(vals):
        a2.text(i, v + 15, str(v), ha='center', color=C.text, fontsize=11)
    a2.set_xticks(range(4))
    a2.set_xticklabels(labels)
    a2.set_xlabel('grade (1 = complete answer,\n4 = minimum interest)')
    a2.set_title('1,612 relevant pairs by grade', loc='left', fontsize=11)
    a2.set_ylim(0, max(vals) * 1.15)
    a2.grid(axis='x', visible=False)
    fig.tight_layout()
    out(fig, 'relevant-per-query.svg')


def tuning():
    sp = DATA['tuning']['splits']
    sp = sorted(sp, key=lambda r: r['dev_gain'])
    fig, ax = new(7, 3.6)
    x = list(range(1, len(sp) + 1))
    for xi, r in zip(x, sp):
        ax.plot([xi, xi], [r['dev_gain'], r['test_gain']], color=C.grid, linewidth=1.5, zorder=1)
    ax.scatter(x, [r['dev_gain'] for r in sp], color=C.series[0], marker='o', s=28, zorder=2)
    ax.scatter(x, [r['test_gain'] for r in sp], color=C.series[1], marker='D', s=24, zorder=2)
    ax.axhline(0, color=C.muted, linewidth=1)
    ax.text(30.6, sp[-1]['dev_gain'], 'gain on the\ntopics used\nfor tuning', color=C.series[0],
            fontsize=11, va='center')
    tg = statistics.median(r['test_gain'] for r in sp)
    ax.text(30.6, tg - 0.002, 'gain on the\nother half', color=C.series[1], fontsize=11, va='center')
    ax.set_xlim(0, 37)
    ax.set_xticks([])
    ax.set_xlabel('30 random splits of the 225 queries into halves, sorted by tuning gain')
    ax.set_ylabel('MAP gain over k1 = 1.2, b = 0.75')
    out(fig, 'tuning-optimism.svg')


if __name__ == '__main__':
    relevant_per_query()
    tuning()
