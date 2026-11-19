"""Figure for the library article calibration-and-proper-scoring-rules.

Reads tools/experiments/statistics/data/calibration-and-proper-scoring-rules.json (written by the
experiment script of the same name). Reliability diagrams for three HELM Classic models and for
Qwen2.5-0.5B before and after temperature scaling, and the expected ECE of a calibrated model
against the number of questions. System Python (matplotlib).
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, plt, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data' / 'calibration-and-proper-scoring-rules.json'
d = json.loads(DATA.read_text())

fig, axes = plt.subplots(2, 3, figsize=(9.6, 6.6))
panels = [('helm_davinci', 'davinci (HELM)', C.series[0]),
          ('helm_text-davinci-002', 'text-davinci-002 (HELM)', C.series[1]),
          ('helm_text-davinci-003', 'text-davinci-003 (HELM)', C.series[4]),
          ('qwen_before', 'Qwen2.5-0.5B, T = 1', C.series[2]),
          ('qwen_after', f'Qwen2.5-0.5B, T = {d["qwen"]["T"]:.3f}', C.series[5])]
for ax, (key, title, col) in zip(axes.flat, panels):
    pts = np.array(d[key])
    ax.plot([0, 1], [0, 1], color=C.muted, linestyle=':', linewidth=1.2)
    size = 600 * pts[:, 2] / pts[:, 2].sum()
    ax.scatter(pts[:, 0], pts[:, 1], s=np.maximum(size, 8), color=col, alpha=0.85, edgecolors='none')
    ax.plot(pts[:, 0], pts[:, 1], color=col, linewidth=1.0, alpha=0.6)
    ax.set_xlim(0, 1); ax.set_ylim(0, 1)
    ax.set_title(title, fontsize=11)
    ax.set_aspect('equal')
    ax.set_xticks([0, 0.5, 1]); ax.set_yticks([0, 0.5, 1])
for ax in axes[:, 0]:
    ax.set_ylabel('share correct')
for ax in axes[1, :2]:
    ax.set_xlabel('confidence')
axes[0, 0].text(0.55, 0.12, 'diagonal:\ncalibrated', color=C.muted, fontsize=11)

ax = axes[1, 2]
rows = d['bias']
for nm, col, mk in (('davinci', C.series[0], 'o'), ('text-davinci-003', C.series[4], 's')):
    r = np.array([(n, m, lo, hi) for name, n, m, lo, hi in rows if name == nm], float)
    ax.plot(r[:, 0], r[:, 1], marker=mk, color=col, markersize=5)
    ax.text(r[1, 0] * 1.3, r[1, 1] * (1.35 if nm == "davinci" else 0.6), nm, color=col, fontsize=11, ha="left")
ax.set_xscale('log'); ax.set_yscale('log')
ax.set_xlabel('questions (n)')
ax.set_title('ECE of a calibrated model', fontsize=11)
ax.set_ylim(0.004, 0.2)
ax.set_xticks([100, 1000, 10000]); ax.set_xticklabels(['100', '1,000', '10,000'])
ax.set_yticks([0.01, 0.03, 0.1]); ax.set_yticklabels(['0.01', '0.03', '0.1'])
fig.tight_layout()
save(fig, 'calibration-and-proper-scoring-rules', 'reliability.svg')
