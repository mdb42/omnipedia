"""Figure for the library article deciding-whether-to-retrieve.

frontiers.svg (ranking curves): for each model (Qwen2.5-0.5B, Qwen2.5-1.5B) on the 1,000 PopQA questions, accuracy against
the share of questions that receive the retrieved passage, for gates that retrieve first where the closed-book
answer's smallest token probability is lowest, where the question's MaxIDF is highest, and where the entity is
least popular; the oracle (retrieve exactly the questions retrieval fixes); and the random gate (the
straight line from never to always retrieving). Ties in a score are broken at random in expectation.

Reads the results through tools/experiments/queries-and-conversations/deciding-whether-to-retrieve.py
(standard library only). Run with the system Python.
"""
import importlib.util
from pathlib import Path

from wikifig import C, new, save

EXP = Path(__file__).resolve().parents[1] / 'experiments' / 'queries-and-conversations' / 'deciding-whether-to-retrieve.py'
spec = importlib.util.spec_from_file_location('dwtr', EXP)
dwtr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dwtr)

_, runs = dwtr.load()
GATES = [('oracle', 'oracle', C.muted, '-'), ('min-token', 'smallest token probability', C.series[0], '-'),
         ('MaxIDF', 'MaxIDF', C.series[2], '-.'), ('popularity', 'popularity', C.series[1], '--')]
fig, axes = new(7.0, 4.2, ncols=2, sharey=True)
for ax, size in zip(axes, dwtr.SIZES):
    rows = runs[size]['rows']
    n = len(rows)
    ks = list(range(0, n + 1, 10))
    for g, label, col, ls in GATES:
        ys = [float(dwtr.curve_at(rows, g, k)) / n for k in ks]
        ax.plot([k / n for k in ks], ys, color=col, linestyle=ls, linewidth=1.8, label=label)
    a0 = sum(r['c0'] for r in rows) / n
    a1 = sum(r['c1'] for r in rows) / n
    ax.plot([0, 1], [a0, a1], color=C.text, linestyle=':', linewidth=1.2, label='random')
    ax.set_title(f'Qwen2.5-{size}', fontsize=11)
    ax.set_xlabel('share given the passage')
    ax.set_xlim(0, 1)
axes[0].set_ylabel('accuracy')
axes[1].legend(loc='lower right', fontsize=9.5, handlelength=2.6)
save(fig, 'deciding-whether-to-retrieve', 'frontiers.svg')
