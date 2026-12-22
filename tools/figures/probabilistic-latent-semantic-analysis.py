"""Figures for the Probabilistic Latent Semantic Analysis article.

Run with the system python:  python tools/figures/probabilistic-latent-semantic-analysis.py [png_dir]
em-curves.svg reads tools/experiments/topics/plsa_curves.csv (written by plsa_trace.py).
simplex.svg fits pLSA with K = 2 to the example restricted to three words (ship, ocean,
voyage) and prints the fitted values it draws.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'probabilistic-latent-semantic-analysis'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
MINUS = '−'


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. EM log-likelihood curves from 20 random starts
rows = np.loadtxt(HERE.parent / 'experiments' / 'topics' / 'plsa_curves.csv', delimiter=',', skiprows=1)
curves = rows[:, 1:]
it = np.arange(curves.shape[1])
fig, ax = new(7, 3.9)
levels = sorted({round(c[-1], 2) for c in curves}, reverse=True)
styles = ['-', '--', '-.', ':']
for c in curves:
    lvl = levels.index(round(c[-1], 2))
    ax.plot(it + 1, c, color=C.series[lvl], ls=styles[lvl], lw=1.4, alpha=0.85)
for lvl, v in enumerate(levels):
    n = sum(round(c[-1], 2) == v for c in curves)
    ypos = v + {0: 0.0, 1: 0.14, 2: -0.14, 3: 0.0}[lvl]
    ax.annotate(f'{v:.2f} ({n} start{"s" if n > 1 else ""})'.replace('-', MINUS), (it[-1] + 1, ypos), xytext=(6, 0),
                textcoords='offset points', color=C.series[lvl], fontsize=10, va='center')
plateau = curves[10]
# The page's caption: one start (seed 10, the 11th row) rests near -10.75 for about 200 iterations, then
# climbs to the best level, -10.55. Within 0.05 of -10.75 from iteration 8 to 240 (233 iterations, unbroken).
near = np.flatnonzero(np.abs(plateau + 10.75) < 0.05)
assert int(rows[10, 0]) == 10 and near[0] == 8 and near[-1] == 240 and len(near) == 233 == near[-1] - near[0] + 1
assert f'{plateau[-1]:.2f}' == '-10.55' and f'{curves.max(1).max():.2f}' == '-10.55'
assert all(np.all(np.diff(c) >= -1e-9) for c in curves)          # every curve rises monotonically
ax.annotate(f'one start rests near {MINUS}10.75\nfor 200 iterations,\nthen climbs to the best', (60, plateau[59]),
            xytext=(4, -10.2), textcoords='data', fontsize=10, color=C.text,
            arrowprops=dict(arrowstyle='->', color=C.muted, lw=1))
ax.set_xscale('log')
ax.set_xlabel('EM iteration + 1 (log scale)')
ax.set_ylabel('log-likelihood $\\mathcal{L}$')
ax.set_ylim(-20, -9.8)
ax.set_xlim(1, 520)
fig.tight_layout()
finish(fig, 'em-curves.svg')

# 2. the probability simplex for three words
terms = ['ship', 'ocean', 'voyage']
X = np.array([[1, 0, 1, 0, 0],      # ship   in d1..d5 (d6 has none of these words)
              [1, 1, 0, 0, 0],      # ocean
              [1, 0, 0, 1, 1]], float)  # voyage
best = None
for seed in range(20):
    rng = np.random.default_rng(seed)
    pw = rng.random((3, 2)); pw /= pw.sum(0)
    pd = rng.random((2, 5)); pd /= pd.sum(0)
    for _ in range(2000):
        j = pw[:, :, None] * pd[None]
        den = j.sum(1, keepdims=True); post = np.divide(j, den, out=np.zeros_like(j), where=den > 0)
        wgt = X[:, None, :] * post
        pw = wgt.sum(2); pw /= pw.sum(0)
        pd = wgt.sum(0); pd /= pd.sum(0)
    ll = float((X * np.log(pw @ pd + 1e-300)).sum())
    if best is None or ll > best[0] + 1e-9:
        best = (ll, pw.copy(), pd.copy())
ll, pw, pd = best
print('simplex example: log-likelihood', round(ll, 4))
print('topics P(w|z) (columns):\n', np.round(pw, 3))
print('P(z|d):\n', np.round(pd, 3))
emp = X / X.sum(0)
print('empirical P(w|d):\n', np.round(emp, 3))
print('fitted P(w|d):\n', np.round(pw @ pd, 3))

corner = np.array([[0.0, 0.0], [1.0, 0.0], [0.5, np.sqrt(3) / 2]])   # ship, ocean, voyage


def bary(p):
    return p @ corner


fig, ax = new(6.2, 5.0)
tri = np.vstack([corner, corner[:1]])
ax.plot(tri[:, 0], tri[:, 1], color=C.muted, lw=1)
for c, t, off in zip(corner, terms, [(-10, -16), (10, -16), (0, 12)]):
    ax.annotate(t, c, xytext=off, textcoords='offset points', ha='center', fontsize=11, color=C.text)
t1, t2 = bary(pw[:, 0]), bary(pw[:, 1])
ax.plot([t1[0], t2[0]], [t1[1], t2[1]], color=C.series[2], lw=3, alpha=0.8, zorder=1)
for t in (t1, t2):
    ax.scatter([t[0]], [t[1]], marker='D', s=70, color=C.series[2], zorder=3)
for t, name, off in ((t1, 'topic 1', (12, 4)), (t2, 'topic 2', (12, -4))):
    ax.annotate(name, t, xytext=off, textcoords='offset points', color=C.series[2], fontsize=11)
fit = pw @ pd
# What the page takes from this fit (values as the page prints them, from the unrounded numbers).
assert f'{ll:.2f}' == '-4.68'
assert [f'{v:.1f}' for v in pw[:, 0]] == ['0.5', '0.5', '0.0'] and [f'{v:.1f}' for v in pw[:, 1]] == ['0.0', '0.0', '1.0']
assert f'{fit[0, 1]:.1f}' == '0.5' and f'{fit[1, 1]:.1f}' == '0.5'   # d2 ("ocean") gets ship 0.5, ocean 0.5
assert np.allclose(fit[:, 0], emp[:, 0], atol=1e-4)                  # d1 lies on the segment already
assert np.allclose(fit[:, 1], pw[:, 0], atol=1e-4) and np.allclose(fit[:, 2], pw[:, 0], atol=1e-4)  # d2, d3 at topic 1
assert np.allclose(fit[:, 3], emp[:, 3]) and np.allclose(fit[:, 4], emp[:, 4])                   # d4, d5 not moved
for j in range(5):
    e, f = bary(emp[:, j]), bary(fit[:, j])
    ax.scatter([e[0]], [e[1]], marker='o', s=60, facecolor='none', edgecolor=C.series[0], lw=1.6, zorder=4)
    ax.scatter([f[0]], [f[1]], marker='x', s=50, color=C.series[1], zorder=5)
    if np.linalg.norm(e - f) > 1e-3:
        ax.annotate('', xy=f, xytext=e, arrowprops=dict(arrowstyle='->', color=C.series[1], lw=1.2))
    if j == 4:
        continue
    lab = {0: (8, 10), 1: (-6, 12), 2: (10, 6), 3: (-58, -6)}[j]
    ax.annotate(f'$d_{j + 1}$' if j != 3 else '$d_4, d_5$', e, xytext=lab, textcoords='offset points', color=C.series[0], fontsize=11)
ax.scatter([], [], marker='o', facecolor='none', edgecolor=C.series[0], label='observed word frequencies')
ax.scatter([], [], marker='x', color=C.series[1], label='fitted $P(w \\mid d)$')
ax.scatter([], [], marker='D', color=C.series[2], label='topics $P(w \\mid z)$')
ax.legend(loc='upper center', fontsize=10, bbox_to_anchor=(0.5, -0.02), ncol=3)
ax.set_aspect('equal'); ax.axis('off')
ax.set_xlim(-0.1, 1.1); ax.set_ylim(-0.12, 0.95)
finish(fig, 'simplex.svg')
