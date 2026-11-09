"""Figures for the relevance-feedback article.

rocchio-plane.svg: the two-term example of tools/experiments/feedback/rocchio2d.py: the original
    query, the judged documents, their centroids, and the revised queries of Rocchio and Ide dec-hi.
residual-scatter.svg: residual average precision per Cranfield query before and after feedback,
    for RSJ reweighting of BM25 and for Rocchio on TF-IDF, from
    tools/experiments/cranfield/data/feedback.json (written by feedback_detail.py).

Run: python tools/figures/relevance-feedback.py [png_dir]
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'feedback'))
from wikifig import plt, C, new, save  # noqa: E402
import rocchio2d as R  # noqa: E402

png = Path(sys.argv[1]) if len(sys.argv) > 1 else None

# ---------------------------------------------------------------- the plane
fig, axes = new(7, 3.9, ncols=2)


def arrow(ax, v, color, ls='-', lw=2.2, unit=False):
    if unit:
        n = math.hypot(*v)
        v = (v[0] / n, v[1] / n)
    ax.annotate('', xy=v, xytext=(0, 0),
                arrowprops=dict(arrowstyle='-|>', color=color, linewidth=lw, linestyle=ls, mutation_scale=14))
    return v


for ax in axes:
    ax.set_xlim(-0.05, 1.45)
    ax.set_ylim(-0.3, 1.25)
    ax.set_aspect('equal')
    ax.set_yticks([0, 0.4, 0.8, 1.2])
    ax.set_xlabel('weight of rocket')
    for k, v in R.REL.items():
        ax.plot(*v, 'o', color=C.series[2], markersize=8, zorder=5)
        ax.annotate(k, v, xytext=(6, 2), textcoords='offset points', fontsize=11, color=C.series[2])
    for k, v in R.NON.items():
        ax.plot(*v, 'X', color=C.series[1], markersize=9, zorder=5)
        ax.annotate(k, v, xytext=(4, 5) if k == 'N1' else (-24, 6), textcoords='offset points', fontsize=11,
                    color=C.series[1])
    for k, v in R.UNSEEN.items():
        ax.plot(*v, 'o', markerfacecolor='none', markeredgecolor=C.text, markersize=8, zorder=5)
        ax.annotate(k, v, xytext=(6, -12), textcoords='offset points', fontsize=11, color=C.text)
axes[0].set_ylabel('weight of nozzle')

ax = axes[0]
ax.set_title('Rocchio (α 1, β 0.75, γ 0.15)', fontsize=11)
cr, cn = R.centroid(R.REL.values()), R.centroid(R.NON.values())
ax.plot(*cr, 'P', color=C.series[2], markersize=10, zorder=6)
ax.annotate('relevant centroid', cr, xytext=(-40, 26), textcoords='offset points', fontsize=10, color=C.series[2])
ax.plot(*cn, 'P', color=C.series[1], markersize=10, zorder=6)
ax.annotate('nonrelevant centroid', cn, xytext=(-110, -30), textcoords='offset points', fontsize=10, color=C.series[1])
arrow(ax, R.Q0, C.series[0], lw=2.4)
ax.annotate('q0', R.Q0, xytext=(-2, -16), textcoords='offset points', fontsize=11, color=C.series[0])
qm = R.rocchio()
arrow(ax, qm, C.series[3], lw=2.4)
ax.annotate(f'qm ({qm[0]:.2f}, {qm[1]:.2f})', qm, xytext=(-70, 10), textcoords='offset points', fontsize=11, color=C.series[3])
# the three components, head to tail
p1 = (R.Q0[0] + 0.75 * cr[0], R.Q0[1] + 0.75 * cr[1])
ax.annotate('', xy=p1, xytext=R.Q0, arrowprops=dict(arrowstyle='-|>', color=C.series[2], linestyle='--', linewidth=1.3))
ax.annotate('', xy=qm, xytext=p1, arrowprops=dict(arrowstyle='-|>', color=C.series[1], linestyle='--', linewidth=1.3))

ax = axes[1]
ax.set_title('Ide dec-hi (unnormalized sums)', fontsize=11)
arrow(ax, R.Q0, C.series[0], lw=2.4)
ax.annotate('q0', R.Q0, xytext=(6, -14), textcoords='offset points', fontsize=11, color=C.series[0])
qi = R.ide_dec_hi()
s = 1 / math.hypot(*qi) * 1.3       # drawn at length 1.3, direction is what ranks
qd = (qi[0] * s, qi[1] * s)
arrow(ax, qd, C.series[4], lw=2.4)
ax.annotate(f'q dec-hi ({qi[0]:.1f}, {qi[1]:.1f}),\ndrawn shortened', qd, xytext=(8, -4), textcoords='offset points',
            fontsize=10, color=C.series[4])
qr = R.rocchio()
s = 1 / math.hypot(*qr) * 1.3
arrow(ax, (qr[0] * s, qr[1] * s), C.series[3], ls=':', lw=1.6)
ax.annotate('Rocchio', (qr[0] * s, qr[1] * s), xytext=(4, 4), textcoords='offset points', fontsize=10, color=C.series[3])
fig.tight_layout()
if png:
    fig.savefig(png / 'rocchio-plane.png', dpi=110, facecolor=C.bg)
save(fig, 'relevance-feedback', 'rocchio-plane.svg')

# ---------------------------------------------------------------- residual scatter
g = json.loads((HERE.parent / 'experiments' / 'cranfield' / 'data' / 'feedback.json').read_text(encoding='utf-8'))
fig, axes = new(7, 3.6, ncols=2, sharey=True)
for ax, (a, b, title) in zip(axes, (('bm25_before', 'rsj_after', 'BM25, RSJ reweighting'),
                                    ('tfidf_before', 'rocchio_after', 'TF-IDF, Rocchio expansion'))):
    x, y = g[a], g[b]
    ax.plot([0, 1], [0, 1], color=C.muted, linewidth=1, linestyle=(0, (3, 3)))
    ax.scatter(x, y, s=12, color=C.series[0], alpha=0.7, edgecolors='none')
    up = sum(1 for p, q in zip(x, y) if q > p + 1e-12)
    dn = sum(1 for p, q in zip(x, y) if q < p - 1e-12)
    ax.text(0.03, 0.92, f'{up} improved', fontsize=10, color=C.text)
    ax.text(0.97, 0.04, f'{dn} harmed', fontsize=10, color=C.text, ha='right')
    ax.set_title(title, fontsize=11)
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_aspect('equal')
    ax.set_xlabel('residual AP before')
axes[0].set_ylabel('residual AP after')
fig.tight_layout()
if png:
    fig.savefig(png / 'residual-scatter.png', dpi=110, facecolor=C.bg)
save(fig, 'relevance-feedback', 'residual-scatter.svg')
