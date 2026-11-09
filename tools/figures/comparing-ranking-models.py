"""Figures for the comparing-ranking-models article, from
tools/experiments/cranfield/data/compare.json (written by compare_detail.py).

pr-curves.svg: interpolated precision at 11 recall levels, averaged over the 225 queries.
per-query.svg: BM25 against TF-IDF average precision for each query, and the sorted differences.

Run: python tools/figures/comparing-ranking-models.py [png_dir]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

png = Path(sys.argv[1]) if len(sys.argv) > 1 else None
g = json.loads((HERE.parent / 'experiments' / 'cranfield' / 'data' / 'compare.json').read_text(encoding='utf-8'))
lv = g['levels']

fig, ax = new(7, 4.0)
styles = {'BM25': ('o', '-'), 'TF-IDF': ('s', '--'), 'BIM': ('^', '-.'), 'Boolean AND': ('D', ':')}
label_at = {'BM25': (0.30, 0.0), 'TF-IDF': (0.30, 0.0), 'BIM': (0.42, 0.0), 'Boolean AND': (0.5, 0.0)}
for n, name in enumerate(['BM25', 'TF-IDF', 'BIM', 'Boolean AND']):
    mk, ls = styles[name]
    ax.plot(lv, g['pr'][name], ls, marker=mk, color=C.series[n], markersize=5)
ax.annotate('BM25', (0.2, g['pr']['BM25'][2]), xytext=(0.27, 0.56), color=C.series[0], fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.series[0], linewidth=1))
ax.annotate('TF-IDF', (0.3, g['pr']['TF-IDF'][3]), xytext=(0.03, 0.22), color=C.series[1], fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.series[1], linewidth=1))
ax.annotate('BIM', (0.5, g['pr']['BIM'][5]), xytext=(0.52, 0.12), color=C.series[2], fontsize=11,
            arrowprops=dict(arrowstyle='-', color=C.series[2], linewidth=1))
ax.annotate('Boolean AND', (0.8, g['pr']['Boolean AND'][8]), xytext=(0.72, 0.07), color=C.series[3], fontsize=11)
ax.set_xlabel('recall')
ax.set_ylabel('interpolated precision')
ax.set_xlim(0, 1)
ax.set_ylim(0, 0.65)
fig.tight_layout()
if png:
    fig.savefig(png / 'pr-curves.png', dpi=110, facecolor=C.bg)
save(fig, 'comparing-ranking-models', 'pr-curves.svg')

# per query
A, B = g['ap']['TF-IDF'], g['ap']['BM25']
fig, axes = new(7, 3.6, ncols=2, gridspec_kw={'width_ratios': [1, 1.3]})
ax = axes[0]
ax.plot([0, 1], [0, 1], color=C.muted, linewidth=1, linestyle=(0, (3, 3)))
ax.scatter(A, B, s=12, color=C.series[0], alpha=0.7, edgecolors='none')
ax.set_xlabel('TF-IDF average precision')
ax.set_ylabel('BM25 average precision')
ax.set_xlim(0, 1.02)
ax.set_ylim(0, 1.02)
ax.set_aspect('equal')
ax.text(0.05, 0.93, 'BM25 better', fontsize=10, color=C.text)
ax.text(0.97, 0.05, 'TF-IDF better', fontsize=10, color=C.text, ha='right')
ax = axes[1]
d = sorted(b - a for a, b in zip(A, B))
x = range(len(d))
ax.bar(x, d, width=1.0, color=[C.series[0] if v > 0 else C.series[1] for v in d],
       hatch=None)
ax.axhline(0, color=C.muted, linewidth=0.8)
ax.set_xlabel('queries, sorted by difference')
ax.set_ylabel('BM25 minus TF-IDF AP')
ax.set_xlim(-1, len(d))
ax.grid(axis='x', visible=False)
neg = sum(1 for v in d if v < 0)
pos = sum(1 for v in d if v > 0)
ax.text(len(d) * 0.04, 0.3, f'{neg} queries\nTF-IDF better', fontsize=10, color=C.series[1])
ax.text(len(d) * 0.6, -0.3, f'{pos} queries\nBM25 better', fontsize=10, color=C.series[0])
fig.tight_layout()
if png:
    fig.savefig(png / 'per-query.png', dpi=110, facecolor=C.bg)
save(fig, 'comparing-ranking-models', 'per-query.svg')
