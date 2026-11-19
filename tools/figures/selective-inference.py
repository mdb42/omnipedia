"""Figures for /library/selective-inference.

forking-paths.svg: share of null NHANES studies with at least one path at p <= 0.05, as the analyst's choices
  are added (1, 3, 15, 30, 60 paths), median and interquartile range over 30 seeds, with 1 - 0.95^k for k
  independent tests.
winner-coverage.svg: coverage of the naive, Bonferroni and selective 95% intervals for the winner's accuracy,
  by the model that won (30,000 benchmarks of 200 HELM MMLU questions).

Run with the system python:  python tools/figures/selective-inference.py
Reads tools/experiments/statistics/data/selective-inference.json, written by
tools/experiments/statistics/selective-inference.py.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'selective-inference'
PNG = os.environ.get('WIKIFIG_PNG')
d = json.loads((HERE.parent / 'experiments' / 'statistics' / 'data' / f'{SLUG}.json').read_text(encoding='utf-8'))

# ---- forking paths
lv = d['garden']['levels']
names = list(lv)
ks = [1, 3, 15, 30, 60]
labels = ['1\npre-\nspecified', '3\noutcome', '15\n+ subgroup', '30\n+ outliers', '60\n+ log scale']
med = [lv[n][0] for n in names]
lo = [lv[n][0] - lv[n][1] for n in names]
hi = [lv[n][2] - lv[n][0] for n in names]
fig, ax = new(7.2, 4.2)
x = list(range(5))
ax.bar(x, med, color=C.series[0], width=0.6)
ax.errorbar(x, med, yerr=[lo, hi], fmt='none', ecolor=C.text, capsize=4, lw=1.2)
ax.plot(x, [1 - 0.95 ** k for k in ks], color=C.text, ls=':', marker='o', ms=4, lw=1.4)
ax.text(3.05, 0.93, 'if the paths were independent', color=C.text, fontsize=11, ha='right', va='center')
for xi, m in zip(x, med):
    ax.text(xi, m + 0.03, f'{m:.3f}', ha='center', va='bottom', color=C.text, fontsize=11)
ax.axhline(0.05, color=C.series[1], lw=1.2, ls='--')
ax.text(4.45, 0.065, '0.05', color=C.series[1], fontsize=11, ha='right', va='bottom')
ax.set_xticks(x)
ax.set_xticklabels(labels, fontsize=10.5)
ax.set_ylim(0, 1.02)
ax.set_ylabel('null studies with some p <= 0.05')
ax.set_xlabel('analysis paths open to the analyst')
if PNG:
    fig.savefig(Path(PNG) / 'forking-paths.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'forking-paths.svg')

# ---- coverage by winner
h = d['helm']['n200']
models = ['Llama 3\n(70B)', 'text-\nunicorn', 'Qwen1.5\n(72B)', 'Mixtral\n(8x22B)', 'Claude 3\nSonnet', 'Yi\n(34B)']
fig, ax = new(7.2, 4.2)
x = list(range(6))
for key, lab, col, mk in (('naive', 'naive', C.series[1], 's'), ('bonf', 'Bonferroni', C.series[3], '^'),
                          ('sel', 'selective', C.series[0], 'o')):
    y = [v[1] for v in h[key + '_by_winner']]
    ax.plot(x, y, color=col, marker=mk, lw=1.6)
    ax.text(5.15, y[-1], lab, color=col, fontsize=11, va='center')
ax.axhline(0.95, color=C.text, ls=':', lw=1.2)
ax.text(-0.3, 0.953, '95%', color=C.text, fontsize=11, va='bottom')
ax.set_xticks(x)
ax.set_xticklabels(models, fontsize=10.5)
ax.set_xlim(-0.4, 6.1)
ax.set_ylim(0.75, 1.0)
ax.set_ylabel('coverage of the winner\'s accuracy')
ax.set_xlabel('the model that won (strongest to weakest)')
if PNG:
    fig.savefig(Path(PNG) / 'winner-coverage.png', dpi=110, facecolor=C.bg, bbox_inches='tight')
save(fig, SLUG, 'winner-coverage.svg')
