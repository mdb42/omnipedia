"""Figure for the library article concentration-inequalities. Reads
tools/experiments/statistics/data/concentration-inequalities.json (written by
tools/experiments/statistics/concentration-inequalities.py). Run with the system Python (matplotlib)."""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, save

ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT / 'tools' / 'experiments' / 'statistics' / 'data' / 'concentration-inequalities.json').read_text())
K = D['curve']
n = np.array(K['n'])

fig, ax = new(7.2, 4.2)
ax.semilogy(n, K['hoeff'], color=C.series[1], lw=2)
ax.semilogy(n, K['bern'], color=C.series[3], lw=2)
ax.semilogy(n, K['kl'], color=C.series[4], lw=2)
ax.semilogy(n, K['clt'], color=C.series[2], lw=1.6, ls='--')
ax.semilogy(n, np.maximum(K['exact'], 1e-12), color=C.series[0], lw=1.0)
ax.axhline(0.05, color=C.muted, lw=0.9, ls=':')
ax.text(5150, 0.062, '0.05', color=C.muted, fontsize=10)


def label(arr, x, txt, col, dy=1.0):
    k = int(np.argmin(np.abs(n - x)))
    ax.text(x, arr[k] * dy, txt, color=col, fontsize=10)


label(K['hoeff'], 3300, 'Hoeffding', C.series[1], 1.35)
label(K['bern'], 2600, 'Bernstein', C.series[3], 1.4)
label(K['kl'], 3000, 'Kullback–Leibler', C.series[4], 0.25)
ax.text(1500, 3e-7, 'normal approximation (dashed)', color=C.series[2], fontsize=10)
ax.text(150, 2e-4, 'exact binomial', color=C.series[0], fontsize=10)
ax.set_xlim(0, 6000)
ax.set_ylim(1e-7, 3)
ax.set_xlabel('test-set size $n$')
ax.set_ylabel('$P(|\\bar X_n - p| \\geq 0.02)$')
ax.set_title('Tail bounds for the test error of the 6.7% rule ($p$ = 0.0839)')
fig.tight_layout()
save(fig, 'concentration-inequalities', 'tail-bounds.svg')
