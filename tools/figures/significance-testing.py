"""Figures for /library/significance-testing.

Reads tools/experiments/cranfield/data/significance.json (run significance.py there first).
Run:  python tools/figures/significance-testing.py [png_dir]
"""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from wikifig import plt, C, new, save  # noqa: E402,F401

SLUG = 'significance-testing'
PNG = Path(sys.argv[1]) if len(sys.argv) > 1 else None
DATA = json.loads((Path(__file__).resolve().parents[1] / 'experiments' / 'cranfield' / 'data'
                   / 'significance.json').read_text())


def out(fig, name):
    if PNG:
        fig.savefig(PNG / name.replace('.svg', '.png'), dpi=110, facecolor=C.bg, bbox_inches='tight')
    save(fig, SLUG, name)


def randomization_null():
    """The 1,024 equally likely mean differences under the null hypothesis, with the observed one."""
    T = DATA['toy']
    null = np.round(np.array(T['randomization']['null']), 4)
    obs = T['dbar']
    cnt = Counter(null.tolist())
    xs = sorted(cnt)
    fig, ax = new(7, 3.5)
    ext = [x for x in xs if abs(x) >= obs - 1e-9]
    mid = [x for x in xs if abs(x) < obs - 1e-9]
    ax.bar(mid, [cnt[x] for x in mid], width=0.0009, color=C.series[0])
    ax.bar(ext, [cnt[x] for x in ext], width=0.0009, color=C.series[1])
    for s in (-1, 1):
        ax.axvline(s * obs, color=C.series[1], linestyle='--', linewidth=1.2)
    ax.text(obs + 0.001, max(cnt.values()) * 0.85, 'observed\n+0.036', color=C.series[1], fontsize=11)
    ax.text(-obs - 0.001, max(cnt.values()) * 0.85, '-0.036', color=C.series[1], fontsize=11, ha='right')
    ax.text(0, max(cnt.values()) * 1.08, '14 of 1,024 assignments are at least as far from zero',
            ha='center', color=C.text, fontsize=11)
    ax.set_ylim(0, max(cnt.values()) * 1.18)
    ax.set_xlabel('mean difference B - A after flipping the sign of some topics')
    ax.set_ylabel('sign assignments')
    out(fig, 'randomization-null.svg')


def bootstrap_vs_randomization():
    """Null distributions: randomization (exact) and shifted bootstrap, ten topics.

    The bootstrap means fall on a grid of 0.001 (scores are in hundredths, ten topics), but the
    randomization means fall on a grid of 0.002 (the absolute differences sum to an even number
    of hundredths). Each is drawn as a density, probability divided by its grid spacing, so the
    two heights are comparable.
    """
    T = DATA['toy']
    null = np.round(np.array(T['randomization']['null']), 4)
    boot = np.array(T['bootstrap']['hist_seed0'])
    boot = np.round(boot - boot.mean(), 3)
    obs = T['dbar']
    cn, cb = Counter(null.tolist()), Counter(boot.tolist())
    xn, xb = sorted(cn), sorted(cb)
    yn = [cn[x] / len(null) / 0.002 for x in xn]
    yb = [cb[x] / len(boot) / 0.001 for x in xb]
    fig, ax = new(7, 3.3)
    ax.bar(xn, yn, width=0.0016, color=C.series[0])
    ax.plot(xb, yb, color=C.series[2], linewidth=2)
    for s in (-1, 1):
        ax.axvline(s * obs, color=C.series[1], linestyle='--', linewidth=1.2)
    top = max(max(yb), max(yn))
    ax.text(0.008, top * 0.97, 'shifted bootstrap', color=C.series[2], fontsize=11)
    ax.text(-0.034, top * 0.8, 'randomization (bars)', color=C.series[0], fontsize=11)
    ax.text(obs + 0.001, top * 0.7, 'observed', color=C.series[1], fontsize=11)
    ax.set_ylim(0, top * 1.08)
    ax.set_xlabel('mean difference under the null hypothesis')
    ax.set_ylabel('probability density')
    out(fig, 'bootstrap-vs-randomization.svg')


def cranfield_pairs():
    Cf = DATA['cranfield']
    pairs = np.array(Cf['ap_pairs'])
    d = np.array(Cf['diffs_sorted'])
    fig, (a1, a2) = new(7, 3.6, ncols=2, gridspec_kw={'width_ratios': [1, 1.35]})
    a1.scatter(pairs[:, 0], pairs[:, 1], s=12, color=C.series[0], alpha=0.8)
    a1.plot([0, 1], [0, 1], color=C.muted, linewidth=1, linestyle=':')
    a1.set_xlim(0, 1)
    a1.set_ylim(0, 1)
    a1.set_aspect('equal')
    a1.set_xlabel('AP without stemming')
    a1.set_ylabel('AP with stemming')
    a1.set_title('one point per query', fontsize=11, loc='left')
    x = np.arange(1, len(d) + 1)
    cols = [C.series[1] if v < 0 else C.muted if v == 0 else C.series[2] for v in d]
    a2.bar(x, d, width=1.0, color=cols)
    a2.axhline(Cf['dbar'], color=C.text, linestyle='--', linewidth=1.2)
    a2.text(8, Cf['dbar'] + 0.04, f"mean +{Cf['dbar']:.3f}", color=C.text, fontsize=11)
    a2.text(5, -0.38, f"{Cf['losses']} worse", color=C.series[1], fontsize=11)
    a2.text(150, 0.5, f"{Cf['wins']} better", color=C.series[2], fontsize=11)
    a2.set_xlim(0, len(d) + 1)
    a2.set_xticks([])
    a2.set_xlabel('queries, sorted by difference')
    a2.set_ylabel('AP difference (stemmed - not)')
    fig.tight_layout()
    out(fig, 'stemming-per-query.svg')


def topic_set_size():
    S = DATA['sizes']
    fig, (a1, a2) = new(7, 3.6, ncols=2)
    styles = [('stemming', C.series[0], 'o', '-'), ('TF-IDF vs BIM', C.series[2], 'D', '--'),
              ('stop words', C.series[1], 's', ':')]
    lab = {'stemming': 'stemming\n(+0.024)', 'TF-IDF vs BIM': 'TF-IDF vs BIM\n(+0.074)',
           'stop words': 'stop words\n(+0.001)'}
    for key, col, mk, ls in styles:
        rows = [r for r in S[key]['rows'] if r['n'] <= 100]
        n = [r['n'] for r in rows]
        a1.plot(n, [r['wrong_sign']['median'] for r in rows], color=col, marker=mk, linestyle=ls,
                markersize=5, label=key)
        a2.plot(n, [r['power']['median'] for r in rows], color=col, marker=mk, linestyle=ls,
                markersize=5)
    a1.set_xlabel('queries in the sample')
    a1.set_ylabel('chance the sample shows\nthe opposite sign')
    a1.set_ylim(0, 0.5)
    a1.legend(loc='center right', fontsize=10)
    a2.set_xlabel('queries in the sample')
    a2.set_ylabel('chance a t-test finds the\ndifference (p < 0.05)')
    a2.set_ylim(0, 1.05)
    a2.text(58, 0.72, lab['TF-IDF vs BIM'], color=C.series[2], fontsize=10)
    a2.text(62, 0.33, lab['stemming'], color=C.series[0], fontsize=10)
    a2.text(55, 0.1, lab['stop words'], color=C.series[1], fontsize=10)
    fig.tight_layout()
    out(fig, 'topic-set-size.svg')


def multiple():
    M = DATA['multiple']
    m = [r['m'] for r in M]
    fig, ax = new(7, 3.3)
    mm = np.arange(1, 51)
    ax.plot(mm, 1 - 0.95 ** mm, color=C.muted, linestyle=':', linewidth=1.5)
    ax.plot(m, [r['fwer_raw']['median'] for r in M], color=C.series[1], marker='o', linestyle='none')
    ax.plot(m, [r['fwer_bonf']['median'] for r in M], color=C.series[0], marker='D', linestyle='-')
    ax.text(21, 0.52, 'each test at 0.05', color=C.series[1], fontsize=11)
    ax.text(32, 0.66, '$1 - 0.95^m$', color=C.muted, fontsize=11)
    ax.text(30, 0.1, 'Bonferroni: each test at 0.05 / m', color=C.series[0], fontsize=11)
    ax.set_ylim(0, 1)
    ax.set_xlabel('number of variants m, none truly different from the baseline')
    ax.set_ylabel('chance of at least one\n"significant" result')
    out(fig, 'multiple-comparisons.svg')


if __name__ == '__main__':
    randomization_null()
    bootstrap_vs_randomization()
    cranfield_pairs()
    topic_set_size()
    multiple()
