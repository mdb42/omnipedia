"""Figure for the library article assembling-the-context.

accuracy-by-position.svg: accuracy (Liu et al.'s substring rule) by the position of the answering passage among 20,
for Claude Opus 5.5 (150 questions) and Claude Haiku 5.5 (300), with each model's closed-book and oracle accuracy
as dotted horizontal lines.

Reads tools/experiments/rag/data/assembling-the-context.json, written by
tools/experiments/rag/assembling-the-context.py. Run with the system Python (matplotlib).
"""
import json
from pathlib import Path

from wikifig import C, new, save

DATA = Path(__file__).resolve().parents[1] / 'experiments' / 'rag' / 'data' / 'assembling-the-context.json'
r = json.loads(DATA.read_text(encoding='utf-8'))
pos = [1, 5, 10, 15, 20]
conds = ['gold00', 'gold04', 'gold09', 'gold14', 'gold19']
fig, ax = new(7.0, 4.2)
for i, (tag, label) in enumerate((('opus', 'Opus 5.5'), ('haiku', 'Haiku 5.5'))):
    m = r['models'][tag]
    n = m['n']
    ys = [m['acc'][c] / n for c in conds]
    col = C.series[i]
    ax.plot(pos, ys, color=col, marker='o' if i == 0 else 's')
    ax.axhline(m['acc']['closedbook'] / n, color=col, linewidth=1.0, linestyle=':')
    ax.axhline(m['acc']['oracle'] / n, color=col, linewidth=1.0, linestyle=':')
    ax.text(20.4, ys[-1], label, color=col, fontsize=10, va='center')
    ax.text(0.6, m['acc']['closedbook'] / n - 0.006, f'{label} closed-book', color=col, fontsize=9, va='top')
    ax.text(0.6, m['acc']['oracle'] / n + (0.006 if i == 1 else -0.006), f'{label} oracle',
            color=col, fontsize=9, va='bottom' if i == 1 else 'top')
ax.set_xticks(pos)
ax.set_xlim(0.5, 23.5)
ax.set_ylim(0.5, 0.93)
ax.set_xlabel('position of the answering passage among 20')
ax.set_ylabel('share answered correctly')
save(fig, 'assembling-the-context', 'accuracy-by-position.svg')
