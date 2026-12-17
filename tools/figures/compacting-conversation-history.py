"""Figures for the library article compacting-conversation-history.

Reads tools/experiments/long-context/data/compacting-conversation-history/summary.json, written by
tools/experiments/long-context/compacting-conversation-history.py. Run with the system Python (matplotlib):

    python tools/figures/compacting-conversation-history.py
"""
import json
import math
from pathlib import Path

from wikifig import C, new, save

SLUG = 'compacting-conversation-history'
ROOT = Path(__file__).resolve().parents[2]
SUM = json.loads((ROOT / 'tools' / 'experiments' / 'long-context' / 'data' / SLUG / 'summary.json')
                 .read_text(encoding='utf-8'))
MODELS = [('q4', 'Qwen3-4B'), ('q15', 'Qwen2.5-1.5B')]
LABEL = {'full': 'full conversation', 'truncation': 'truncation', 'recursive-facts': 'summary only',
         'recent-facts': 'summary + recent', 'recursive-generic': 'summary only', 'recent-generic': 'summary + recent'}


def presence_by_distance():
    """Share of facts whose current value is in the final memory, by distance from the end."""
    fig, axes = new(width=7.6, height=6.4, nrows=2, ncols=2, sharex=True, sharey=True)
    styles = [('full', C.series[6], ':', 'o'), ('truncation', C.series[1], '-', 's'),
              ('recursive', C.series[0], '-', 'o'), ('recent', C.series[2], '--', '^')]
    for row, (mk, mname) in enumerate(MODELS):
        qa = SUM['models'][mk]['qa']
        for col, prompt in enumerate(['generic', 'facts']):
            ax = axes[row][col]
            for meth, color, ls, mkr in styles:
                key = meth if meth in ('full', 'truncation') else meth + '-' + prompt
                bins = qa[key]['by_distance']
                xs = sorted(int(b) for b in bins)
                ys = [bins[str(b)][1] / bins[str(b)][2] for b in xs]
                ax.plot([(b + 0.5) * 1.024 for b in xs], ys, color=color, ls=ls, marker=mkr, ms=4,
                        label=LABEL[key])
            ax.set_ylim(-0.03, 1.03)
            ax.set_title('%s, %s prompt' % (mname, prompt), fontsize=11)
            if col == 0:
                ax.set_ylabel('share of facts in memory')
            if row == 1:
                ax.set_xlabel('tokens after the fact (thousands)')
    axes[0][0].legend(loc='center right', fontsize=9)
    fig.tight_layout()
    save(fig, SLUG, 'retention-by-distance.svg')


def retention_by_pass():
    """Observed retention at each pass, pooled over the 30 conversations (current values)."""
    fig, axes = new(width=7.6, height=3.6, nrows=1, ncols=2, sharey=True)
    for ax, (mk, mname) in zip(axes, MODELS):
        fits = SUM['models'][mk]['fits']
        for i, (meth, lab) in enumerate([('recursive-facts', 'summary only, facts prompt'),
                                         ('recent-facts', 'summary + recent, facts prompt'),
                                         ('recursive-generic', 'summary only, generic prompt')]):
            haz = fits[meth]['new']['hazard']
            js = sorted(int(j) for j in haz if haz[j][1] >= 5)
            ys = [haz[str(j)][0] / haz[str(j)][1] for j in js]
            ax.plot(js, ys, color=C.series[[0, 2, 3][i]], marker='o', ms=4, ls=['-', '--', ':'][i], label=lab)
        ax.set_title(mname, fontsize=11)
        ax.set_xlabel('pass (1 = first summarized)')
        ax.set_xticks(range(1, 10))
        ax.set_ylim(-0.03, 1.03)
    axes[0].set_ylabel('share kept, of those present before')
    axes[0].legend(loc='lower right', fontsize=9)
    fig.tight_layout()
    save(fig, SLUG, 'retention-by-pass.svg')


def answers():
    """Median share of questions answered correctly per conversation, with the interquartile range."""
    meths = ['full', 'truncation', 'recursive-generic', 'recent-generic', 'recursive-facts', 'recent-facts']
    names = ['full', 'truncation', 'summary only\n(generic)', 'summary + recent\n(generic)',
             'summary only\n(facts)', 'summary + recent\n(facts)']
    fig, ax = new(width=7.6, height=3.9)
    for i, (mk, mname) in enumerate(MODELS):
        qa = SUM['models'][mk]['qa']
        xs = [j + (i - 0.5) * 0.28 for j in range(len(meths))]
        med = [qa[m]['all']['correct'][0] for m in meths]
        lo = [qa[m]['all']['correct'][0] - qa[m]['all']['correct'][1] for m in meths]
        hi = [qa[m]['all']['correct'][2] - qa[m]['all']['correct'][0] for m in meths]
        ax.errorbar(xs, med, yerr=[lo, hi], fmt=['o', 's'][i], color=C.series[[0, 1][i]], capsize=3, label=mname)
    ax.set_xticks(range(len(meths)))
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylabel('share of 16 questions correct')
    ax.set_ylim(-0.03, 1.03)
    ax.legend(loc='upper right', fontsize=9)
    fig.tight_layout()
    save(fig, SLUG, 'answers-by-policy.svg')


if __name__ == '__main__':
    presence_by_distance()
    retention_by_pass()
    answers()
