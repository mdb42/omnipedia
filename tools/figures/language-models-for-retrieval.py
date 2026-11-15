"""Figures for the language-models-for-retrieval article, from
tools/experiments/cranfield/data/lm.json (written by lm_example.py).

smoothing.svg: MAP on all 225 Cranfield queries against the Dirichlet prior mu (left, log scale)
    and the Jelinek-Mercer document weight lambda (right), with BM25 as a reference line.

Run: python tools/figures/language-models-for-retrieval.py [png_dir]
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

g = json.loads((HERE.parent / 'experiments' / 'cranfield' / 'data' / 'lm.json').read_text(encoding='utf-8'))
bm = g['bm25_map']

fig, axes = new(7, 3.4, ncols=2, sharey=True)
ax = axes[0]
mus = [x for x, _ in g['dirichlet']]
ms = [y for _, y in g['dirichlet']]
ax.plot(mus, ms, color=C.series[0], marker='o', markersize=4)
ax.set_xscale('log')
ax.set_xlabel(r'Dirichlet prior $\mu$ (log scale)')
ax.set_ylabel('MAP, 225 queries')
i = max(range(len(ms)), key=lambda k: ms[k])
ax.annotate(f'best: {ms[i]:.3f}\nat $\\mu$ = {mus[i]}', (mus[i], ms[i]), xytext=(mus[i] * 3, ms[i] + 0.006),
            fontsize=10, color=C.text, arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
j = mus.index(2000)
ax.annotate(f'{ms[j]:.3f} at 2000', (2000, ms[j]), xytext=(150, 0.245), fontsize=10, color=C.text,
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))

ax = axes[1]
lams = [x for x, _ in g['jm']]
ml = [y for _, y in g['jm']]
ax.plot(lams, ml, color=C.series[2], marker='s', markersize=4)
ax.set_xlabel(r'Jelinek-Mercer document weight $\lambda$')
i = max(range(len(ml)), key=lambda k: ml[k])
ax.annotate(f'best: {ml[i]:.3f}\nat $\\lambda$ = {lams[i]}', (lams[i], ml[i]), xytext=(0.45, 0.255),
            fontsize=10, color=C.text, arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
for a in axes:
    a.axhline(bm, color=C.series[1], linestyle='--', linewidth=1.2)
axes[0].text(55, bm + 0.002, f'BM25 {bm:.3f}', fontsize=10, color=C.series[1])
axes[1].text(0.1, bm + 0.002, f'BM25 {bm:.3f}', fontsize=10, color=C.series[1])
axes[0].set_ylim(0.225, 0.32)
fig.tight_layout()
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / "lm-smoothing.png", dpi=110, facecolor=C.bg)
save(fig, "language-models-for-retrieval", "smoothing.svg")
