"""Figures for the Latent Dirichlet Allocation article (/wiki/latent-dirichlet-allocation).

Run with the system python:  python tools/figures/latent-dirichlet-allocation.py [png_dir]
plate.svg is a diagram. dirichlet-simplex.svg draws seeded Dirichlet samples. gibbs-trace.svg
replays tools/experiments/topics/lda_gibbs_toy.py (seed 18). topic-words.svg reads
tools/experiments/topics/reuters_lda20_topics.json (written by reuters_coherence_hand.py).
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle, FancyBboxPatch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'topics'))
from wikifig import plt, C, new, save  # noqa: E402
import lda_gibbs_toy as G  # noqa: E402

SLUG = 'latent-dirichlet-allocation'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None


def finish(fig, name):
    if PNG:
        PNG.mkdir(parents=True, exist_ok=True)
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


# 1. plate notation
fig, ax = new(7, 3.3)
ax.set_xlim(0, 10); ax.set_ylim(0, 4.6); ax.set_aspect('equal'); ax.axis('off')
R = 0.42
nodes = {'alpha': (0.6, 2.6), 'theta': (2.4, 2.6), 'z': (4.2, 2.6), 'w': (6.0, 2.6), 'phi': (6.0, 0.75), 'beta': (8.6, 0.75)}
labels = {'alpha': '$\\alpha$', 'theta': '$\\theta_d$', 'z': '$z_{d,i}$', 'w': '$w_{d,i}$', 'phi': '$\\phi_k$', 'beta': '$\\beta$'}
for k, (x, y) in nodes.items():
    if k in ('alpha', 'beta'):
        ax.plot([x], [y], 'o', color=C.text, ms=6)
        ax.annotate(labels[k], (x, y), xytext=(0, 12), textcoords='offset points', ha='center', fontsize=14, color=C.text)
        continue
    ax.add_patch(Circle((x, y), R, fc=C.muted if k == 'w' else C.surface2, ec=C.text, lw=1.3, zorder=2))
    ax.text(x, y, labels[k], ha='center', va='center', fontsize=13, color='#0f0f13' if k == 'w' else C.text, zorder=3)


def arrow(a, b):
    (x0, y0), (x1, y1) = nodes[a], nodes[b]
    v = np.array([x1 - x0, y1 - y0]); v /= np.linalg.norm(v)
    s = np.array([x0, y0]) + v * (0.12 if a in ('alpha', 'beta') else R)
    e = np.array([x1, y1]) - v * R
    ax.annotate('', xy=e, xytext=s, arrowprops=dict(arrowstyle='-|>', color=C.text, lw=1.3, mutation_scale=14))


for a, b in (('alpha', 'theta'), ('theta', 'z'), ('z', 'w'), ('phi', 'w'), ('beta', 'phi')):
    arrow(a, b)


def plate(x0, y0, x1, y1, label):
    ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0, boxstyle='round,pad=0,rounding_size=0.12', fill=False, ec=C.series[0], lw=1.4))
    ax.text(x1 - 0.12, y0 + 0.12, label, ha='right', va='bottom', fontsize=12, color=C.series[0])


plate(3.55, 1.95, 7.05, 3.3, '$N_d$')
plate(1.7, 1.55, 7.4, 3.75, '$D$')
plate(5.3, 0.05, 6.95, 1.4, '$K$')
ax.text(6.0, 4.1, 'shaded: observed', ha='center', fontsize=10, color=C.muted)
finish(fig, 'plate.svg')

# 2. Dirichlet samples on the simplex
corner = np.array([[0.0, 0.0], [1.0, 0.0], [0.5, np.sqrt(3) / 2]])
rng = np.random.default_rng(0)
settings = [((0.1, 0.1, 0.1), '$\\alpha = 0.1$'), ((1, 1, 1), '$\\alpha = 1$'), ((10, 10, 10), '$\\alpha = 10$'), ((4, 1, 1), '$\\alpha = (4, 1, 1)$')]
fig, axes = plt.subplots(1, 4, figsize=(7.6, 2.6))
for ax, (a, title) in zip(axes, settings):
    th = rng.dirichlet(a, size=600)
    xy = th @ corner
    tri = np.vstack([corner, corner[:1]])
    ax.plot(tri[:, 0], tri[:, 1], color=C.muted, lw=0.8)
    ax.scatter(xy[:, 0], xy[:, 1], s=4, color=C.series[0], alpha=0.6, lw=0)
    ax.set_title(title, fontsize=11, pad=14)
    ax.set_aspect('equal'); ax.axis('off')
    for c, t, off in zip(corner, ['1', '2', '3'], [(-6, -10), (6, -10), (0, 6)]):
        ax.annotate(t, c, xytext=off, textcoords='offset points', ha='center', fontsize=10, color=C.muted)
    mx = th.max(1).mean()
    ax.text(0.5, -0.2, f'mean largest\nshare {mx:.2f}', ha='center', va='top', fontsize=10, color=C.text)
    print(title, 'mean largest component', round(mx, 3))
fig.tight_layout()
finish(fig, 'dirichlet-simplex.svg')

# 3. Gibbs trace grid: rows are sweeps 0..10, columns the ten tokens
s = G.Sampler()
states = [list(s.z)]
logp = [G.log_joint(s.z)]
for _ in range(10):
    s.sweep(); states.append(list(s.z)); logp.append(G.log_joint(s.z))
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(8.2, 4.0), gridspec_kw={'width_ratios': [3.2, 1.2]})
for r, z in enumerate(states):
    for c, k in enumerate(z):
        col = C.series[0] if k == 0 else C.series[1]
        ax.add_patch(plt.Rectangle((c, r), 0.92, 0.86, fc=col, ec='none', alpha=0.9))
        ax.text(c + 0.46, r + 0.45, str(k + 1), ha='center', va='center', fontsize=10, color='#ffffff')
    if G.is_split(z):
        ax.text(10.1, r + 0.45, 'split', va='center', fontsize=10, color=C.series[3])
ax.set_xlim(0, 11); ax.set_ylim(11, 0)
ax.set_xticks([c + 0.46 for c in range(10)])
ax.set_xticklabels([f'{G.TERMS[w]}\n$d_{d + 1}$' for d, w in G.TOKENS], fontsize=8.5, rotation=0)
ax.xaxis.tick_top()
ax.set_yticks([r + 0.43 for r in range(11)]); ax.set_yticklabels(['start'] + [str(i) for i in range(1, 11)])
ax.set_ylabel('after sweep')
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
ax.tick_params(length=0)
ax2.plot(logp, np.arange(11) + 0.43, 'o-', color=C.series[2], ms=4)
ax2.set_ylim(11, 0); ax2.set_yticks([])
ax2.set_xlabel('log p(w, z)')
for sp in ('left',): ax2.spines[sp].set_visible(False)
fig.tight_layout()
finish(fig, 'gibbs-trace.svg')
print('log p(w,z) by sweep:', [round(x, 2) for x in logp])

# 4. word probabilities in three Reuters topics
data = json.load(open(HERE.parent / 'experiments' / 'topics' / 'reuters_lda20_topics.json'))
pick = {'oil': 'Energy production', 'bank': 'Interest rates', 'coffee': 'Soft commodities'}
chosen = [(pick[t['words'][0]], t) for t in data['topics'] if t['words'][0] in pick and not (t['words'][0] == 'oil' and t['words'][1] != 'gas')]
fig, axes = plt.subplots(1, 3, figsize=(7.6, 4.2), sharex=True)
for i, (ax, (name, t)) in enumerate(zip(axes, chosen)):
    n = 12
    ax.barh(range(n), t['p'][:n], color=C.series[i], height=0.7)
    ax.set_yticks(range(n)); ax.set_yticklabels(t['words'][:n], fontsize=10)
    ax.set_ylim(n - 0.5, -0.5)
    ax.set_title(name, fontsize=11)
    ax.text(0.98, 0.02, f"top 10: {t['mass10']:.0%}\ntop 100: {t['mass100']:.0%}", transform=ax.transAxes, ha='right', va='bottom', fontsize=10, color=C.text)
    ax.grid(axis='y', visible=False)
axes[1].set_xlabel('probability of the word in the topic, $\\hat\\phi_{k,w}$')
fig.tight_layout()
finish(fig, 'topic-words.svg')
