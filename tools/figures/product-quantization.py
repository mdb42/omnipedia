"""Figure for the library article product-quantization.

Run with the system python:  python tools/figures/product-quantization.py [png_dir]
Data: tools/experiments/vectors/data/product-quantization.json, block 'extra' (written by
tools/experiments/vectors/product-quantization.py --part extra): the query word "neighborhood", the
product quantizer of seed 0 on the 399,000 GloVe vectors (M = 10, k* = 256), true Euclidean distance and
asymmetric estimate for 4,000 base vectors drawn at random, the ten true neighbors and the ten best by
estimate.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'product-quantization'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROOT = Path(__file__).resolve().parents[2]
F = json.load(open(ROOT / 'tools' / 'experiments' / 'vectors' / 'data' / f'{SLUG}.json'))['extra']['figure']

samp = np.array(F['sample'])
truth = np.array(F['truth'])
best = np.array(F['best'])
rms = F['rms_error']

fig, ax = new(6.4, 5.2)
lo, hi = 0.45, 1.8
allpts = np.vstack([samp, truth, best])
assert lo < allpts.min() and allpts.max() < hi, 'a point would be clipped'     # every point is drawn
ax.plot([lo, hi], [lo, hi], color=C.text, lw=1.2)
for sign in (-1, 1):
    ax.plot([lo, hi], [lo + sign * rms, hi + sign * rms], color=C.muted, lw=1, ls=':')
ax.scatter(samp[:, 0], samp[:, 1], s=4, color=C.series[0], alpha=0.5, linewidths=0, label='4,000 base vectors')
ax.scatter(best[:, 0], best[:, 1], s=46, marker='x', color=C.series[3], linewidths=1.6, label='ten best by estimate')
ax.scatter(truth[:, 0], truth[:, 1], s=46, marker='o', facecolors='none', edgecolors=C.series[1], linewidths=1.6,
           label='ten true neighbors')
ax.text(0.74, 1.33, 'diagonal + 0.575', color=C.muted, fontsize=10, ha='center', va='bottom', rotation=45)
ax.text(1.40, 0.805, 'diagonal − 0.575', color=C.muted, fontsize=10, ha='center', va='top', rotation=45)
ax.set_xlim(lo, hi)
ax.set_ylim(lo, hi)
ax.set_aspect('equal')
ax.set_xlabel('True distance to the query "neighborhood"')
ax.set_ylabel('Asymmetric estimate from the 10-byte code')
ax.legend(loc='upper center', bbox_to_anchor=(0.5, -0.13), fontsize=10, ncol=3)
if PNG:
    PNG.mkdir(parents=True, exist_ok=True)
    fig.savefig(PNG / 'estimate-against-distance.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'estimate-against-distance.svg')
