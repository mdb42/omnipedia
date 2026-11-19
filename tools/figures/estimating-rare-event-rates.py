"""Figures for the library article estimating-rare-event-rates.

Reads tools/experiments/statistics/data/estimating-rare-event-rates.json (written by the experiment
script of the same name). System Python (matplotlib).
- operating-characteristic.svg: probability of passing a demonstration of p < 0.001 against the
  true rate, for the zero-failure and the one-failure plans.
- tail.svg: the upper tail of the small model's per-question probabilities, with one Gumbel-tail fit.
"""
import json
from pathlib import Path

import numpy as np

from wikifig import C, new, plt, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'statistics' / 'data' / 'estimating-rare-event-rates.json'
d = json.loads(DATA.read_text())

oc = np.array(d['oc'])
fig, ax = new(7.0, 3.8)
ax.plot(oc[:, 0], oc[:, 1], color=C.series[0])
ax.plot(oc[:, 0], oc[:, 2], color=C.series[1], linestyle='--')
ax.axvline(1.0, color=C.muted, linestyle=':', linewidth=1.2)
ax.axhline(0.05, color=C.muted, linestyle=':', linewidth=1.0)
ax.set_xlabel('true rate as a multiple of the target r')
ax.set_ylabel('probability of passing')
ax.set_xlim(0, 2); ax.set_ylim(0, 1)
ax.text(0.33, 0.62, 'zero failures allowed\n(2,995 trials)', color=C.series[0], fontsize=11)
ax.text(0.62, 0.86, 'one failure allowed (4,742 trials)', color=C.series[1], fontsize=11)
ax.text(1.03, 0.09, 'target', color=C.muted, fontsize=11)
save(fig, 'estimating-rare-event-rates', 'operating-characteristic.svg')

if 'tail' in d:
    t = d['tail']
    fig, ax = new(7.0, 4.0)
    s = np.array(t['scores_sorted_desc'])
    k = np.arange(1, len(s) + 1)
    ax.plot(s, np.log10(k / len(s)), '.', color=C.series[0], markersize=3)
    ev = np.array(t['eval_top'])
    kk = np.arange(1, len(ev) + 1)
    ax.plot(ev, np.log10(kk / t['m']), 'o', color=C.series[1], markersize=5)
    xs = np.linspace(min(ev.min(), s[:200].min()), s.max() + 0.3, 50)
    ax.plot(xs, (t['a'] * xs + t['b']) / np.log(10), color=C.series[1], linestyle='--')
    ax.set_xlabel('elicitation score  -ln(-ln p)')
    ax.set_ylabel('log10 share of prompts with a higher score')
    ax.text(0.45, 0.70, t['label_all'], transform=ax.transAxes, color=C.series[0], fontsize=11)
    ax.text(0.45, 0.80, f'10 highest of {t["m"]} evaluation prompts\nand the fitted line', transform=ax.transAxes,
            color=C.series[1], fontsize=11)
    save(fig, 'estimating-rare-event-rates', 'tail.svg')
