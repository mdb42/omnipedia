"""Figures for the bm25f article.

score-curves.svg: score of one term against its body frequency, for 0, 1 and 2 title occurrences,
    under per-field summing and under BM25F, for the two-field example of tools/experiments/search/bm25f_example.py.
site-query.svg: per-term contributions for a query on this site's own index, from
    tools/experiments/search/data/bm25f_site.json (written by bm25f_site.py).

Run: python tools/figures/bm25f.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'search'))
from wikifig import plt, C, new, save  # noqa: E402
from bm25f_example import per_field_sum, bm25f, DOCS  # noqa: E402

png = Path(sys.argv[1]) if len(sys.argv) > 1 else None

# ---------------------------------------------------------------- score curves
body = np.arange(0, 13)
fig, axes = new(7, 3.6, ncols=2, sharey=True)
for ax, f, name in ((axes[0], per_field_sum, 'Per-field BM25, summed'), (axes[1], bm25f, 'BM25F')):
    for n, (t, mk, ls) in enumerate(((0, 'o', '-'), (1, 's', '--'), (2, '^', ':'))):
        y = [f({'title': t, 'body': b}) for b in body]
        ax.plot(body, y, ls, marker=mk, color=C.series[n], markersize=5)
        if f is per_field_sum:
            ax.annotate(f"title {t}", (body[-1], y[-1]), xytext=(4, 0), textcoords='offset points',
                        va='center', fontsize=11, color=C.series[n])
        else:  # the curves converge, so label them where they start
            at = [(1, y[1]), (0, y[0]), (0, y[0])][n]
            ax.annotate(f"title {t}", at, xytext=[(3.2, 1.2), (3.2, 6.6), (1.0, 8.2)][n],
                        textcoords='data', va='center', fontsize=11, color=C.series[n],
                        arrowprops=dict(arrowstyle='-', color=C.series[n], linewidth=1))
    ax.axhline(4.4, color=C.muted, linestyle=(0, (2, 3)), linewidth=1)
    ax.set_xlabel('body occurrences')
    ax.set_title(name)
    ax.set_xlim(0, 15.5)
    ax.set_xticks([0, 3, 6, 9, 12])
axes[0].text(15.3, 4.55, 'one-field limit 4.4', ha='right', fontsize=10, color=C.muted)
axes[0].set_ylabel('score of the term')
axes[0].set_ylim(0, 13)
fig.tight_layout()
if png:
    fig.savefig(png / 'bm25f-curves.png', dpi=110, facecolor=C.bg)
save(fig, 'bm25f', 'score-curves.svg')

# ---------------------------------------------------------------- the site query
data = json.loads((HERE.parent / 'experiments' / 'search' / 'data' / 'bm25f_site.json').read_text(encoding='utf-8'))
terms = data['terms']
docs = list(data['docs'])
fig, ax = new(7, 3.0)
rows = []
for d in docs:
    for method, label in (('perfield', 'per-field sum'), ('bm25f', 'BM25F')):
        rows.append((f"{d}\n{label}", data['docs'][d][method]))
hatches = ['', '//', '..', 'xx']
for i, (lab, vals) in enumerate(reversed(rows)):
    left = 0
    for j, v in enumerate(vals):
        ax.barh(i, v, left=left, color=C.series[j], hatch=hatches[j], edgecolor=C.bg, linewidth=0.6, height=0.62)
        left += v
    ax.text(left + 0.15, i, f"{left:.2f}", va='center', fontsize=11, color=C.text)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([r[0] for r in reversed(rows)], fontsize=10)
ax.set_xlabel(f'score for the query "{data["query"]}"')
ax.grid(axis='y', visible=False)
ax.set_xlim(0, max(sum(v) for _, v in rows) * 1.12)
handles = [plt.Rectangle((0, 0), 1, 1, facecolor=C.series[j], hatch=hatches[j], edgecolor=C.bg) for j in range(len(terms))]
ax.legend(handles, terms, ncol=4, loc='lower center', bbox_to_anchor=(0.45, 1.0), fontsize=10)
fig.tight_layout()
if png:
    fig.savefig(png / 'bm25f-site.png', dpi=110, facecolor=C.bg)
save(fig, 'bm25f', 'site-query.svg')
