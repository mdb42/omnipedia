"""Every number of the library article deciding-whether-to-retrieve (collection Information Retrieval,
part Queries and Conversations).

Needs only the standard library (any Python 3.11+); reads the result files that
deciding_whether_to_retrieve_run.py wrote to data/ (dwtr-sample.json, dwtr-0.5B.json, dwtr-1.5B.json), so it
runs in seconds and needs no model. Exact arithmetic (fractions.Fraction) throughout: every accuracy,
retrieval share and utility is a ratio of counts.

    python deciding-whether-to-retrieve.py            # compute, print, check every shown number on the page
    DWTR_DRAFT=1 python deciding-whether-to-retrieve.py   # report mismatches instead of failing

What it computes
----------------
1. For each model: closed-book and retrieval accuracy; the two-by-two table of (closed book right or wrong)
   by (with the passage right or wrong) with the share of questions whose passage holds a gold answer in
   each cell (the analogue of Mallen et al. 2023, Table 1).
2. Gates. Each gate is a score computed before (or, for the post-retrieval one, after) retrieval, and
   retrieves for the questions with the highest score; directions are fixed in advance, not fitted:
     popularity      retrieve first for the least popular subjects       score = -s_pop
     confidence      retrieve first for the lowest mean token log-probability of the closed-book answer
                     (Kadavath et al. 2022, App. B.1); an empty answer counts as least confident
     min-token       retrieve first for the lowest smallest token probability (FLARE's trigger)
     MaxIDF          retrieve first for the highest MaxIDF of the question over the passage corpus
                     (a pre-retrieval predictor of query performance)
     top score       retrieve first for the highest BM25 score of the top passage (post-retrieval)
     oracle          retrieve exactly where retrieval turns a wrong answer right
   The accuracy-retrieval curve of a gate: accuracy when the k highest-scored questions use the passage,
   k = 0..n, with ties in the score broken at random in expectation (linear interpolation across a tie).
3. AUROC of each confidence signal for separating right from wrong closed-book answers (Mann-Whitney,
   ties counted one half), exact.
4. Thresholds chosen on a development split and applied to a test split: 30 random 75/25 splits (seeds
   1 to 30, as Mallen et al.'s 75/25 protocol, App. B), costs c = 0, 0.1, 0.3, 0.5 per retrieval in units of
   accuracy; the threshold maximizes development utility (accuracy - c x share retrieved; ties to fewer
   retrievals); reported: median and interquartile range (numpy's linear rule, exactly) of test utility
   minus the test utility of the better fixed policy (always or never) chosen on the development split.
   Also Mallen et al.'s per-relation popularity thresholds.
5. The worked examples and worked problems.
6. Paired tests (appended output): a paired test of two areas from placement values (DeLong's method) for the AUROC of the smallest token probability against the
   mean log-probability; a paired bootstrap over questions (1,000 resamples, seed 20261223) for the differences
   between ranking curves; and the Nadeau-Bengio corrected resampled t-test over the 30 splits for fitted gates.
"""
import json
import math
import os
import random
import sys
from fractions import Fraction as Fr
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / 'data'
PAGE = HERE.parents[2] / 'app' / 'content' / 'library' / 'deciding-whether-to-retrieve.md'
DRAFT = os.environ.get('DWTR_DRAFT') == '1'
SIZES = ['0.5B', '1.5B']
COSTS = [Fr(0), Fr(1, 10), Fr(3, 10), Fr(1, 2)]
SPLITS = range(1, 31)

page = PAGE.read_text(encoding='utf-8') if PAGE.exists() else ''
missing = []
CHECKED = [0]


def half_up(x, places):
    x = Fr(x)
    q = Fr(10) ** places
    n = math.floor(abs(x) * q + Fr(1, 2))
    s = '-' if x < 0 and n != 0 else ''
    if places == 0:
        return s + str(n)
    return s + f'{n // 10 ** places}.{n % 10 ** places:0{places}d}'


def chk(value, shown):
    """Assert that value, rounded half up exactly to the places shown, is the string shown (a minus sign may
    be U+2212, thousands may carry commas), and record the string if the page does not contain it."""
    plain = shown.replace('−', '-').replace(',', '').lstrip('+')
    places = len(plain.split('.')[1]) if '.' in plain else 0
    v = value if isinstance(value, Fr) else Fr(repr(float(value)))
    got = half_up(v, places)
    if got != plain:
        msg = f'MISMATCH {got} != {shown}'
        if DRAFT:
            print(msg)
        else:
            raise AssertionError(msg)
    CHECKED[0] += 1
    if shown not in page:
        missing.append(shown)


def quantile(vals, q):
    v = sorted(vals)
    pos = Fr(len(v) - 1) * q
    lo = math.floor(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (pos - lo) * (v[hi] - v[lo])


def med_iqr(vals):
    return quantile(vals, Fr(1, 2)), quantile(vals, Fr(1, 4)), quantile(vals, Fr(3, 4))


def load():
    s = json.loads((DATA / 'dwtr-sample.json').read_text(encoding='utf-8'))
    qs = {q['row']: q for q in s['questions']}
    runs = {}
    for size in SIZES:
        p = DATA / f'dwtr-{size}.json'
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding='utf-8'))
        rows = []
        for r in d['results']:
            q = qs[r['row']]
            lp0 = [Fr(repr(x)) for x in r['lp0']]
            rows.append({
                'row': r['row'], 'prop': q['prop'], 'pop': q['s_pop'], 'c0': r['c0'], 'c1': r['c1'],
                'inp': q['answer_in_passage'], 'maxidf': Fr(repr(q['max_idf'])), 'bm25': Fr(repr(q['bm25'])),
                'mean_lp': (sum(lp0, Fr(0)) / len(lp0)) if lp0 else None,
                'min_lp': min(lp0) if lp0 else None, 'ntok': len(lp0),
                'ptok0': r['ptok0'], 'ptok1': r['ptok1'],
            })
        runs[size] = {'meta': d, 'rows': rows}
    return s, runs


BIG = Fr(10 ** 9)


def score(name, r):
    """Higher score = retrieve first."""
    if name == 'popularity':
        return Fr(-r['pop'])
    if name == 'confidence':
        return BIG if r['mean_lp'] is None else -r['mean_lp']
    if name == 'min-token':
        return BIG if r['min_lp'] is None else -r['min_lp']
    if name == 'MaxIDF':
        return r['maxidf']
    if name == 'top score':
        return r['bm25']
    if name == 'oracle':
        return Fr(int(r['c1']) - int(r['c0']))
    raise KeyError(name)


GATES = ['popularity', 'confidence', 'min-token', 'MaxIDF', 'top score', 'oracle']


def delta(r):
    return int(r['c1']) - int(r['c0'])


def groups(rows, name):
    """Tie groups in retrieval order: list of (score, count, summed delta)."""
    by = {}
    for r in rows:
        s = score(name, r)
        g = by.setdefault(s, [0, 0])
        g[0] += 1
        g[1] += delta(r)
    return [(s, by[s][0], by[s][1]) for s in sorted(by, reverse=True)]


def curve_at(rows, name, k):
    """Expected number correct when k questions retrieve (ties broken at random)."""
    base = sum(1 for r in rows if r['c0'])
    acc = Fr(base)
    left = k
    for s, n, d in groups(rows, name):
        if left <= 0:
            break
        take = min(left, n)
        acc += Fr(d * take, n)
        left -= take
    return acc


def auroc(pos, neg):
    """P(score of a right answer > score of a wrong one), ties one half."""
    tot = Fr(0)
    for a in pos:
        for b in neg:
            tot += 1 if a > b else (Fr(1, 2) if a == b else 0)
    return tot / (len(pos) * len(neg))


def best_threshold(rows, name, c):
    """Choose how many of the top-scored tie groups retrieve, maximizing accuracy - c * share (ties: fewer).
    Returns the score cut: retrieve iff score >= cut (cut None = never)."""
    n = len(rows)
    base = sum(1 for r in rows if r['c0'])
    best = (Fr(base, n), None)
    corr, k = base, 0
    for s, cnt, d in groups(rows, name):
        corr += d
        k += cnt
        u = Fr(corr, n) - c * Fr(k, n)
        if u > best[0]:
            best = (u, s)
    return best[1]


def apply(rows, name, cut):
    n = len(rows)
    ret = [cut is not None and score(name, r) >= cut for r in rows]
    corr = sum(1 for r, t in zip(rows, ret) if (r['c1'] if t else r['c0']))
    return Fr(corr, n), Fr(sum(ret), n)


def split(rows, seed):
    idx = list(range(len(rows)))
    random.Random(seed).shuffle(idx)
    m = (3 * len(rows)) // 4
    dev = [rows[i] for i in sorted(idx[:m])]
    test = [rows[i] for i in sorted(idx[m:])]
    return dev, test


def fixed_policy(dev, c):
    n = len(dev)
    u0 = Fr(sum(1 for r in dev if r['c0']), n)
    u1 = Fr(sum(1 for r in dev if r['c1']), n) - c
    return 'always' if u1 > u0 else 'never'


def util(rows, decide, c):
    n = len(rows)
    corr = sum(1 for r in rows if (r['c1'] if decide(r) else r['c0']))
    k = sum(1 for r in rows if decide(r))
    return Fr(corr, n) - c * Fr(k, n), Fr(k, n), Fr(corr, n)


def per_relation_cuts(dev, c):
    cuts = {}
    for p in sorted({r['prop'] for r in dev}):
        sub = [r for r in dev if r['prop'] == p]
        cuts[p] = best_threshold(sub, 'popularity', c)
    return cuts


def experiment(rows):
    out = {}
    for c in COSTS:
        res = {g: [] for g in GATES + ['per-relation popularity']}
        shares = {g: [] for g in res}
        for seed in SPLITS:
            dev, test = split(rows, seed)
            fp = fixed_policy(dev, c)
            u_fixed = util(test, (lambda r: True) if fp == 'always' else (lambda r: False), c)[0]
            for g in GATES:
                cut = best_threshold(dev, g, c)
                u, k, _ = util(test, lambda r: cut is not None and score(g, r) >= cut, c)
                res[g].append(u - u_fixed)
                shares[g].append(k)
            cuts = per_relation_cuts(dev, c)
            u, k, _ = util(test, lambda r: cuts.get(r['prop']) is not None and score('popularity', r) >= cuts[r['prop']], c)
            res['per-relation popularity'].append(u - u_fixed)
            shares['per-relation popularity'].append(k)
        out[c] = {g: (med_iqr(res[g]), med_iqr(shares[g])) for g in res}
    return out


def fmt3(x):
    return half_up(x, 3)


def model_results(rows, n):
    """Everything the page reports for one model, as exact values."""
    out = {}
    out['acc0'] = Fr(sum(r['c0'] for r in rows), n)
    out['acc1'] = Fr(sum(r['c1'] for r in rows), n)
    cells = {}
    for c0 in (True, False):
        for c1 in (True, False):
            cell = [r for r in rows if r['c0'] == c0 and r['c1'] == c1]
            cells[(c0, c1)] = (len(cell), Fr(sum(r['inp'] for r in cell), len(cell)) if cell else None)
    out['cells'] = cells
    out['fix'] = cells[(False, True)][0]
    out['break'] = cells[(True, False)][0]
    out['oracle_max'] = Fr(sum(1 for r in rows if r['c0'] or r['c1']), n)
    out['ptok0'] = Fr(sum(r['ptok0'] for r in rows), n)
    out['ptok1'] = Fr(sum(r['ptok1'] for r in rows), n)
    conf_rows = sorted(rows, key=lambda r: (score('confidence', r), r['row']), reverse=True)
    quint = []
    for i in range(5):
        sub = conf_rows[i * n // 5:(i + 1) * n // 5]
        fix = sum(1 for r in sub if not r['c0'] and r['c1'])
        brk = sum(1 for r in sub if r['c0'] and not r['c1'])
        quint.append({'n': len(sub), 'acc0': Fr(sum(r['c0'] for r in sub), len(sub)),
                      'acc1': Fr(sum(r['c1'] for r in sub), len(sub)), 'fix': fix, 'break': brk,
                      'g': Fr(fix - brk, len(sub))})
    out['quintiles'] = quint
    pos = [r for r in rows if r['c0']]
    neg = [r for r in rows if not r['c0']]
    out['auroc'] = {g: auroc([-score(g, r) for r in pos], [-score(g, r) for r in neg])
                    for g in ['popularity', 'confidence', 'min-token', 'MaxIDF']}
    out['curve'] = {g: [curve_at(rows, g, k) / n for k in (n // 4, n // 2, 3 * n // 4)] for g in GATES}
    out['random'] = [out['acc0'] + Fr(k, 4) * (out['acc1'] - out['acc0']) for k in (1, 2, 3)]
    out['split'] = experiment(rows)
    rel = {}
    for p in sorted({r['prop'] for r in rows}):
        sub = [r for r in rows if r['prop'] == p]
        rel[p] = {'n': len(sub), 'acc0': Fr(sum(r['c0'] for r in sub), len(sub)),
                  'acc1': Fr(sum(r['c1'] for r in sub), len(sub)),
                  'medpop': quantile([Fr(r['pop']) for r in sub], Fr(1, 2))}
    out['rel'] = rel
    return out


def quintile_problem(quint, c):
    """Best gate on confidence quintiles versus the best threshold (least confident first), in-sample."""
    gate = sum((max(q['g'] - c, 0) for q in quint), Fr(0)) / len(quint)
    best_thr, run = Fr(0), Fr(0)
    for q in quint:
        run += q['g'] - c
        best_thr = max(best_thr, run)
    return gate, best_thr / len(quint)


def show(size, o):
    print(f'\n=== {size}')
    print('closed-book acc', fmt3(o['acc0']), 'retrieval acc', fmt3(o['acc1']), 'oracle max', fmt3(o['oracle_max']))
    for k, (cnt, rec) in o['cells'].items():
        print(f'  c0={k[0]!s:5} c1={k[1]!s:5} n={cnt:4} answer-in-passage={fmt3(rec) if rec is not None else "-"}')
    print('  mean prompt tokens closed/with passage', fmt3(o['ptok0']), fmt3(o['ptok1']))
    for i, q in enumerate(o['quintiles']):
        print(f"  conf quintile {i + 1} (least confident first) acc0={fmt3(q['acc0'])} acc1={fmt3(q['acc1'])} "
              f"fix={q['fix']} break={q['break']} g={fmt3(q['g'])}")
    for g, v in o['auroc'].items():
        print(f'  AUROC({g}) = {fmt3(v)}')
    for g, v in o['curve'].items():
        print(f'  curve {g:12} at 25/50/75%: {[fmt3(x) for x in v]}')
    print('  random at 25/50/75%:', [fmt3(x) for x in o['random']])
    for c, d in o['split'].items():
        print(f'  cost {c}:')
        for g, ((m_, q1, q3), (sm, s1, s3)) in d.items():
            print(f'    {g:24} gain vs fixed {fmt3(m_)} [{fmt3(q1)}, {fmt3(q3)}]  share {fmt3(sm)} [{fmt3(s1)}, {fmt3(s3)}]')
    for p, v in o['rel'].items():
        print(f"  {p:15} n={v['n']:3} acc0={fmt3(v['acc0'])} acc1={fmt3(v['acc1'])} medpop={v['medpop']}")
    for c in (Fr(45, 100), Fr(4, 10)):
        print('  quintile problem c=', c, [fmt3(x) for x in quintile_problem(o['quintiles'], c)])


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    s, runs = load()
    qs = s['questions']
    n = len(qs)
    print(f"sample n={s['n']} of {s['n_popqa']}; intros {s['intros_fetched']}/{s['titles_requested']}; "
          f"passages {s['passages']}")
    print('answer in top passage', sum(q['answer_in_passage'] for q in qs), 'top passage from subject article',
          sum(q['top_title_is_subject'] for q in qs), 'subject intro found', sum(q['subj_found'] for q in qs))
    pops = [Fr(q['s_pop']) for q in qs]
    print('popularity median', quantile(pops, Fr(1, 2)), 'quartiles', quantile(pops, Fr(1, 4)),
          quantile(pops, Fr(3, 4)), 'under 100:', sum(p < 100 for p in pops))
    res = {}
    for size, R in runs.items():
        res[size] = model_results(R['rows'], n)
        show(size, res[size])
        print('  seconds', R['meta']['seconds'])
    ext = extra(runs, res) if len(runs) == len(SIZES) else None
    if page:
        checks(s, runs, res)
        if ext is not None:
            checks_extra(runs, res, ext)
        print('checked values:', CHECKED[0])
        if missing:
            print('\nnot on page:', missing)
            if not DRAFT:
                raise AssertionError('numbers missing from the page')
        print('all shown numbers checked')


def checks(s, runs, res):
    qs = s['questions']
    pops = [Fr(q['s_pop']) for q in qs]
    # setup
    chk(s['n_popqa'], '14,267')
    chk(quantile(pops, Fr(1, 2)), '806')
    chk(quantile(pops, Fr(1, 4)), '214')
    chk(quantile(pops, Fr(3, 4)), '4,723')
    chk(sum(p < 100 for p in pops), '93')
    chk(s['intros_fetched'], '1,776')
    chk(s['titles_requested'], '1,779')
    chk(s['passages'], '3,594')
    chk(sum(q['top_title_is_subject'] for q in qs), '774')
    chk(sum(q['subj_found'] for q in qs), '997')
    chk(sum(q['answer_in_passage'] for q in qs), '647')
    chk(Fr(sum(q['answer_in_passage'] for q in qs), len(qs)), '0.647')

    o = res['0.5B']
    chk(o['acc0'], '0.116')
    chk(o['acc1'], '0.543')
    chk(o['fix'], '432')
    chk(o['break'], '5')
    chk(o['cells'][(False, True)][1], '0.984')
    chk(o['cells'][(True, False)][1], '0.200')
    chk(o['oracle_max'], '0.548')
    chk(o['ptok1'] - o['ptok0'], '120')
    chk(o['ptok0'], '261')
    chk((o['ptok1'] / o['ptok0'] - 1) * 100, '46')
    chk(o['acc1'] - o['acc0'], '0.427')
    for g, shown in [('popularity', '0.459'), ('confidence', '0.846'), ('min-token', '0.907'), ('MaxIDF', '0.367')]:
        chk(o['auroc'][g], shown)
    rel = o['rel']
    chk(rel['sport']['n'], '44'), chk(rel['sport']['medpop'], '136.5'), chk(rel['sport']['acc0'], '0.705')
    chk(rel['country']['n'], '64'), chk(rel['country']['medpop'], '148.5'), chk(rel['country']['acc0'], '0.438')
    chk(rel['director']['n'], '131'), chk(rel['director']['medpop'], '917')
    assert rel['director']['acc0'] == 0
    table = {'oracle': ('0.366', '0.548', '0.548'), 'min-token': ('0.246', '0.378', '0.479'),
             'confidence': ('0.242', '0.359', '0.476'), 'MaxIDF': ('0.241', '0.365', '0.466'),
             'top score': ('0.221', '0.353', '0.460'), 'popularity': ('0.221', '0.334', '0.445')}
    for g, shown in table.items():
        for v, sh in zip(o['curve'][g], shown):
            chk(v, sh)
    for v, sh in zip(o['random'], ('0.223', '0.330', '0.436')):
        chk(v, sh)
    best25 = max(o['curve'][g][0] for g in GATES if g != 'oracle')
    chk(best25 - o['random'][0], '0.023')
    chk(o['curve']['oracle'][0] - o['random'][0], '0.143')
    split_rows = {'min-token': 'Smallest token probability', 'confidence': 'Confidence', 'MaxIDF': 'MaxIDF',
                  'popularity': 'Popularity, one threshold', 'per-relation popularity': 'Popularity, per relation',
                  'oracle': 'Oracle'}
    tab1 = page.split('| Gate, 0.5B |')[1].split('\n\n')[0]
    lines = {ln.split('|')[1].strip(): ln for ln in tab1.split('\n') if ln.startswith('| ')}
    for g, label in split_rows.items():
        cells = [c.strip() for c in lines[label].split('|')[2:6]]
        for c, cell in zip(COSTS, cells):
            (m_, q1, q3), _ = o['split'][c][g]
            want = f'{half_up(m_, 3)} [{half_up(q1, 3)}, {half_up(q3, 3)}]'.replace('-', '−')
            assert cell == want, (g, c, cell, want)
    # every fitted gate retrieves for nearly every question at c <= 0.1
    for c in COSTS[:2]:
        for g in GATES[:-1]:
            assert o['split'][c][g][1][0] >= Fr(97, 100), (g, c)
    assert o['split'][Fr(1, 2)]['popularity'][1][0] == 0

    # the larger model
    o2 = res['1.5B']
    chk(o2['acc0'], '0.162'), chk(o2['acc1'], '0.590'), chk(o2['fix'], '441'), chk(o2['break'], '13')
    chk(o2['cells'][(False, True)][1], '0.971'), chk(o2['cells'][(True, False)][1], '0.462')
    assert sum(1 for r in runs['1.5B']['rows'] if r['c0'] and not r['c1'] and r['inp']) == 6
    chk(o2['oracle_max'], '0.603')
    chk(Fr(o['break'], 1000) * 100, '0.5'), chk(Fr(o2['break'], 1000) * 100, '1.3')
    assert o2['ptok0'] == o['ptok0'] and o2['ptok1'] == o['ptok1']
    for g, shown in [('popularity', '0.528'), ('confidence', '0.814'), ('min-token', '0.906'), ('MaxIDF', '0.400')]:
        chk(o2['auroc'][g], shown)
    table2 = {'oracle': ('0.412', '0.603', '0.603'), 'min-token': ('0.302', '0.433', '0.538'),
              'confidence': ('0.273', '0.390', '0.515'), 'MaxIDF': ('0.291', '0.417', '0.519'),
              'top score': ('0.264', '0.389', '0.504'), 'popularity': ('0.272', '0.394', '0.508')}
    for g, shown in table2.items():
        for v, sh in zip(o2['curve'][g], shown):
            chk(v, sh)
    for v, sh in zip(o2['random'], ('0.269', '0.376', '0.483')):
        chk(v, sh)
    best25 = max(o2['curve'][g][0] for g in GATES if g != 'oracle')
    chk(best25 - o2['random'][0], '0.033')
    chk(o2['curve']['oracle'][0] - o2['random'][0], '0.143')
    for oo in (o, o2):
        for i in range(3):
            assert max(oo['curve'][g][i] for g in GATES if g != 'oracle') == oo['curve']['min-token'][i]
    dev = max(abs(oo['curve'][g][i] - oo['random'][i]) for oo in (o, o2) for g in ('popularity', 'top score')
              for i in range(3))
    chk(dev, '0.025')
    tab = page.split('| Gate, 1.5B |')[1].split('\n\n')[0]
    lines2 = {ln.split('|')[1].strip(): ln for ln in tab.split('\n') if ln.startswith('| ')}
    for g, label in split_rows.items():
        cells = [c.strip() for c in lines2[label].split('|')[2:6]]
        for c, cell in zip(COSTS, cells):
            (m_, q1, q3), _ = o2['split'][c][g]
            want = f'{half_up(m_, 3)} [{half_up(q1, 3)}, {half_up(q3, 3)}]'.replace('-', '−')
            assert cell == want, (g, c, cell, want)
    for c in COSTS[:2]:
        assert max(o2['split'][c][g][0][0] for g in GATES[:-1]) <= Fr(2, 1000)
    for g in ('popularity', 'confidence'):
        assert o2['split'][Fr(1, 2)][g][1][0] <= Fr(1, 100)
    rel2 = o2['rel']['religion']
    chk(rel2['n'], '27'), chk(rel2['acc0'], '0.296'), chk(rel2['acc1'], '0.222')
    chk(o2['quintiles'][2]['g'], '0.555')
    assert max(range(5), key=lambda i: o2['quintiles'][i]['g']) == 2

    # review additions: answer-bearing passages from other articles, religion, MaxIDF with the passage
    qd = {q['row']: q for q in qs}
    chk(sum(1 for q in qs if q['answer_in_passage'] and not q['top_title_is_subject']), '51')
    for size, shown in (('0.5B', '26'), ('1.5B', '28')):
        rr = runs[size]['rows']
        chk(sum(1 for r in rr if not r['c0'] and r['c1'] and r['inp'] and not qd[r['row']]['top_title_is_subject']), shown)
    for size, (fx, br, a0s, a1s) in (('0.5B', (2, 1, '0.222', '0.259')), ('1.5B', (1, 3, '0.296', '0.222'))):
        rel = [r for r in runs[size]['rows'] if r['prop'] == 'religion']
        assert len(rel) == 27
        assert sum(1 for r in rel if not r['c0'] and r['c1']) == fx and sum(1 for r in rel if r['c0'] and not r['c1']) == br
        chk(Fr(sum(r['c0'] for r in rel), 27), a0s), chk(Fr(sum(r['c1'] for r in rel), 27), a1s)
    for size, (s0, s1) in (('0.5B', ('0.633', '0.652')), ('1.5B', ('0.600', '0.669'))):
        rr = runs[size]['rows']
        chk(auroc([r['maxidf'] for r in rr if r['c0']], [r['maxidf'] for r in rr if not r['c0']]), s0)
        chk(auroc([r['maxidf'] for r in rr if r['c1']], [r['maxidf'] for r in rr if not r['c1']]), s1)
    for oo in (o, res['1.5B']):
        for c in COSTS[:2]:
            assert max(oo['split'][c][g][0][0] for g in GATES[:-1] + ['per-relation popularity']) < Fr(25, 10000)  # 0.002 at three places
    chk(o['split'][Fr(1, 10)]['MaxIDF'][0][0], '0.002')
    # Theorem 5(d) on Problem 4
    for cr in (Fr(3, 100), Fr(10, 100), Fr(14, 100), Fr(20, 100)):
        hh, hl, cx = Fr(30, 100), Fr(-10, 100), Fr(2, 100)
        gg = (hh + hl) / 2
        vpost = -cr + (max(hh - cx, 0) + max(hl - cx, 0)) / 2
        vpre = max(gg - cr - cx, 0)
        info = (max(hh - cx, 0) + max(hl - cx, 0)) / 2 - max(gg - cx, 0)
        assert vpost - vpre == info - max(cr - max(gg - cx, 0), 0)
        if cr == Fr(10, 100):
            chk(vpost, '0.04')

    # worked problem 5
    q = o['quintiles']
    shown = [('0.025', '0.530', 101, 0, '0.505'), ('0.035', '0.520', 98, 1, '0.485'),
             ('0.025', '0.450', 86, 1, '0.425'), ('0.100', '0.580', 97, 1, '0.480'),
             ('0.395', '0.635', 50, 2, '0.240')]
    for qq, (a0, a1, fx, br, gg) in zip(q, shown):
        chk(qq['acc0'], a0), chk(qq['acc1'], a1), chk(qq['g'], gg)
        assert (qq['fix'], qq['break']) == (fx, br)
    c = Fr(45, 100)
    gate, thr = quintile_problem(q, c)
    chk(gate, '0.024'), chk(thr, '0.019')
    run, sums = Fr(0), []
    for qq in q:
        run += qq['g'] - c
        sums.append(run)
    for v, sh in zip(sums, ('0.055', '0.090', '0.065', '0.095', '-0.115')):
        chk(v, sh)
    chk(q[3]['acc1'] - q[2]['acc1'], '0.130'), chk(q[3]['acc0'] - q[2]['acc0'], '0.075')
    chk(q[3]['g'] - q[2]['g'], '0.055')
    rows = runs['0.5B']['rows']
    conf_rows = sorted(rows, key=lambda r: (score('confidence', r), r['row']), reverse=True)
    n = len(rows)
    grp = [conf_rows[i * n // 5:(i + 1) * n // 5] for i in range(5)]
    chk(Fr(sum(r['inp'] for r in grp[2]), 200), '0.590'), chk(Fr(sum(r['inp'] for r in grp[3]), 200), '0.665')
    se2 = Fr(0)
    for g_ in (grp[2], grp[3]):
        d = [Fr(delta(r)) for r in g_]
        m = sum(d, Fr(0)) / len(d)
        se2 += sum(((x - m) ** 2 for x in d), Fr(0)) / (len(d) - 1) / len(d)
    chk(math.sqrt(se2), '0.051')

    # worked problems 1 to 4 (exact)
    a0, a1 = [Fr(70, 100), Fr(20, 100), Fr(80, 100)], [Fr(75, 100), Fr(60, 100), Fr(75, 100)]
    g3 = [y - x for x, y in zip(a0, a1)]
    base = sum(a0, Fr(0)) / 3
    cc = Fr(1, 10)
    chk(base, '0.5667')
    chk(base + (g3[1] - cc) / 3, '0.6667')
    chk(base + (g3[0] - cc) / 3, '0.55')
    chk(base + (g3[0] + g3[1] - 2 * cc) / 3, '0.65')
    chk(base + (sum(g3, Fr(0)) - 3 * cc) / 3, '0.60')
    chk((cc - g3[0]) / 3, '0.0167')
    v_c, v_b, v0 = Fr(308, 100), Fr(280, 100), Fr(46, 100)
    chk((v_c - v0) / 1000, '0.00262'), chk((v_b - v0) / 1000, '0.00234')
    chk((v_c - v0) / 1000 / Fr(7, 100), '0.0374')
    chk((v_c - v0) / 1000 / Fr(5, 100), '0.0524')
    chk(v_c / v0, '6.7')
    gA = [Fr(5, 10), Fr(3, 10), Fr(1, 10), Fr(-1, 10)]
    gB = [Fr(2, 10), Fr(5, 100), Fr(-5, 100), Fr(-1, 10)]
    c3 = Fr(8, 100)
    per = (sum((max(x - c3, 0) for x in gA + gB), Fr(0))) / 8
    chk(per * 8, '0.78'), chk(per, '0.0975')
    shared = [sum((gA[i] - c3 + gB[i] - c3 for i in range(k)), Fr(0)) for k in range(1, 5)]
    for v, sh in zip(shared, ('0.54', '0.73', '0.62', '0.26')):
        chk(v, sh)
    for v, sh in zip(shared, ('0.0675', '0.0913', '0.0775', '0.0325')):
        chk(v / 8, sh)
    chk(per - shared[1] / 8, '0.0063')
    h_hi, h_lo, cx, cr = Fr(30, 100), Fr(-10, 100), Fr(2, 100), Fr(3, 100)
    g4 = (h_hi + h_lo) / 2
    chk(g4, '0.10')
    chk(max(g4 - cr - cx, 0), '0.05')
    post = -cr + (max(h_hi - cx, 0) + max(h_lo - cx, 0)) / 2
    chk(post, '0.11'), chk(post - max(g4 - cr - cx, 0), '0.06')
    chk(-0 + (max(h_hi - cx, 0) + max(h_lo - cx, 0)) / 2, '0.14'), chk(g4 - cx, '0.08')



# ---------------------------------------------------------------- paired tests (fix round, 2026-12-23)

def delong(rows, ga, gb):
    """DeLong's paired test of AUROC(ga) - AUROC(gb) for right versus wrong closed-book answers."""
    pos = [r for r in rows if r['c0']]
    neg = [r for r in rows if not r['c0']]
    out = []
    for g in (ga, gb):
        X = [-score(g, r) for r in pos]
        Y = [-score(g, r) for r in neg]
        psi = lambda a, b: 1.0 if a > b else (0.5 if a == b else 0.0)
        v10 = [sum(psi(x, y) for y in Y) / len(Y) for x in X]
        v01 = [sum(psi(x, y) for x in X) / len(X) for y in Y]
        out.append((sum(v10) / len(v10), v10, v01))
    (a, v10a, v01a), (b, v10b, v01b) = out

    def cov(u, v):
        mu, mv = sum(u) / len(u), sum(v) / len(v)
        return sum((x - mu) * (y - mv) for x, y in zip(u, v)) / (len(u) - 1)
    var = ((cov(v10a, v10a) + cov(v10b, v10b) - 2 * cov(v10a, v10b)) / len(v10a)
           + (cov(v01a, v01a) + cov(v01b, v01b) - 2 * cov(v01a, v01b)) / len(v01a))
    z = (a - b) / math.sqrt(var)
    return a, b, z, math.erfc(abs(z) / math.sqrt(2))


def tie_groups(rows, name):
    by = {}
    for i, r in enumerate(rows):
        by.setdefault(score(name, r), []).append(i)
    return [by[s] for s in sorted(by, reverse=True)]


def boot_curves(rows, gates, B=1000, seed=20261223):
    """Paired bootstrap over questions: accuracy at 25/50/75% retrieved for each gate in each resample."""
    n = len(rows)
    c0 = [int(r['c0']) for r in rows]
    d = [delta(r) for r in rows]
    grp = {g: tie_groups(rows, g) for g in gates}
    rng = random.Random(seed)
    out = {g: [] for g in gates}
    for _ in range(B):
        cnt = [0] * n
        for _ in range(n):
            cnt[rng.randrange(n)] += 1
        base = sum(c * x for c, x in zip(cnt, c0))
        for g in gates:
            pts = []
            for k in (n // 4, n // 2, 3 * n // 4):
                acc, left = float(base), k
                for idx in grp[g]:
                    if left <= 0:
                        break
                    M = sum(cnt[i] for i in idx)
                    if M == 0:
                        continue
                    D = sum(cnt[i] * d[i] for i in idx)
                    take = min(left, M)
                    acc += D * take / M
                    left -= take
                pts.append(acc / n)
            out[g].append(pts)
    return out


def betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, dd = 1.0, 1 - qab * x / qap
    dd = 1 / dd
    h = dd
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        dd = 1 / (1 + aa * dd)
        c = 1 + aa / c
        h *= dd * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        dd = 1 / (1 + aa * dd)
        c = 1 + aa / c
        de = dd * c
        h *= de
        if abs(de - 1) < 1e-15:
            break
    return h


def betai(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * betacf(a, b, x) / a
    return 1 - bt * betacf(b, a, 1 - x) / b


def t_two_sided(t, df):
    return betai(df / 2, 0.5, df / (df + t * t))


def nadeau_bengio(diffs, n_train, n_test):
    """Corrected resampled t-test (Nadeau and Bengio, NIPS 12, 2000, section 3) over J overlapping random splits."""
    J = len(diffs)
    x = [float(v) for v in diffs]
    m = sum(x) / J
    s2 = sum((v - m) ** 2 for v in x) / (J - 1)
    if s2 == 0:
        return m, None, (1.0 if m == 0 else 0.0)
    t = m / math.sqrt((1 / J + n_test / n_train) * s2)
    return m, t, t_two_sided(t, J - 1)


def split_utils(rows, c):
    """Per split: test utility of each fitted gate and of the fixed policy (same procedure as experiment())."""
    out = {g: [] for g in GATES + ['per-relation popularity', 'fixed']}
    for seed in SPLITS:
        dev, test = split(rows, seed)
        fp = fixed_policy(dev, c)
        out['fixed'].append(util(test, (lambda r: True) if fp == 'always' else (lambda r: False), c)[0])
        for g in GATES:
            cut = best_threshold(dev, g, c)
            out[g].append(util(test, lambda r: cut is not None and score(g, r) >= cut, c)[0])
        cuts = per_relation_cuts(dev, c)
        out['per-relation popularity'].append(
            util(test, lambda r: cuts.get(r['prop']) is not None and score('popularity', r) >= cuts[r['prop']], c)[0])
    return out


REAL = ['min-token', 'confidence', 'MaxIDF', 'top score', 'popularity']
TABLE_GATES = ['min-token', 'confidence', 'MaxIDF', 'popularity', 'per-relation popularity', 'oracle']
PAIRS = [('1.5B', Fr(1, 2), 'min-token', 'confidence'), ('1.5B', Fr(1, 2), 'per-relation popularity', 'min-token'),
         ('0.5B', Fr(3, 10), 'MaxIDF', 'min-token')]


def extra(runs, res):
    print('\n=== paired tests')
    ext = {'delong': {}, 'boot': {}, 'nb': {}, 'pairs': {}, 'below': {}}
    for size in SIZES:
        rows = runs[size]['rows']
        n = len(rows)
        a, b, z, p = delong(rows, 'min-token', 'confidence')
        ext['delong'][size] = (a, b, z, p)
        print(f'{size} DeLong AUROC min-token {a:.3f} vs confidence {b:.3f}: z = {z:.2f}, p = {p:.1e}')
        o = res[size]
        ext['below'][size] = sorted((g, i) for g in GATES for i in range(3) if o['curve'][g][i] < o['random'][i])
        print(f'{size} curve points below random:', ext['below'][size])
        bs = boot_curves(rows, REAL)
        ext['boot'][size] = {}
        for g in REAL[1:]:
            iv = []
            for i in range(3):
                dif = [x[i] - y[i] for x, y in zip(bs['min-token'], bs[g])]
                iv.append((quantile(dif, Fr(25, 1000)), quantile(dif, Fr(975, 1000))))
            ext['boot'][size][g] = iv
            print(f'{size} bootstrap 95% min-token minus {g:10} at 25/50/75%:',
                  ['[%.3f, %.3f]' % v for v in iv])
        m = (3 * n) // 4
        for c in (Fr(0), Fr(1, 10)):
            su = split_utils(rows, c)
            g = 'per-relation popularity'
            r_ = nadeau_bengio([u - f for u, f in zip(su[g], su['fixed'])], m, n - m)
            ext['nb'][(size, c, g)] = r_
            print(f'{size} c={c} NB gain vs fixed {g:24} mean {r_[0]:.4f} p = {r_[2]:.3g}')
        for c in (Fr(3, 10), Fr(1, 2)):
            su = split_utils(rows, c)
            for g in TABLE_GATES:
                diffs = [u - f for u, f in zip(su[g], su['fixed'])]
                r_ = nadeau_bengio(diffs, m, n - m)
                ext['nb'][(size, c, g)] = r_
                print(f'{size} c={c} NB gain vs fixed {g:24} mean {r_[0]:.4f} p = {r_[2]:.3g}')
            for sz, cc, ga, gb in PAIRS:
                if sz == size and cc == c:
                    diffs = [x - y for x, y in zip(su[ga], su[gb])]
                    r_ = nadeau_bengio(diffs, m, n - m)
                    ext['pairs'][(sz, cc, ga, gb)] = r_
                    print(f'{size} c={c} NB {ga} minus {gb}: mean {r_[0]:.4f} p = {r_[2]:.3g}')
    # Problem 5: relation composition of confidence groups 3 and 4 (0.5B)
    rows = runs['0.5B']['rows']
    n = len(rows)
    conf_rows = sorted(rows, key=lambda r: (score('confidence', r), r['row']), reverse=True)
    comp = {}
    for gi in (2, 3):
        g_ = conf_rows[gi * n // 5:(gi + 1) * n // 5]
        comp[gi] = {p_: sum(1 for r in g_ if r['prop'] == p_) for p_ in ('composer', 'director')}
    ext['comp'] = comp
    print('0.5B confidence groups 3 and 4, composer and director questions:', comp[2], comp[3])
    # Holm's step-down adjustment within each family of t-tests the page reports
    fam_table = [(s_, c_, g) for s_ in SIZES for c_ in (Fr(3, 10), Fr(1, 2)) for g in TABLE_GATES[:-1]]
    fam_low = [(s_, c_, 'per-relation popularity') for s_ in SIZES for c_ in (Fr(0), Fr(1, 10))]
    ext['holm'] = {}
    ext['holm'].update(holm({k: ext['nb'][k][2] for k in fam_table}))
    ext['holm'].update(holm({k: ext['nb'][k][2] for k in fam_low}))
    ext['holm_pairs'] = holm({k: v[2] for k, v in ext['pairs'].items()})
    print(f'Holm over {len(fam_table)} gate-vs-fixed tests (table, oracle excluded):')
    for k in fam_table:
        print(f'  {k[0]} c={k[1]} {k[2]:24} p = {ext["nb"][k][2]:.3g}  Holm {ext["holm"][k]:.3g}')
    print(f'Holm over {len(fam_low)} per-relation low-cost tests:')
    for k in fam_low:
        print(f'  {k[0]} c={k[1]} p = {ext["nb"][k][2]:.3g}  Holm {ext["holm"][k]:.3g}')
    print(f'Holm over {len(ext["pairs"])} gate-vs-gate tests (chosen after looking):')
    for k, v in ext['pairs'].items():
        print(f'  {k[0]} c={k[1]} {k[2]} minus {k[3]}: p = {v[2]:.3g}  Holm {ext["holm_pairs"][k]:.3g}')
    fp = lambda x: '<0.001' if x < 0.001 else half_up(Fr(repr(x)), 3)
    names = {'min-token': 'Smallest token probability', 'confidence': 'Confidence', 'MaxIDF': 'MaxIDF',
             'popularity': 'Popularity, one threshold', 'per-relation popularity': 'Popularity, per relation',
             'oracle': 'Oracle'}
    print('table of corrected tests (p, Holm):')
    for g in TABLE_GATES:
        cells = []
        for s_ in SIZES:
            for c_ in (Fr(3, 10), Fr(1, 2)):
                k = (s_, c_, g)
                cells.append(fp(ext['nb'][k][2]) if g == 'oracle' else f"{fp(ext['nb'][k][2])} ({fp(ext['holm'][k])})")
        print('| ' + names[g] + ' | ' + ' | '.join(cells) + ' |')
    print('bootstrap lower bounds, min-token minus top score, 0.5B:', [f'{float(lo):.6f}' for lo, hi in ext['boot']['0.5B']['top score']])
    return ext


def holm(ps):
    """Holm's step-down adjusted p-values for a dict of p-values (one family)."""
    keys = sorted(ps, key=lambda k: ps[k])
    m = len(keys)
    out, run = {}, 0.0
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


def checks_extra(runs, res, ext):
    # Problem 5 composition
    c = ext['comp']
    chk(c[2]['composer'], '39'), chk(c[2]['director'], '42'), chk(c[3]['composer'], '16'), chk(c[3]['director'], '25')
    assert c[2]['composer'] + c[2]['director'] > c[3]['composer'] + c[3]['director']
    # curve points below random: exactly popularity and top score at 25% (0.5B), top score at 25% (1.5B)
    assert ext['below']['0.5B'] == [('popularity', 0), ('top score', 0)], ext['below']['0.5B']
    assert ext['below']['1.5B'] == [('top score', 0)], ext['below']['1.5B']
    chk(res['1.5B']['curve']['top score'][0], '0.264'), chk(res['1.5B']['random'][0], '0.269')
    # DeLong: smallest token probability against mean log-probability
    chk(ext['delong']['0.5B'][2], '4.75'), chk(ext['delong']['1.5B'][2], '6.37')
    assert all(ext['delong'][s][3] < 1e-5 for s in SIZES)
    # paired bootstrap of the ranking curves: which intervals exclude zero (lower bound > 0)
    sep = {s: {g: [lo > 0 for lo, hi in ext['boot'][s][g]] for g in REAL[1:]} for s in SIZES}
    assert sep['0.5B']['popularity'] == [True] * 3 and sep['1.5B']['popularity'] == [True] * 3
    assert sep['1.5B']['confidence'] == [True] * 3 and sep['0.5B']['confidence'] == [False, True, False]
    assert sep['1.5B']['top score'] == [True] * 3
    assert sep['0.5B']['MaxIDF'] == [False] * 3 and sep['1.5B']['MaxIDF'] == [False] * 3
    assert all(hi > 0 for s in SIZES for g in REAL[1:] for lo, hi in ext['boot'][s][g])  # none reversed
    # Nadeau-Bengio p-values of each fitted gate's gain over the fixed policy (table on the page)
    def fp(x):
        return '<0.001' if x < 0.001 else half_up(Fr(repr(x)), 3)
    labels = {'min-token': 'Smallest token probability', 'confidence': 'Confidence', 'MaxIDF': 'MaxIDF',
              'popularity': 'Popularity, one threshold', 'per-relation popularity': 'Popularity, per relation',
              'oracle': 'Oracle'}
    tab = page.split('| Gate, corrected test |')[1].split('\n\n')[0]
    lines = {ln.split('|')[1].strip(): ln for ln in tab.split('\n') if ln.startswith('| ')}
    cols = [('0.5B', Fr(3, 10)), ('0.5B', Fr(1, 2)), ('1.5B', Fr(3, 10)), ('1.5B', Fr(1, 2))]
    for g, label in labels.items():
        cells = [c_.strip() for c_ in lines[label].split('|')[2:6]]
        for (s_, c_), cell in zip(cols, cells):
            CHECKED[0] += 1
            k = (s_, c_, g)
            want = fp(ext['nb'][k][2]) if g == 'oracle' else f"{fp(ext['nb'][k][2])} ({fp(ext['holm'][k])})"
            assert cell == want, (g, s_, c_, cell, want)
    # pairwise comparisons named in the text
    chk(ext['pairs'][('1.5B', Fr(1, 2), 'min-token', 'confidence')][2], '0.037')
    chk(ext['pairs'][('1.5B', Fr(1, 2), 'per-relation popularity', 'min-token')][2], '0.816')
    chk(ext['pairs'][('0.5B', Fr(3, 10), 'MaxIDF', 'min-token')][2], '0.118')
    # Holm survivors, as the text states them
    surv = sorted(k for k, v in ext['holm'].items() if v < 0.05)
    assert surv == sorted([('1.5B', Fr(3, 10), 'MaxIDF'), ('1.5B', Fr(3, 10), 'min-token'),
                           ('0.5B', Fr(0), 'per-relation popularity')]), surv
    assert all(v >= 0.05 for v in ext['holm_pairs'].values())
    # bootstrap: the 0.5B top-score comparison (lower bound at 75% exactly zero)
    assert sep['0.5B']['top score'] == [True, False, False]
    assert ext['boot']['0.5B']['top score'][2][0] == 0
    # which gains are below 0.05 before correction (oracle aside), as the text lists them
    sig = {(s_, c_): sorted(g for g in TABLE_GATES[:-1] if ext['nb'][(s_, c_, g)][2] < 0.05) for s_, c_ in cols}
    assert sig[('0.5B', Fr(3, 10))] == ['MaxIDF'], sig
    assert sig[('0.5B', Fr(1, 2))] == [], sig
    assert sig[('1.5B', Fr(3, 10))] == sorted(['min-token', 'confidence', 'MaxIDF', 'per-relation popularity']), sig
    assert sig[('1.5B', Fr(1, 2))] == sorted(['min-token', 'per-relation popularity']), sig
    assert all(ext['nb'][(s_, c_, 'oracle')][2] < 0.001 for s_, c_ in cols)
    # the per-relation thresholds' losses at low cost
    pr = 'per-relation popularity'
    assert all(ext['nb'][(s_, c_, pr)][0] < 0 for s_ in SIZES for c_ in (Fr(0), Fr(1, 10)))
    assert ext['nb'][('0.5B', Fr(0), pr)][2] < 0.001
    chk(ext['nb'][('0.5B', Fr(1, 10), pr)][2], '0.031')
    chk(ext['nb'][('1.5B', Fr(0), pr)][2], '0.032')
    chk(ext['nb'][('1.5B', Fr(1, 10), pr)][2], '0.534')


if __name__ == '__main__':
    main()
