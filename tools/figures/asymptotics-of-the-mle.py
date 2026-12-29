"""Figure for the library article asymptotics-of-the-mle.

roots-and-normality.svg: left, the Cauchy log-likelihood of the five observations of the
article's Problem 4, with its three stationary points; right, histograms of sqrt(n) times the
likelihood root over the 2,000 samples of seed 0 at n = 5 and n = 320 (the samples of
tools/experiments/statistics/asymptotics_core.py), with the normal density of variance 2.

Run with the system Python (matplotlib): python tools/figures/asymptotics-of-the-mle.py
"""
import math
import sys
from pathlib import Path

import numpy as np

from wikifig import C, new, save

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'statistics'))
import asymptotics_core as ac  # noqa: E402

SLUG = 'asymptotics-of-the-mle'

fig, (ax, bx) = new(width=7.6, height=3.6, ncols=2)
xs = np.array([-0.5, 0.0, 0.4, 7.5, 8.0])
grid = np.linspace(-3, 11, 1401)
ll = ac.loglik(grid, np.tile(xs, (len(grid), 1))) - 5 * math.log(math.pi)
ax.plot(grid, ll, color=C.series[0])
roots = ac.real_roots(xs)
for t, marker, label, dy in zip(roots, ('o', 'x', 'o'), ('maximum', 'minimum', 'local\nmaximum'), (0.5, -1.3, 0.5)):
    v = float(ac.loglik(np.array([t]), xs[None, :])[0]) - 5 * math.log(math.pi)
    ax.plot([t], [v], marker, color=C.series[1], markersize=7)
    ax.annotate(label, (t, v + dy), ha='center', color=C.text, fontsize=11)
ax.plot(xs, np.full(len(xs), -25.6), '|', color=C.text, markersize=12)
ax.set_ylim(-26, -12)
ax.set_xlabel('location θ')
ax.set_ylabel('log-likelihood')
ax.set_title('Five observations, three roots')

bins = np.linspace(-6, 6, 49)
for i, n, kw in ((0, 5, {'histtype': 'step', 'color': C.series[1], 'linewidth': 1.6}),
                 (3, 320, {'histtype': 'stepfilled', 'color': C.series[0], 'alpha': 0.55})):
    th, _ = ac.local_root(ac.samples(i, 0, n))
    z = math.sqrt(n) * th
    # weights so that the area is the share of samples inside the plotted range; at n = 5, 49 of the 2,000 lie
    # outside it (the heavy tails the figure shows; the caption states it), at n = 320 none
    bx.hist(z, bins=bins, weights=np.full(len(z), 1 / (len(z) * (bins[1] - bins[0]))), dropped=49 if n == 5 else 0,
            **kw)
t = np.linspace(-6, 6, 601)
bx.plot(t, np.exp(-t * t / 4) / math.sqrt(4 * math.pi), color=C.text, linewidth=1.4)
bx.annotate('n = 5', (3.3, 0.045), color=C.series[1], fontsize=11)
bx.annotate('n = 320', (2.3, 0.17), color=C.series[0], fontsize=11)
bx.annotate('normal,\nvariance 2', (-5.9, 0.13), color=C.text, fontsize=11)
bx.set_xlabel('√n × (estimate − true value)')
bx.set_ylabel('density')
bx.set_title('Distribution of the root')
fig.tight_layout()
save(fig, SLUG, 'roots-and-normality.svg')
