"""Figure for /library/implementing-evaluation-measures: how tie-breaking changes per-query AP.

Run with the system python:  python tools/figures/implementing-evaluation-measures.py
Reads tools/experiments/eval_measures/cranfield_measures.json (run cranfield_measures.py there
first). A PNG copy goes to $WIKIFIG_PNG if set.
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from wikifig import plt, C, new, save  # noqa: E402

SLUG = 'implementing-evaluation-measures'
PNG = os.environ.get('WIKIFIG_PNG')
EXP = HERE.parent / 'experiments' / 'eval_measures'


def out(fig, name):
    if PNG:
        fig.savefig(Path(PNG) / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def ties():
    d = json.loads((EXP / 'cranfield_measures.json').read_text())
    fig, axes = new(width=7.4, height=3.9, ncols=2)
    for ax, m in zip(axes, ('BIM', 'BM25')):
        per = d[m]['ties_per_query']
        xs = [v[0] for v in per.values()]   # ascending numeric docno
        ys = [v[2] for v in per.values()]   # trec_eval: descending docno as strings
        same = [(x, y) for x, y in zip(xs, ys) if abs(x - y) < 1e-12]
        diff = [(x, y) for x, y in zip(xs, ys) if abs(x - y) >= 1e-12]
        ax.plot([0, 1], [0, 1], color=C.muted, lw=0.8, ls=':')
        if same:
            ax.plot(*zip(*same), 'o', color=C.series[0], ms=4, alpha=0.6, mfc='none')
        if diff:
            ax.plot(*zip(*diff), '^', color=C.series[1], ms=5, alpha=0.9)
        ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_aspect('equal')
        ax.set_xlabel('AP, ties broken by ascending docno')
        ax.set_ylabel('AP, trec_eval tie-break')
        ax.set_title(f'{m}: {len(diff)} of {len(xs)} queries change')
        t = d[m]['ties']
        ax.text(0.04, 0.96, f"MAP {t['numeric']:.4f}\nvs {t['desc']:.4f}", va='top', fontsize=10, color=C.text)
    fig.tight_layout(w_pad=2.0)
    out(fig, 'tie-breaking-cranfield.svg')


if __name__ == '__main__':
    ties()
