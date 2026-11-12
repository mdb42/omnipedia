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
