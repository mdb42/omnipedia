"""Figure for the library article em-algorithm.

bound-and-rate.svg: left, for the Cranfield term "boundary" with the two Poisson rates held at
their fitted values, the log-likelihood of the elite fraction and the functions maximized by two
successive M steps, each shifted so that it touches the log-likelihood at the current value
(Q(pi; pi_t) - H(pi_t; pi_t)); right, the distance from the fitted parameters by iteration for
"flutter" and "boundary" with all three parameters free, from the start of twopois.py.

Run with the system Python (matplotlib): python tools/figures/em-algorithm.py
"""
import sys
from pathlib import Path

import numpy as np

from wikifig import C, new, save

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'statistics'))
import em_core as ec  # noqa: E402

SLUG = 'em-algorithm'

fig, (ax, bx) = new(width=7.6, height=3.7, ncols=2)

ks, ms = ec.load('boundari')
n = float(ms.sum())
hat, _ = ec.run(ec.start(ks, ms), ks, ms)
le, ln_ = hat[1], hat[2]
grid = np.linspace(0.08, 0.72, 321)
ll = np.array([ec.loglik(np.array([w, le, ln_]), ks, ms) for w in grid])
ax.plot(grid, ll, color=C.series[0])
w = 0.6
for step, color in ((0, C.series[1]), (1, C.series[2])):
    cur = np.array([w, le, ln_])
    h0 = ec.H(cur, cur, ks, ms)
    g = np.array([ec.Q(np.array([v, le, ln_]), cur, ks, ms) - h0 for v in grid])
    ax.plot(grid, g, color=color, linestyle='--', linewidth=1.5)
    nxt = float(np.dot(ms, ec.resp(cur, ks))) / n
    ax.plot([w], [ec.loglik(cur, ks, ms)], 'o', color=color)
    ax.plot([nxt, nxt], [-2140, ec.Q(np.array([nxt, le, ln_]), cur, ks, ms) - h0], color=color, linestyle=':', linewidth=1.2)
    ax.annotate(f'{nxt:.3f}', (nxt + (0.012 if step == 0 else -0.012), -2128), ha='left' if step == 0 else 'right',
                color=color, fontsize=11)
    w = nxt
ax.annotate('start 0.6', (0.615, ec.loglik(np.array([0.6, le, ln_]), ks, ms) - 4), ha='left', color=C.series[1], fontsize=11)
ax.annotate('log-likelihood', (0.42, -1838), color=C.series[0], fontsize=11)
ax.set_ylim(-2140, -1760)
ax.set_xlim(0.05, 0.82)
ax.set_xlabel('elite fraction π')
ax.set_ylabel('log-likelihood')
ax.set_title('Each M step climbs a lower bound')

for term, color, style, label, at in (('flutter', C.series[0], '-', 'flutter', (6.5, 1e-6)),
                                      ('boundari', C.series[1], '--', 'boundary', (23, 3e-5))):
    k_, m_ = ec.load(term)
    th = ec.start(k_, m_)
    fit, _ = ec.run(th, k_, m_)
    errs = []
    for _ in range(45):
        errs.append(float(np.linalg.norm(th - fit)))
        th = ec.em_map(th, k_, m_)
    errs = [e for e in errs if e > 1e-11]
    bx.semilogy(range(len(errs)), errs, color=color, linestyle=style, marker='.', markersize=5)
    bx.annotate(label, at, color=color, fontsize=11)
bx.set_xlabel('iteration')
bx.set_ylabel('distance from the fitted parameters')
bx.set_title('Linear convergence')
fig.tight_layout()
save(fig, SLUG, 'bound-and-rate.svg')
