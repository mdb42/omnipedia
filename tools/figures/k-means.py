"""Figures for the k-means article (/library/k-means).

Run with the system python:  python tools/figures/k-means.py [png_dir]
The trace is recomputed here with the same algorithm as
tools/experiments/clustering/lloyd_worked.py (six points A-F, K = 2).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'k-means'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
NAMES = list('ABCDEF')
P = np.array([[1, 1], [1.5, 2], [3, 4], [5, 7], [3.5, 5], [4.5, 5]], float)
MARK = ['o', 's']


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def assign(cents, prev=None):
    d = ((P[:, None, :] - cents[None]) ** 2).sum(2)
    a = d.argmin(1)
    if prev is not None:
        keep = np.isclose(d[np.arange(len(P)), prev], d.min(1))
        a = np.where(keep, prev, a)
    return a


def rss(cents, a):
    return float(((P - cents[a]) ** 2).sum())


def trace(seeds):
    """List of (centroids used for assignment, assignment, RSS after assignment, new centroids, RSS after update)."""
    cents = P[seeds].copy()
    out, a = [], None
    for _ in range(20):
        a2 = assign(cents, a)
        r_a = rss(cents, a2)
        new_c = np.array([P[a2 == k].mean(0) for k in range(2)])
        out.append((cents, a2, r_a, new_c, rss(new_c, a2)))
        if a is not None and (a2 == a).all():
            break
        a, cents = a2, new_c
    return out


def panel(ax, cents, a, title, old=None, label_shift=None):
    ax.set_xlim(0.2, 6.2)
    ax.set_ylim(0.2, 7.8)
    ax.set_aspect('equal')
    ax.set_xticks(range(1, 7))
    ax.set_yticks(range(1, 8))
    ax.tick_params(labelsize=10)
    for i, p in enumerate(P):
        c = cents[a[i]]
        ax.plot([p[0], c[0]], [p[1], c[1]], color=C.series[a[i]], lw=1, ls=(0, (2, 2)), alpha=0.8)
    for k in range(2):
        m = a == k
        ax.scatter(P[m, 0], P[m, 1], s=46, marker=MARK[k], color=C.series[k], edgecolor=C.bg, linewidth=0.8, zorder=3)
    for i, p in enumerate(P):
        dx, dy = (label_shift or {}).get(NAMES[i], (0.16, 0.16))
        ax.text(p[0] + dx, p[1] + dy, NAMES[i], fontsize=11, color=C.text, zorder=4)
    if old is not None:
        for k in range(2):
            if np.allclose(old[k], cents[k]):
                continue
            ax.annotate('', xy=cents[k], xytext=old[k],
                        arrowprops=dict(arrowstyle='->', color=C.muted, lw=1.2, shrinkA=4, shrinkB=7))
            ax.scatter([old[k][0]], [old[k][1]], s=70, marker='x', color=C.muted, linewidth=1.5, zorder=3)
    for k in range(2):
        ax.scatter([cents[k][0]], [cents[k][1]], s=150, marker='X', color=C.series[k], edgecolor=C.text,
                   linewidth=1.0, zorder=5)
    ax.set_title(title, fontsize=11, loc='left')


T = trace([0, 1])
for row in T:
    print('RSS after assignment %.4f, after update %.4f' % (row[2], row[4]))
shift = {'A': (0.16, -0.45), 'B': (-0.45, 0.2), 'C': (-0.5, -0.45), 'E': (-0.5, 0.15), 'F': (0.16, 0.2)}
fig, axes = plt.subplots(1, 3, figsize=(7.2, 3.9), sharey=True)
panel(axes[0], T[0][0], T[0][1], '1. Assign (seeds A, B)\nRSS 74.5', label_shift=shift)
panel(axes[1], T[0][3], T[1][1], '2. Update, reassign\nRSS 20.7, then 11.19', old=T[0][0], label_shift=shift)
panel(axes[2], T[1][3], T[2][1], '3. Update: converged\nRSS 7.875', old=T[1][0], label_shift=shift)
fig.subplots_adjust(wspace=0.12)
finish(fig, 'trace.svg')

# local minimum from seeds D and E, next to the optimum
T2 = trace([3, 4])
print('from D, E: final RSS %.4f' % T2[-1][4])
fig, axes = plt.subplots(1, 2, figsize=(6.0, 4.1), sharey=True)
panel(axes[0], T[-1][3], T[-1][1], 'Seeds A, B: RSS 7.875\n{A, B}, {C, D, E, F}', label_shift=shift)
# seed D is listed first, so swap the cluster indices to keep A's cluster blue
panel(axes[1], T2[-1][3][::-1], 1 - T2[-1][1], 'Seeds D, E: RSS 10.67\n{A, B, C}, {D, E, F}', label_shift=shift)
fig.subplots_adjust(wspace=0.12)
finish(fig, 'local-minimum.svg')

# RSS of cluster 2 (B, C, D, E, F) as its centroid slides from the seed B toward and past the mean
members = P[[1, 2, 3, 4, 5]]
start, mean = P[1], members.mean(0)
t = np.linspace(-0.2, 1.6, 200)
vs = start[None] + t[:, None] * (mean - start)[None]
r = ((members[None] - vs[:, None]) ** 2).sum((1, 2))
fig, ax = new(7, 3.6)
ax.plot(t, r, color=C.series[0], lw=2.2)
base = ((members - mean) ** 2).sum()
ax.axhline(base, color=C.muted, lw=0.9, ls=(0, (2, 3)))
for tt, lab, ha in ((0, 'at seed B (1.5, 2)\nRSS 74.5', 'left'), (1, 'at the mean (3.5, 4.6)\nRSS 20.7', 'center')):
    v = start + tt * (mean - start)
    y = ((members - v) ** 2).sum()
    ax.plot([tt], [y], 'o', color=C.series[1], ms=7, mec=C.bg, zorder=3)
    ax.text(tt + (0.04 if ha == 'left' else 0), y + (4 if ha == 'left' else 9), lab, fontsize=11, color=C.text, ha=ha)
ax.annotate('', xy=(0.5, base), xytext=(0.5, ((members - (start + 0.5 * (mean - start))) ** 2).sum()),
            arrowprops=dict(arrowstyle='<->', color=C.muted, lw=1))
ax.text(0.47, 25, '5 |v - mean|²', fontsize=11, color=C.muted, ha='right')
ax.set_xlabel('Position of the centroid v along the line from B (0) to the mean (1)')
ax.set_ylabel('RSS of the cluster {B, C, D, E, F}')
ax.set_xlim(-0.2, 1.6)
ax.set_ylim(0, 100)
finish(fig, 'rss-parabola.svg')
