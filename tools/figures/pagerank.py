"""Figures for the PageRank article (library page pagerank).

Run with the system python:  python tools/figures/pagerank.py [png_dir]
Writes SVGs to app/static/wiki/pagerank/. With png_dir, also writes PNG previews there.
The numbers come from the same construction as tools/experiments/crawling/pagerank_math.py.
"""
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'pagerank'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None

NAMES = 'ABCDE'
LINKS = {'A': 'BC', 'B': 'CE', 'C': 'A', 'D': 'C', 'E': ''}


def matrices(links, names):
    n = len(names)
    H = np.zeros((n, n))
    for q, t in links.items():
        for p in t:
            H[names.index(q), names.index(p)] = 1 / len(t)
    a = (H.sum(1) == 0).astype(float)
    return H, H + np.outer(a, np.ones(n) / n)


def google(S, d):
    return d * S + (1 - d) / S.shape[0]


def pagerank(S, d):
    n = S.shape[0]
    return np.linalg.solve((np.eye(n) - d * S).T, (1 - d) / n * np.ones(n))


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


R = 0.27  # node radius in data units


def draw_graph(ax, pos, links, labels=None, rad=None, node_fc=None, dashed=()):
    """Nodes as circles, links as arrows. rad maps (q, p) to an arc curvature."""
    rad = rad or {}
    for q, targets in links.items():
        for p in targets:
            r = rad.get((q, p), 0.0)
            (x0, y0), (x1, y1) = pos[q], pos[p]
            ang = np.arctan2(y1 - y0, x1 - x0)
            tilt = np.arctan(2 * r)  # arc3 leaves the chord at about this angle
            a0, a1 = ang - tilt, ang + np.pi + tilt
            start = (x0 + R * np.cos(a0), y0 + R * np.sin(a0))
            end = (x1 + (R + 0.02) * np.cos(a1), y1 + (R + 0.02) * np.sin(a1))
            ax.add_patch(FancyArrowPatch(
                start, end, connectionstyle=f'arc3,rad={r}', arrowstyle='-|>',
                mutation_scale=16, lw=1.6, color=C.muted, shrinkA=0, shrinkB=0, zorder=1))
    for n, (x, y) in pos.items():
        ax.add_patch(Circle((x, y), R, fc=(node_fc or {}).get(n, C.surface2), ec=C.accent,
                            lw=1.6, ls='--' if n in dashed else '-', zorder=2))
        ax.text(x, y, n, ha='center', va='center', fontsize=14, color=C.text, zorder=3)
        if labels and n in labels:
            text = labels[n]
            if isinstance(text, tuple):  # (text, 'right' or 'left'): beside the node instead of below
                side = 1 if text[1] == 'right' else -1
                ax.text(x + side * (R + 0.08), y, text[0], ha='left' if side > 0 else 'right', va='center',
                        fontsize=11, color=C.text, zorder=3)
            else:
                ax.text(x, y - R - 0.12, text, ha='center', va='top', fontsize=11, color=C.text, zorder=3)
    ax.set_aspect('equal')
    ax.axis('off')


H, S = matrices(LINKS, NAMES)
d = 0.85
pi = pagerank(S, d)
print('PageRank:', np.round(pi, 4))

# 1. The running example
POS = {'A': (0.0, 1.0), 'B': (1.7, 1.8), 'C': (1.7, 0.2), 'D': (3.4, 0.2), 'E': (3.4, 1.8)}
fig, ax = new(7, 3.4)
draw_graph(ax, POS, LINKS, rad={('A', 'C'): 0.25, ('C', 'A'): 0.25}, dashed={'E'})
ax.text(3.4 + R + 0.12, 1.8, 'E: dangling\n(no out-links)', ha='left', va='center', fontsize=11, color=C.muted)
ax.text(3.4 + R + 0.12, 0.2, 'D: no in-links', ha='left', va='center', fontsize=11, color=C.muted)
ax.set_xlim(-0.5, 5.0)
ax.set_ylim(-0.25, 2.25)
finish(fig, 'example-web.svg')

# 2. What goes wrong without the fixes
fig, (a1, a2) = plt.subplots(1, 2, figsize=(7, 3.6))
toy1 = {'X': 'YZ', 'Y': 'Z', 'Z': ''}
p1 = {'X': (0, 1.4), 'Y': (1.4, 1.4), 'Z': (0.7, 0.2)}
draw_graph(a1, p1, toy1, labels={'X': ('0 from\nk = 1', 'left'), 'Y': ('0 from\nk = 2', 'right'), 'Z': '0 from k = 3'}, dashed={'Z'})
a1.set_title('Dangling page: rank leaks away', fontsize=12)
a1.set_xlim(-1.0, 2.4)
a1.set_ylim(-0.5, 1.9)
toy2 = {'X': 'Y', 'Y': 'XZ', 'Z': 'W', 'W': 'Z'}
p2 = {'X': (0, 1.4), 'Y': (1.4, 1.4), 'Z': (1.4, 0.2), 'W': (0, 0.2)}
draw_graph(a2, p2, toy2, rad={('X', 'Y'): 0.25, ('Y', 'X'): 0.25, ('Z', 'W'): 0.25, ('W', 'Z'): 0.25},
           labels={'X': '→ 0', 'Y': ('→ 0', 'right'), 'Z': ('→ 0.5', 'right'), 'W': '→ 0.5'},
           node_fc={'Z': C.seq[0], 'W': C.seq[0]})
a2.set_title('Spider trap: Z and W keep it all', fontsize=12)
a2.set_xlim(-0.6, 2.3)
a2.set_ylim(-0.5, 1.9)
finish(fig, 'without-fixes.svg')

# 3. Eigenvalues of S and G in the complex plane
evS = np.linalg.eigvals(S.T)
evG = np.linalg.eigvals(google(S, d).T)
fig, ax = new(5.6, 5.0)
t = np.linspace(0, 2 * np.pi, 400)
ax.plot(np.cos(t), np.sin(t), color=C.muted, lw=1.2)
ax.plot(d * np.cos(t), d * np.sin(t), color=C.muted, lw=1.2, ls='--')
ax.text(0.0, -1.03, 'unit circle', color=C.muted, fontsize=11, ha='center', va='top')
ax.text(0.0, -0.80, '|λ| = d = 0.85', color=C.muted, fontsize=11, ha='center', va='bottom')
for z in evS:
    if abs(z - 1) < 1e-9:
        continue
    ax.annotate('', xy=(d * z.real, d * z.imag), xytext=(z.real, z.imag),
                arrowprops=dict(arrowstyle='->', color=C.muted, lw=1))
ax.plot(evS.real, evS.imag, 'o', ms=10, mfc='none', mec=C.series[0], mew=2, ls='none')
ax.plot(evG.real, evG.imag, 's', ms=7, color=C.series[1], ls='none')
ax.plot([], [], 'o', ms=9, mfc='none', mec=C.series[0], mew=2, ls='none', label='eigenvalues of S')
ax.plot([], [], 's', ms=7, color=C.series[1], ls='none', label='eigenvalues of G (d = 0.85)')
ax.annotate('λ = 1 (both)', xy=(1, 0), xytext=(0.75, 1.0), color=C.text, fontsize=11, ha='center',
            arrowprops=dict(arrowstyle='-', color=C.muted, lw=0.8))
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.14), ncol=1, fontsize=11)
ax.set_xlim(-1.15, 1.15)
ax.set_ylim(-1.2, 1.15)
ax.set_aspect('equal')
ax.set_xlabel('real part')
ax.set_ylabel('imaginary part')
finish(fig, 'eigenvalues.svg')
print('eig S', np.round(sorted(evS, key=lambda z: -abs(z)), 4))
print('eig G', np.round(sorted(evG, key=lambda z: -abs(z)), 4))

# 4. Power iteration trajectories
G = google(S, d)
K = 16
traj = [np.ones(5) / 5]
for _ in range(K):
    traj.append(traj[-1] @ G)
traj = np.array(traj)
fig, ax = new(7, 3.9)
markers = ['o', 's', '^', 'D', 'v']
for i, n in enumerate(NAMES):
    ax.plot(range(K + 1), traj[:, i], color=C.series[i], marker=markers[i], ms=5, lw=1.6)
    ax.axhline(pi[i], color=C.series[i], lw=0.8, ls=':')
offsets = {'A': 0.012, 'C': -0.012, 'B': 0, 'D': 0, 'E': 0}
for i, n in enumerate(NAMES):
    ax.text(K + 0.4, pi[i] + offsets[n], f'{n}  {pi[i]:.3f}', va='center', fontsize=11, color=C.text)
ax.set_xlim(0, K + 2.6)
ax.set_xticks(range(0, K + 1, 2))
ax.set_xlabel('iteration k')
ax.set_ylabel('probability of page')
finish(fig, 'power-iteration.svg')

# 5. Convergence: error per iteration against the d^k bound
toy3 = {'X': 'YZ', 'Y': 'W', 'W': 'Y', 'Z': 'V', 'V': 'Z'}
_, S3 = matrices(toy3, 'XYWZV')
fig, axes = plt.subplots(1, 2, figsize=(7, 3.9), sharey=True)
ds = (0.5, 0.85, 0.95)
ls = ['-', '-', '-']
mk = ['o', 's', '^']
for ax, SS, title in ((axes[0], S, 'Running example'), (axes[1], S3, 'Two spider traps')):
    n = SS.shape[0]
    for j, dd in enumerate(ds):
        Gd = google(SS, dd)
        p = pagerank(SS, dd)
        x = np.ones(n) / n
        if SS is S3:
            x = np.array([0.6, 0.1, 0.1, 0.1, 0.1])  # start off the symmetric uniform vector
        e0 = np.abs(x - p).sum()
        errs = [e0]
        for _ in range(60):
            x = x @ Gd
            errs.append(np.abs(x - p).sum())
        k = np.arange(61)
        errs = np.array(errs)
        keep = errs > 1e-15
        ax.semilogy(k[keep], errs[keep], color=C.series[j], marker=mk[j], ms=4, markevery=5, lw=1.6)
        ax.semilogy(k, e0 * dd ** k, color=C.series[j], lw=1.1, ls='--')
        lab_k = 60 if dd != 0.5 else 30
        ax.text(lab_k, e0 * dd ** lab_k * 8, f'd = {dd}', color=C.text, fontsize=11, ha='right', va='bottom')
    ax.set_title(title, fontsize=12)
    ax.set_xlabel('iteration k')
    ax.set_ylim(1e-16, 3)
    ax.set_xlim(0, 62)
axes[0].set_ylabel('L1 error (log scale)')
fig.tight_layout()
finish(fig, 'convergence.svg')
