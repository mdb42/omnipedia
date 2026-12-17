"""Figures for the library article compressing-retrieved-context.

accuracy-by-rate.svg: the reader's accuracy against the share of context tokens kept, for each compressor, with the
random baselines as medians and quartiles over their seeds (30 at rates 0.1 and 0.05, 5 at 0.25 and 0.5), and closed-book, full-context and oracle
accuracy as reference lines.
survival-by-rate.svg: the share of questions whose answer string survives compression, for the same compressors.
budget.svg: median wall-clock seconds per question at batch size 1, compressor and reader stacked, for reading the full
context and for each compressor at a rate of 0.1 (abstractive at its own length).

Reads tools/experiments/long-context/data/compressing-retrieved-context/summary.json, written by
tools/experiments/long-context/compressing-retrieved-context.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

from wikifig import C, new, save

SLUG = 'compressing-retrieved-context'
DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'long-context' / 'data' / SLUG / 'summary.json'
s = json.loads(DATA.read_text(encoding='utf-8'))
ratios = s['ratios']
xs = sorted(ratios)

LINES = [  # key, label, colour slot, marker
    ('extractive', 'sentences (cross-encoder)', 0, 'o'),
    ('pmi', 'tokens (question-aware)', 2, 's'),
    ('surprisal', 'tokens (surprisal, one pass)', 1, '^'),
    ('iterative', 'tokens (surprisal, iterative)', 3, 'v'),
]
RANDS = [('random-sentences', 'random sentences', 6), ('random-tokens', 'random tokens', 4)]


def ref_lines(ax, keys):
    for key, label, dy in keys:
        y = s['base'][key]
        ax.axhline(y, color=C.muted, linewidth=1.0, linestyle=':')
        ax.text(0.0065, y + dy, label, color=C.muted, fontsize=9, va='bottom' if dy >= 0 else 'top')


# ---- accuracy by rate
fig, ax = new(9.6, 4.6)
for key, label, slot, mk in LINES:
    ys = [s['det'][f'{key}@{r}']['acc'] for r in xs]
    ax.plot(xs, ys, color=C.series[slot], marker=mk, label=label)
for key, label, slot in RANDS:
    med = [s['rand'][f'{key}@{r}']['acc_med'] for r in xs]
    lo = [s['rand'][f'{key}@{r}']['acc_q25'] for r in xs]
    hi = [s['rand'][f'{key}@{r}']['acc_q75'] for r in xs]
    ax.plot(xs, med, color=C.series[slot], linestyle='--', linewidth=1.5, label=label + ' (median and quartiles)')
    ax.fill_between(xs, lo, hi, color=C.series[slot], alpha=0.25, linewidth=0)
ab = s['abstractive_share']
ax.plot([ab], [s['base']['abstractive']], marker='D', color=C.series[5], linestyle='none')
ax.annotate('abstractive summary', (ab, s['base']['abstractive']), xytext=(6, -12), textcoords='offset points',
            color=C.series[5], fontsize=9)
ref_lines(ax, [('full', 'all 20 passages', 0.004), ('closedbook', 'closed-book', -0.004),
               ('oracle', 'answering passage alone', 0.004)])
ax.set_xscale('log')
ax.set_xticks(xs)
ax.set_xticklabels([f'{r:g}' for r in xs])
ax.minorticks_off()
ax.set_xlim(0.006, 0.7)
ax.set_ylim(0, 0.9)
ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1.0), fontsize=9, frameon=False)
ax.set_xlabel('share of context tokens kept, $\\rho$ (log scale)')
ax.set_ylabel('share answered correctly')
save(fig, SLUG, 'accuracy-by-rate.svg')

# ---- survival by rate
fig, ax = new(9.6, 4.0)
for key, label, slot, mk in LINES:
    ys = [s['det'][f'{key}@{r}']['surv'] for r in xs]
    ax.plot(xs, ys, color=C.series[slot], marker=mk, label=label)
for key, label, slot in RANDS:
    med = [s['rand'][f'{key}@{r}']['surv_med'] for r in xs]
    ax.plot(xs, med, color=C.series[slot], linestyle='--', linewidth=1.5, label=label + ' (median)')
ax.set_xscale('log')
ax.set_xticks(xs)
ax.set_xticklabels([f'{r:g}' for r in xs])
ax.minorticks_off()
ax.set_xlim(0.04, 0.7)
ax.set_ylim(0, 1.02)
ax.legend(loc='upper left', bbox_to_anchor=(1.01, 1.0), fontsize=9, frameon=False)
ax.set_xlabel('share of context tokens kept, $\\rho$ (log scale)')
ax.set_ylabel('answer string survives')
save(fig, SLUG, 'survival-by-rate.svg')

# ---- budget
if 'budget' not in s:
    raise SystemExit('no timing in summary.json yet')
b = s['budget']
fig, ax = new(7.4, 3.6)
names = [x['label'] for x in b]
comp = [x['compress'] for x in b]
read = [x['read'] for x in b]
ys = list(range(len(b)))[::-1]
ax.barh(ys, comp, color=C.series[1], height=0.6)
ax.barh(ys, read, left=comp, color=C.series[0], height=0.6)
for y, c, r in zip(ys, comp, read):
    ax.text(c + r + 0.01, y, f'{c + r:.2f} s', va='center', fontsize=9, color=C.text)
ax.set_yticks(ys)
ax.set_yticklabels(names)
ax.grid(axis='y', visible=False)
ax.set_xlabel('median seconds per question (batch size 1)')
ax.set_xlim(0, 3.0)
ax.text(0.98, 0.84, 'compressing', color=C.series[1], fontsize=9, ha='right', transform=ax.transAxes)
ax.text(0.98, 0.94, 'reading', color=C.series[0], fontsize=9, ha='right', transform=ax.transAxes)
save(fig, SLUG, 'budget.svg')
