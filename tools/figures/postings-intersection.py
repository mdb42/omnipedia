"""Figure for the postings-intersection article: comparisons needed to intersect a list of
100 docIDs with lists of 100 to 1,000,000 docIDs, by linear merge, binary search and galloping.
Data from tools/experiments/boolean/postings_intersection.py (30 seeds, median and IQR band).

Run: python tools/figures/postings-intersection.py [png_dir]
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'experiments' / 'boolean'))
from wikifig import plt, C, new, save  # noqa: E402
from postings_intersection import experiment  # noqa: E402

res = experiment()
ys = np.array(sorted(res))
fig, ax = new(7, 4.2)
styles = [('merge', 'Linear merge', C.series[0], 'o', '-'),
          ('binary', 'Binary search', C.series[1], 's', '--'),
          ('gallop', 'Galloping search', C.series[2], '^', '-.')]
for key, label, col, mk, ls in styles:
    lo = np.array([res[y][key][0] for y in ys])
    med = np.array([res[y][key][1] for y in ys])
    hi = np.array([res[y][key][2] for y in ys])
    ax.fill_between(ys, lo, hi, color=col, alpha=0.25, linewidth=0)
    ax.plot(ys, med, color=col, marker=mk, linestyle=ls, label=label)
ax.set_xscale('log')
ax.set_yscale('log')
ax.set_xlabel('Length of the longer list, y (shorter list: x = 100)')
ax.set_ylabel('DocID comparisons')
ax.text(1.3e6, res[1_000_000]['merge'][1], 'Linear merge', color=C.series[0], va='center', fontsize=11)
ax.text(1.3e6, res[1_000_000]['binary'][1] * 0.8, 'Binary\nsearch', color=C.series[1], va='center', fontsize=11)
ax.text(1.3e6, res[1_000_000]['gallop'][1] * 1.35, 'Galloping', color=C.series[2], va='center', fontsize=11)
ax.set_xlim(70, 1e7)
ax.grid(True, which='major')
ax.minorticks_off()
fig.tight_layout()
if len(sys.argv) > 1:
    fig.savefig(Path(sys.argv[1]) / 'postings-intersection.png', dpi=110, facecolor=C.bg)
save(fig, 'postings-intersection', 'merge-vs-search.svg')
