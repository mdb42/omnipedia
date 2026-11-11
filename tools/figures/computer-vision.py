"""Figures for /library/computer-vision.

Reads tools/experiments/data-science/data/computer-vision.json
(run tools/experiments/data-science/computer-vision.py first).
Run:  python tools/figures/computer-vision.py [png_dir]
"""
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'computer-vision'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
D = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'data-science' / 'data'
                / f'{SLUG}.json').read_text(encoding='utf-8'))

SEQ = LinearSegmentedColormap.from_list('seq', [C.bg, C.seq[2], C.seq[6], '#dbe9fb'])
DIV = LinearSegmentedColormap.from_list('div', [C.series[1], '#3a3a46', C.series[0]])


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def grid(ax, M, cmap, vmin, vmax, title, fmt='{:d}', fs=9):
    M = np.asarray(M)
    ax.imshow(M, cmap=cmap, vmin=vmin, vmax=vmax, interpolation='nearest')
    n, m = M.shape
    for i in range(n):
        for j in range(m):
            v = M[i, j]
            frac = (v - vmin) / (vmax - vmin)
            col = '#0f0f13' if (cmap is SEQ and frac > 0.62) else C.text
            ax.text(j, i, fmt.format(int(round(v))), ha='center', va='center', fontsize=fs, color=col)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title(title, fontsize=11)


# ---------------------------------------------------------------- the worked convolution
W = D['worked']
fig, axs = plt.subplots(1, 4, figsize=(10.5, 3.3), gridspec_kw=dict(width_ratios=[8, 6, 6, 3.6]))
grid(axs[0], W['image'], SEQ, 0, 16, 'Image (a 7), 8 × 8', fs=8)
r, c = W['window_rc']
axs[0].add_patch(plt.Rectangle((c - 0.5, r - 0.5), 3, 3, fill=False, edgecolor=C.series[3], lw=2))
lim = 45
grid(axs[1], W['fv'], DIV, -lim, lim, 'Vertical-edge map, 6 × 6', fs=8)
axs[1].add_patch(plt.Rectangle((c - 0.5, r - 0.5), 1, 1, fill=False, edgecolor=C.series[3], lw=2))
grid(axs[2], W['relu'], SEQ, 0, lim, 'After ReLU', fs=8)
grid(axs[3], W['pooled'], SEQ, 0, lim, '2 × 2 max pool', fs=9)
fig.tight_layout()
out(fig, 'convolution-worked.svg')

# ---------------------------------------------------------------- shift experiment
S = D['shift']['summary']
names = [('logistic', 'Logistic regression (650 parameters)'), ('mlp', 'MLP, 64 hidden units (4,810)'),
         ('cnn', 'Small CNN (810)')]
fig, ax = new(7.0, 3.0)
for k, (m, label) in enumerate(names):
    y = 2 - k
    for cond, col, mk in (('none', C.series[0], 'o'), ('shifted', C.series[1], 's')):
        s = S[m][cond]
        ax.plot([s['q1'], s['q3']], [y, y], color=col, lw=3, solid_capstyle='round', alpha=0.6)
        ax.plot(s['median'], y, mk, color=col, ms=9, markeredgecolor=C.bg, markeredgewidth=1.5)
    ax.text(0.33, y + 0.25, label, fontsize=10, color=C.text, va='bottom')
ax.text(S['cnn']['none']['median'], 2.55, 'test images as drawn', color=C.text, ha='right', fontsize=9)
ax.text(S['cnn']['shifted']['median'] + 0.01, -0.45, 'shifted one pixel', color=C.text, ha='left', fontsize=9)
ax.plot([], [], 'o', color=C.series[0], label='as drawn')
ax.plot([], [], 's', color=C.series[1], label='shifted by one pixel (mean of four directions)')
ax.legend(loc='lower left', fontsize=9, bbox_to_anchor=(0, -0.42), ncol=2)
ax.set_xlim(0.32, 1.0)
ax.set_ylim(-0.7, 2.8)
ax.set_yticks([])
ax.spines['left'].set_visible(False)
ax.set_xlabel('Test accuracy (median and IQR over 30 splits)')
out(fig, 'shift-accuracy.svg')
