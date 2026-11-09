"""Figures for the Latent Semantic Indexing article (/wiki/latent-semantic-indexing).

Run with the system python:  python tools/figures/latent-semantic-indexing.py [png_dir]
The worked example is the matrix of tools/experiments/topics/lsi_walkthrough.py (same sign
convention); the Cranfield spectrum is read from cranfield_singular_values.csv, written by
tools/experiments/topics/cranfield_spectrum.py.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'topics'))
from wikifig import plt, C, new, save  # noqa: E402
from lsi_walkthrough import C as CM, terms, svd_fixed  # noqa: E402

SLUG = 'latent-semantic-indexing'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


U, s, Vt = svd_fixed(CM)
docs = np.diag(s[:2]) @ Vt[:2]          # U_2^T C
tvec = U[:, :2] @ np.diag(s[:2])        # term coordinates on the same scale
q = np.array([0, 1, 1, 0, 0], float)
qv = U[:, :2].T @ q

# 1. the latent plane
fig, ax = new(7, 5.2)
ax.axhline(0, color=C.muted, lw=0.8); ax.axvline(0, color=C.muted, lw=0.8)
sea = [0, 1, 2]
for i, t in enumerate(terms):
    x, y = tvec[i]
    ax.scatter([x], [y], marker='s', s=46, color=C.series[1], zorder=3)
    off = {'ship': (8, 4), 'boat': (8, -12), 'ocean': (8, -12), 'voyage': (8, -4), 'trip': (8, 0)}[t]
    ax.annotate(t, (x, y), xytext=off, textcoords='offset points', color=C.series[1], fontsize=11,
                ha='right' if off[0] < 0 else 'left')
for j in range(6):
    x, y = docs[:, j]
    ax.plot([0, x], [0, y], color=C.series[0], lw=1.2, alpha=0.55)
    ax.scatter([x], [y], marker='o', s=46, color=C.series[0], zorder=3)
    off = {0: (6, 6), 1: (-8, -16), 2: (-10, 6), 3: (6, 4), 4: (6, -14), 5: (-28, 4)}[j]
    ax.annotate(f'$d_{j + 1}$', (x, y), xytext=off, textcoords='offset points', color=C.series[0], fontsize=12)
ax.annotate('', xy=qv, xytext=(0, 0), arrowprops=dict(arrowstyle='->', color=C.series[2], lw=2, linestyle='--'))
ax.text(-0.03, -0.5, 'query\nboat ocean,\nalong $d_2$', color=C.series[2], fontsize=10, ha='right', va='center')
ax.set_xlabel('dimension 1 (overall weight)')
ax.set_ylabel('dimension 2 (sea $-$, travel $+$)')
ax.set_xlim(-0.5, 1.8); ax.set_ylim(-1.05, 1.2)
ax.set_aspect('equal')
ax.plot([], [], 's', color=C.series[1], label='terms ($U_2\\Sigma_2$ rows)')
ax.plot([], [], 'o', color=C.series[0], label='documents ($U_2^{\\mathsf{T}}C$ columns)')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=10)
finish(fig, 'latent-plane.svg')

# 2. C and C_2 side by side
C2 = U[:, :2] @ np.diag(s[:2]) @ Vt[:2]
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.0))
for ax, M, title in ((axes[0], CM, 'original counts $C$'), (axes[1], C2, 'rank-2 approximation $C_2$')):
    ax.imshow(M, cmap='RdBu', vmin=-1.1, vmax=1.1, aspect='auto')
    ax.grid(False)
    for i in range(5):
        for j in range(6):
            v = M[i, j]
            ax.text(j, i, f'{v:.0f}' if M is CM else f'{v:.2f}'.replace('-', '−'), ha='center', va='center', fontsize=10,
                    color='#ffffff' if abs(v) > 0.6 else '#0f0f13')
    ax.set_xticks(range(6)); ax.set_xticklabels([f'$d_{j + 1}$' for j in range(6)])
    ax.set_yticks(range(5)); ax.set_yticklabels(terms if ax is axes[0] else [])
    ax.set_title(title, fontsize=11)
    for sp in ax.spines.values(): sp.set_visible(False)
    ax.tick_params(length=0)
# outline the cells the article discusses
for (i, j) in ((1, 2), (2, 2)):
    axes[1].add_patch(plt.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, ec=C.series[3], lw=2))
fig.tight_layout()
finish(fig, 'rank-two-matrix.svg')

# 3. Cranfield spectrum
sv = np.loadtxt(HERE.parent / 'experiments' / 'topics' / 'cranfield_singular_values.csv')
sv = sv[sv > 1e-10]
cum = np.cumsum(sv ** 2) / np.sum(sv ** 2)
k = np.arange(1, len(sv) + 1)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 3.3))
a1.plot(k, sv, color=C.series[0])
a1.set_xscale('log')
a1.set_xlabel('dimension $k$ (log scale)'); a1.set_ylabel('singular value $\\sigma_k$')
a1.annotate(f'$\\sigma_1$ = {sv[0]:.2f}', (1, sv[0]), xytext=(8, -4), textcoords='offset points', fontsize=10)
a1.set_title('Cranfield singular values', fontsize=11)
a2.plot(k, cum, color=C.series[0])
for kk, mk in ((100, 'o'), (500, 's')):
    a2.plot([kk], [cum[kk - 1]], mk, color=C.series[1])
    a2.annotate(f'k = {kk}: {cum[kk - 1]:.1%}', (kk, cum[kk - 1]), xytext=(10, -12), textcoords='offset points', fontsize=10)
a2.set_xlabel('dimensions kept $k$'); a2.set_ylabel('share of $\\|C\\|_F^2$ kept')
a2.set_ylim(0, 1.02); a2.set_xlim(0, len(sv))
a2.set_title('cumulative share', fontsize=11)
fig.tight_layout()
finish(fig, 'cranfield-spectrum.svg')
