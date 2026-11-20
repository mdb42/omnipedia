"""Figure for the library article `pac-learning` (statistics / Statistical Learning Theory).

System Python (NumPy, matplotlib). Run from the repository root, after
tools/experiments/statistics/pac-learning.py has written data/pac-learning.json:

    python tools/figures/pac-learning.py

bounds.svg: left, the realizable case (labels made by the ADA rule): the bound ln(|H|/delta)/m, the
one-threshold bound ln(1/delta)/m, and the exact 95th percentile and mean of the ERM's risk. Right, the
agnostic case (diagnosed diabetes): the uniform deviation bound sqrt(ln(2|H|/delta)/(2m)) against the
largest deviation over the class in 30 samples (median, interquartile range and maximum).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import C, new, save  # noqa: E402

DATA = HERE.parent / 'experiments' / 'statistics' / 'data' / 'pac-learning.json'
R = json.loads(DATA.read_text(encoding='utf-8'))

fig, (a1, a2) = new(width=7.4, height=3.8, ncols=2)
cur = R['real_curve']
m = [r['m'] for r in cur]
a1.plot(m, [r['eps_H'] for r in cur], color=C.series[0], linewidth=1.8)
a1.plot(m, [r['eps_1'] for r in cur], color=C.series[2], linewidth=1.6, linestyle='--')
a1.plot(m, [r['q95'] for r in cur], color=C.series[1], linewidth=1.8, drawstyle='steps-post')
a1.plot(m, [r['mean'] for r in cur], color=C.series[3], linewidth=1.4, linestyle=':')
a1.set_xscale('log')
a1.set_ylim(0, 0.3)
a1.set_xlabel('training sample size m')
a1.set_ylabel('risk of the ERM threshold')
a1.set_title('realizable: ADA rule labels')
a1.text(13, 0.27, 'bound ln(|H|/δ)/m', color=C.series[0], fontsize=10)
a1.text(25, 0.155, 'one threshold\nln(1/δ)/m', color=C.series[2], fontsize=10)
a1.text(70, 0.045, 'exact 95th\npercentile', color=C.series[1], fontsize=10)
a1.text(230, 0.022, 'exact mean', color=C.series[3], fontsize=10)

ag = R['agnostic']
m2 = [r['m'] for r in ag]
a2.fill_between(m2, [r['sup_q1'] for r in ag], [r['sup_q3'] for r in ag], color=C.series[1], alpha=0.3,
                linewidth=0)
a2.plot(m2, [r['sup_med'] for r in ag], color=C.series[1], linewidth=1.8, marker='o', markersize=3)
a2.plot(m2, [r['sup_max'] for r in ag], color=C.series[1], linewidth=1.0, linestyle=':')
a2.plot(m2, [r['eps_uc'] for r in ag], color=C.series[0], linewidth=1.8)
a2.set_xscale('log')
a2.set_yscale('log')
a2.set_xlabel('training sample size m')
a2.set_ylabel('largest |L_S(h) − L_D(h)| over H')
a2.set_title('agnostic: diagnosed diabetes')
a2.text(1500, 0.075, 'bound (δ = 0.05)', color=C.series[0], fontsize=10)
a2.text(110, 0.0125, 'median and\nIQR of 30', color=C.series[1], fontsize=10)
a2.text(2300, 0.026, 'largest of 30', color=C.series[1], fontsize=10)
fig.tight_layout()
save(fig, 'pac-learning', 'bounds.svg')
