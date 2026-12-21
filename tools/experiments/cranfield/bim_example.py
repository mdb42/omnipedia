"""Worked example for the binary-independence-model article: Cranfield query 185,
"experimental studies on panel flutter", scored by the BIM with and without relevance
information.

Prints the contingency table of each query term, the probability estimates with add-1/2
smoothing, the term weights c_t, the 16 possible presence/absence patterns of the four query
terms with their RSV and how many Cranfield documents (and how many relevant ones) have each
pattern, and the ranks of the relevant documents under each weighting. Writes
data/bim_example.json for tools/figures/binary-independence-model.py.

Run from this directory with a Python that has ir_datasets and nltk:  python bim_example.py
"""
import itertools
import json
import math
import os

from cranexp import N, docs, queries, qrels, df, ap

QID = '185'
terms = list(dict.fromkeys(queries[QID]))           # experiment, studi, panel, flutter
rel = {d for d, g in qrels[QID].items() if g > 0}
S = len(rel)
docsets = {d: set(t) for d, t in docs.items()}


def rsj(n, s, S, N):
    """Robertson-Sparck Jones weight, natural log, add 1/2 to each cell (IIR eq. 11.21)."""
    return math.log(((s + .5) / (S - s + .5)) / ((n - s + .5) / (N - n - S + s + .5)))


rows = []
for t in terms:
    n = df[t]
    s = sum(1 for d in rel if t in docsets[d])
    p_ml, u_ml = s / S, (n - s) / (N - S)
    p_sm, u_sm = (s + .5) / (S + 1), (n - s + .5) / (N - S + 1)
    c_rel = rsj(n, s, S, N)
    c_none = rsj(n, 0, 0, N)                      # S = s = 0: log((N - n + .5)/(n + .5))
    rows.append(dict(term=t, df=n, s=s, S=S, N=N,
                     cells=[s, n - s, S - s, N - n - S + s],
                     p_ml=p_ml, u_ml=u_ml, p=p_sm, u=u_sm,
                     logodds_p=math.log(p_sm / (1 - p_sm)), logodds_u=math.log((1 - u_sm) / u_sm),
                     c_rel=c_rel, c_none=c_none, idf=math.log(N / n)))

print(f'Query {QID}: {" ".join(terms)}   N = {N}, S = {S} relevant')
print('term        df   s | cells (rel&has, non&has, rel&not, non&not) | p_t     u_t     | c (judged) c (none)  log N/df')
for r in rows:
    print(f"{r['term']:10s} {r['df']:4d} {r['s']:3d} | {r['cells']} | {r['p']:.4f} {r['u']:.4f} | {r['c_rel']:8.3f} {r['c_none']:8.3f} {r['idf']:8.3f}")
    print(f"           ML p {r['p_ml']:.4f} u {r['u_ml']:.4f};  log p/(1-p) {r['logodds_p']:.3f}  log (1-u)/u {r['logodds_u']:.3f}")

# The BIM sees a document only through which query terms it contains: 2^4 patterns.
patterns = []
for bits in itertools.product([1, 0], repeat=len(terms)):
    has = [t for t, b in zip(terms, bits) if b]
    members = [d for d, ts in docsets.items() if all((t in ts) == bool(b) for t, b in zip(terms, bits))]
    nrel = sum(1 for d in members if d in rel)
    w = {r['term']: r for r in rows}
    patterns.append(dict(bits=list(bits), has=has, ndocs=len(members), nrel=nrel,
                         rsv_rel=sum(w[t]['c_rel'] for t in has), rsv_none=sum(w[t]['c_none'] for t in has)))

for key in ('rsv_none', 'rsv_rel'):
    print(f'\nPatterns sorted by {key}:')
    print(' ' + ' '.join(f'{t[:5]:>5s}' for t in terms) + '     RSV  docs  rel  cum.docs cum.rel')
    cd = cr = 0
    for p in sorted(patterns, key=lambda p: -p[key]):
        if p['ndocs'] == 0:
            continue
        cd += p['ndocs']; cr += p['nrel']
        print(' ' + ' '.join(f'{b:5d}' for b in p['bits']) + f" {p[key]:8.3f} {p['ndocs']:5d} {p['nrel']:4d} {cd:8d} {cr:6d}")


def ranking(weights):
    sc = {d: sum(weights[t] for t in terms if t in ts) for d, ts in docsets.items()}
    sc = {d: v for d, v in sc.items() if any(t in docsets[d] for t in terms)}
    return sorted(sc, key=lambda d: (-sc[d], int(d))), sc


out_rank = {}
for key in ('c_none', 'c_rel'):
    order, sc = ranking({r['term']: r[key] for r in rows})
    ranks = sorted(order.index(d) + 1 for d in rel if d in sc)
    # with ties, report the best and worst rank a relevant document could have in its tie group
    ap_ = ap(order, qrels[QID])
    out_rank[key] = dict(ranks=ranks, ap=ap_, retrieved=len(order))
    print(f'\n{key}: {len(order)} documents score > 0 (contain at least one query term); '
          f'ranks of relevant documents (ties broken by docID) {ranks}; AP {ap_:.3f}')

json.dump(dict(qid=QID, terms=terms, N=N, S=S, rows=rows, patterns=patterns, ranks=out_rank),
          open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'bim_example.json'), 'w'), indent=1)

# The article's warm-up before query 185: a hypothetical collection of 1,000 documents and the
# query "tropical fish", with 10 known relevant documents (printed only, not saved).
print('\nWarm-up: N = 1000, S = 10, query "tropical fish"')
print('term       df   s  p_t (ML)  u_t (ML)  c_t judged  c_t none')
for t, n, s in (('tropical', 50, 8), ('fish', 200, 9)):
    print(f'{t:9s} {n:4d} {s:3d}  {s / 10:8.3f}  {(n - s) / 990:8.3f}  {rsj(n, s, 10, 1000):10.3f}  {rsj(n, 0, 0, 1000):8.3f}')

print('\n== Reference pass (Nov 2026)')
W = {r['term']: r for r in rows}

print('RSJ weight = log odds ratio of the smoothed estimates (the S + 1 and N - S + 1 cancel)')
for r in rows:
    p, u = r['p'], r['u']
    assert abs(math.log(p * (1 - u) / (u * (1 - p))) - r['c_rel']) < 1e-12
    assert abs(p / (1 - p) - (r['s'] + .5) / (S - r['s'] + .5)) < 1e-12
    assert abs(u / (1 - u) - (r['df'] - r['s'] + .5) / (N - r['df'] - S + r['s'] + .5)) < 1e-12

print('log((N - df)/df) = log(N/df) + log(1 - df/N)')
for t, exact, approx, gap in (('panel', 3.405, 3.438, -0.033), ('experiment', 1.141, 1.418, -0.277)):
    n = W[t]['df']
    assert abs(math.log((N - n) / n) - (math.log(N / n) + math.log(1 - n / N))) < 1e-12
    assert round(math.log((N - n) / n), 3) == exact and round(math.log(N / n), 3) == approx
    assert round(math.log(1 - n / N), 3) == gap, (t, math.log(1 - n / N))
assert (W['panel']['df'], W['experiment']['df']) == (45, 339)

print('The BIM as Bernoulli naive Bayes: log odds of relevance = constant + RSV, for all 16 patterns')
prior_logodds = math.log(S / (N - S))
const = prior_logodds + sum(math.log((1 - r['p']) / (1 - r['u'])) for r in rows)
for pat in patterns:
    nb = prior_logodds + sum(math.log(W[t]['p'] / W[t]['u']) if b else math.log((1 - W[t]['p']) / (1 - W[t]['u']))
                             for t, b in zip(terms, pat['bits']))
    assert abs(nb - (const + pat['rsv_rel'])) < 1e-10
print(f'   prior log odds {prior_logodds:.3f}; constant {const:.3f}')
full = next(p for p in patterns if all(p['bits']))
none = next(p for p in patterns if not any(p['bits']))
pf = [p for p in patterns if p['has'] == ['panel', 'flutter']][0]
for name, pat in (('all four', full), ('panel+flutter', pf), ('none', none)):
    lo = const + pat['rsv_rel']
    print(f'   {name}: log odds {lo:.3f}, probability {1 / (1 + math.exp(-lo)):.4f}; pattern has {pat["nrel"]} relevant of {pat["ndocs"]}')

print("Greiff's estimate p_t = 1/3 + (2/3) df/N in place of 0.5 (IIR section 11.3.3)")
greiff = {}
for r in rows:
    pg = 1 / 3 + 2 / 3 * r['df'] / N
    greiff[r['term']] = math.log(pg / (1 - pg)) + r['c_none']
    print(f"   {r['term']:10s} p {pg:.3f}  log p/(1-p) {math.log(pg / (1 - pg)):7.3f}  weight {greiff[r['term']]:.3f}  (p = 0.5: {r['c_none']:.3f})")
order_g, sc_g = ranking(greiff)
ranks_g = sorted(order_g.index(d) + 1 for d in rel if d in sc_g)
ap_g = ap(order_g, qrels[QID])
print(f'   ranks of the relevant documents {ranks_g}; AP {ap_g:.3f}')

print('Worked problems')
# 1. Exercise 11.1: the unsmoothed weight from the contingency table
for r in rows[:2]:   # experiment, studi (panel and flutter have s = S, so the unsmoothed weight is infinite)
    s, n = r['s'], r['df']
    p, u = s / S, (n - s) / (N - S)
    assert abs(math.log(p * (1 - u) / (u * (1 - p))) - math.log((s / (S - s)) / ((n - s) / ((N - n) - (S - s))))) < 1e-12
    print(f"   1. {r['term']}: unsmoothed c = {math.log((s / (S - s)) / ((n - s) / ((N - n) - (S - s)))):.3f}")
# 3. a term in none of the 9 relevant abstracts, df = 100
c3 = rsj(100, 0, 9, 1400)
print(f'   3. {0.5 / 9.5:.4f} / {100.5 / 1291.5:.4f} = {(0.5 / 9.5) / (100.5 / 1291.5):.4f}; c = {c3:.3f}; no judgments {rsj(100, 0, 0, 1400):.3f}')
assert round(0.5 / 9.5, 4) == 0.0526 and round(100.5 / 1291.5, 4) == 0.0778
assert round(c3, 3) == -0.391 and round(rsj(100, 0, 0, 1400), 3) == 2.560
# 4. Problem 4: base-10 logarithms, p = 0.5, u = (df + 0.5)/(N + 1)
from cranexp import bim as bim_log10
w10 = {t: math.log10((N - df[t] + .5) / (df[t] + .5)) for t in terms}
print('   4. base-10 weights', {t: round(w, 3) for t, w in w10.items()}, 'sum', round(sum(w10.values()), 3))
assert [round(w10[t], 3) for t in terms] == [0.495, 0.684, 1.474, 1.377] and round(sum(w10.values()), 2) == 4.03
assert [round(greiff[t], 3) for t in terms] == [1.119, 1.364, 2.796, 2.594] and ranks_g == out_rank['c_none']['ranks']
assert [round(1 / 3 + 2 / 3 * W[t]['df'] / N, 3) for t in terms] == [0.495, 0.448, 0.355, 0.360]
assert round(prior_logodds, 3) == -5.041 and round(const, 3) == -11.594
assert round(const + full['rsv_rel'], 3) == 3.082 and round(1 / (1 + math.exp(-(const + full['rsv_rel']))), 3) == 0.956
assert round(const + pf['rsv_rel'], 3) == 1.252 and round(1 / (1 + math.exp(-(const + pf['rsv_rel']))), 3) == 0.778
assert (pf['nrel'], pf['ndocs']) == (4, 12)
assert round(math.log((5 / 4) / (334 / 1057)), 3) == 1.375 and round(math.log((2 / 7) / (238 / 1153)), 3) == 0.325
for t in terms:
    assert abs(w10[t] - W[t]['c_none'] / math.log(10)) < 1e-12
r10 = bim_log10(queries[QID])
assert round(ap(r10, qrels[QID]), 3) == round(out_rank['c_none']['ap'], 3) == 0.659
assert sorted(r10.index(d) + 1 for d in rel) == out_rank['c_none']['ranks'] == [1, 2, 6, 7, 8, 10, 11, 16, 18]
assert len(r10) == 542
# The article's other printed numbers (asserted 2026-12-21, as rounded on the page)
assert [r['cells'] for r in rows] == [[5, 334, 4, 1057], [2, 238, 7, 1153], [9, 36, 0, 1355], [9, 47, 0, 1344]]
assert [r['df'] for r in rows] == [339, 240, 45, 56] and N == 1400 and S == 9
assert [(round(r['p'], 3), round(r['u'], 3), round(r['logodds_p'], 3), round(r['logodds_u'], 3)) for r in rows] == [
    (0.55, 0.24, 0.201, 1.151), (0.25, 0.171, -1.099, 1.576), (0.95, 0.026, 2.944, 3.615), (0.95, 0.034, 2.944, 3.343)]
assert [(round(r['c_rel'], 3), round(r['c_none'], 3)) for r in rows] == [
    (1.352, 1.14), (0.478, 1.574), (6.559, 3.394), (6.287, 3.17)]
assert round(max(r['logodds_u'] - r['c_none'] for r in rows), 2) == 0.22          # "at most 0.22", for panel
assert max(rows, key=lambda r: r['logodds_u'] - r['c_none'])['term'] == 'panel'
assert [round(W[t]['c_rel'] - W[t]['c_none'], 1) for t in ('panel', 'flutter')] == [3.2, 3.1]   # "3.1 to 3.2"
assert round(W['studi']['c_none'] - W['studi']['c_rel'], 1) == 1.1
assert round(45 / 1400, 3) == 0.032
# the pattern table, in the page's order (no-judgment RSV), with counts and both RSVs to two decimals
table = [(('experiment', 'studi', 'panel', 'flutter'), 2, 2, 9.28, 14.68), (('studi', 'panel', 'flutter'), 2, 0, 8.14, 13.32),
         (('experiment', 'panel', 'flutter'), 4, 3, 7.70, 14.20), (('panel', 'flutter'), 12, 4, 6.56, 12.85),
         (('experiment', 'studi', 'panel'), 3, 0, 6.11, 8.39), (('experiment', 'studi', 'flutter'), 4, 0, 5.88, 8.12),
         (('studi', 'panel'), 4, 0, 4.97, 7.04), (('experiment', 'panel'), 6, 0, 4.53, 7.91),
         (('experiment', 'flutter'), 12, 0, 4.31, 7.64), (('panel',), 12, 0, 3.39, 6.56), (('flutter',), 20, 0, 3.17, 6.29),
         (('experiment', 'studi'), 72, 0, 2.71, 1.83), (('studi',), 153, 0, 1.57, 0.48), (('experiment',), 236, 0, 1.14, 1.35),
         ((), 858, 0, 0.0, 0.0)]
nonempty = sorted((p for p in patterns if p['ndocs']), key=lambda p: -p['rsv_none'])
assert [(tuple(p['has']), p['ndocs'], p['nrel'], round(p['rsv_none'], 2), round(p['rsv_rel'], 2)) for p in nonempty] == table
assert len(nonempty) == 15 and [p['has'] for p in patterns if not p['ndocs']] == [['studi', 'flutter']]
assert round(full['rsv_rel'], 3) == 14.676
# with judgments: ranks and average precision
assert out_rank['c_rel']['ranks'] == [1, 2, 4, 5, 6, 10, 11, 16, 18] and round(out_rank['c_rel']['ap'], 3) == 0.736
assert out_rank['c_rel']['retrieved'] == 542
# the warm-up
assert [(round(s / 10, 2), round((n - s) / 990, 3), round(rsj(n, s, 10, 1000), 2), round(rsj(n, 0, 0, 1000), 2))
        for n, s in ((50, 8), (200, 9))] == [(0.8, 0.042, 4.33, 2.94), (0.9, 0.193, 3.27, 1.38)]
# panel and flutter: 20 abstracts with both, 9 relevant, so 11 nonrelevant; independence within the nonrelevant class
# predicts 36 x 47 / 1391 = 1.2; conditional independence predicts about 9 + 1.2 = 10 of the 20; collection-wide 1.8
both = [d for d, ts in docsets.items() if 'panel' in ts and 'flutter' in ts]
assert len(both) == 20 and sum(d in rel for d in both) == 9 and N - S == 1391
assert (W['panel']['df'] - 9, W['flutter']['df'] - 9) == (36, 47)
assert round(36 * 47 / 1391, 1) == 1.2 and round(9 + 36 * 47 / 1391) == 10 and round(45 * 56 / 1400, 1) == 1.8
assert round(20 / (45 * 56 / 1400)) == 11
assert round(math.log(10), 3) == 2.303
print('   article numbers asserted')
print('   all asserts passed')
