"""Numbers for the rank-fusion article.

Fuses three rankers of the Cranfield experiments (cranexp.py, lm_example.py), each run on all 225 Cranfield queries with the text
analysis of cranexp.py and cut at 1,000 documents:

    BM25      cranexp.bm25, k1 = 1.2, b = 0.75
    QL        lm_example.ql_dirichlet, mu = 200 (the value the development half chose there)
    TF-IDF    cranexp.tfidf, lnc.ltc with cosine normalization (the vector space run)

Each ranker is re-scored here so that the scores are available, and the ranking from those
scores is asserted equal to the ranking the ranker's own function returns.

Fusion methods: CombSUM and CombMNZ (Fox and Shaw 1994) on raw scores and on scores normalized
to [0, 1] by each run's minimum and maximum (Lee 1997); the Borda count; reciprocal rank fusion
with k = 60 (Cormack, Clarke and Buttcher 2009). Reports MAP over the top 1,000 and nDCG@10,
paired randomization tests against BM25 (20,000 trials, seed 1, cranexp.randtest), and the same
measures on the test half of cranexp's seeded split (random.Random(7)).

Everything is deterministic: there is no sampling except the seeded randomization test and split.
Sections 1 and 2 (constructed examples) need no data.

Run from this directory with a Python that has ir_datasets and nltk: python rank_fusion.py
"""
import collections
import itertools
import math
import random

K_RRF = 60
DEPTH = 1000


# ---------------------------------------------------------------- fusion methods
def ranks_of(run):
    """run: list of documents, best first -> {doc: rank starting at 1}."""
    return {d: i for i, d in enumerate(run, 1)}


def minmax(scores):
    lo, hi = min(scores.values()), max(scores.values())
    return {d: (s - lo) / (hi - lo) if hi > lo else 1.0 for d, s in scores.items()}


def comb_sum(score_lists):
    out = collections.defaultdict(float)
    for sc in score_lists:
        for d, s in sc.items():
            out[d] += s
    return dict(out)


def comb_mnz(score_lists):
    tot = comb_sum(score_lists)
    return {d: tot[d] * sum(1 for sc in score_lists if d in sc) for d in tot}


def rrf(runs, k=K_RRF):
    out = collections.defaultdict(float)
    for run in runs:
        for d, r in ranks_of(run).items():
            out[d] += 1.0 / (k + r)
    return dict(out)


def borda(runs):
    """Borda count over the pool of all documents any run retrieved (n of them). A run gives its
    document at rank r the points n - r + 1; the documents it did not retrieve share its
    remaining points equally."""
    pool = set().union(*map(set, runs))
    n = len(pool)
    out = dict.fromkeys(pool, 0.0)
    for run in runs:
        for d, r in ranks_of(run).items():
            out[d] += n - r + 1
        missing = n - len(run)
        if missing:
            share = sum(range(1, missing + 1)) / missing     # points 1 .. missing, averaged
            for d in pool - set(run):
                out[d] += share
    return out


def order(scores):
    """Rank by decreasing fused score; ties by document number (as in the other Cranfield scripts)."""
    return [d for d, _ in sorted(scores.items(), key=lambda x: (-x[1], int(x[0]) if str(x[0]).isdigit() else str(x[0])))]


# ---------------------------------------------------------------- 1. constructed example
def constructed():
    print('1. Constructed example: three runs over documents x, y, z')
    A = {'x': 10.0, 'y': 9.0, 'z': 0.0}
    B = {'x': 10.0, 'y': 9.0, 'z': 0.0}
    C = {'y': 10.0, 'x': 1.0, 'z': 0.0}
    runs = [order(s) for s in (A, B, C)]
    assert runs == [['x', 'y', 'z'], ['x', 'y', 'z'], ['y', 'x', 'z']]
    norm = [minmax(s) for s in (A, B, C)]
    cs = comb_sum(norm)
    print('   min-max normalized:', [{d: round(v, 3) for d, v in s.items()} for s in norm])
    print('   CombSUM', {d: round(v, 3) for d, v in cs.items()}, '->', order(cs))
    rr = rrf(runs)
    print('   RRF    ', {d: round(v, 5) for d, v in rr.items()}, '->', order(rr))
    assert order(cs) == ['y', 'x', 'z'] and order(rr) == ['x', 'y', 'z']
    assert [round(cs[d], 1) for d in 'xyz'] == [2.1, 2.8, 0.0]
    assert [round(rr[d], 5) for d in 'xyz'] == [0.04892, 0.04865, 0.04762]
    assert abs(rr['x'] - (2 / 61 + 1 / 62)) < 1e-15 and abs(rr['y'] - (2 / 62 + 1 / 61)) < 1e-15 and abs(rr['z'] - 3 / 63) < 1e-15
    bo = borda(runs)
    assert bo == {'x': 8.0, 'y': 7.0, 'z': 3.0}
    print('   Borda  ', bo, '->', order(bo))

    # a strictly increasing rescaling of run C's scores: s -> s ** 0.05
    C2 = {d: s ** 0.05 for d, s in C.items()}
    assert order(C2) == order(C)                       # same ranking, so every rank-based method is unchanged
    norm2 = [minmax(s) for s in (A, B, C2)]
    cs2 = comb_sum(norm2)
    print('   run C rescaled by s^0.05:', {d: round(v, 3) for d, v in C2.items()}, 'normalized', {d: round(v, 3) for d, v in norm2[2].items()})
    print('   CombSUM after rescaling', {d: round(v, 3) for d, v in cs2.items()}, '->', order(cs2))
    assert [round(C2[d], 3) for d in 'yxz'] == [1.122, 1.0, 0.0] and round(norm2[2]['x'], 3) == 0.891
    assert [round(cs2[d], 3) for d in 'xyz'] == [2.891, 2.8, 0.0] and order(cs2) == ['x', 'y', 'z']
    assert order(rrf([order(s) for s in (A, B, C2)])) == order(rr) and borda([order(s) for s in (A, B, C2)]) == bo
    # raw scores: dividing one run's scores by 100 changes raw CombSUM
    raw = comb_sum([A, B, C]); raw_small = comb_sum([A, B, {d: s / 100 for d, s in C.items()}])
    print('   raw CombSUM', raw, '->', order(raw), '; with run C divided by 100', {d: round(v, 2) for d, v in raw_small.items()}, '->', order(raw_small))
    assert order(raw) == ['y', 'x', 'z'] and raw == {'x': 21.0, 'y': 28.0, 'z': 0.0}
    assert order(raw_small) == ['x', 'y', 'z'] and [round(raw_small[d], 2) for d in 'xyz'] == [20.01, 18.1, 0.0]
    # CombMNZ = CombSUM when every run retrieves every document (all counts equal)
    assert order(comb_mnz(norm)) == order(cs) and all(abs(comb_mnz(norm)[d] - 3 * cs[d]) < 1e-12 for d in cs)

    print('   invariance of the rank-based methods under random strictly increasing rescalings (seed 790)')
    rng = random.Random(790)
    changed = 0
    for _ in range(2000):
        docs_ = list(range(8))
        sl = [{d: rng.random() for d in docs_} for _ in range(3)]
        p = [rng.uniform(0.05, 20) for _ in range(3)]
        sl2 = [{d: s ** pw for d, s in sc.items()} for sc, pw in zip(sl, p)]
        r1, r2 = [order(s) for s in sl], [order(s) for s in sl2]
        assert r1 == r2 and order(rrf(r1)) == order(rrf(r2)) and order(borda(r1)) == order(borda(r2))
        if order(comb_sum([minmax(s) for s in sl])) != order(comb_sum([minmax(s) for s in sl2])):
            changed += 1
    print(f'   CombSUM (min-max) ranking changed in {changed} of 2000 trials; RRF and Borda in 0')
    assert changed > 0
    return changed


# ---------------------------------------------------------------- 2. properties of RRF
def rrf_properties():
    print('\n2. Reciprocal rank fusion with k = 60: sizes of the contributions')
    for r in (1, 2, 10, 100, 1000):
        print(f'   rank {r:4d}: 1/(60 + r) = {1 / (60 + r):.5f}   (k = 0: {1 / r:.5f})')
    assert [round(1 / (60 + r), 5) for r in (1, 2, 10, 100, 1000)] == [0.01639, 0.01613, 0.01429, 0.00625, 0.00094]
    assert round((1 / 61) / (1 / 70), 2) == 1.15
    # a document ranked r in two runs beats a document ranked first in one run and unretrieved in the other iff r < k + 2
    for k in (0, 10, 60):
        best = max(r for r in range(1, 5000) if 2 / (k + r) > 1 / (k + 1))
        assert best == k + 1, (k, best)
        assert abs(2 / (k + k + 2) - 1 / (k + 1)) < 1e-15           # equality exactly at r = k + 2
    print('   two runs agreeing on rank r beat one run\'s rank 1 exactly when r <= k + 1: r <= 61 for k = 60; for k = 0 never '
          '(r >= 2 because the other document holds rank 1, and r = 2 ties)')
    assert not any(2 / r > 1 / 1 for r in range(2, 200)) and all(2 / (60 + r) > 1 / 61 for r in range(2, 62))
    # m runs agreeing on rank r against one run's rank 1: r < m (k + 1) - k
    for m, k in ((3, 60), (2, 60), (3, 0)):
        best = max(r for r in range(1, 5000) if m / (k + r) > 1 / (k + 1))
        assert best == m * (k + 1) - k - 1
    # Condorcet cycle (the voting paradox): three rankings with no pairwise-majority winner
    prof = [['a', 'b', 'c'], ['b', 'c', 'a'], ['c', 'a', 'b']]
    def beats(u, v): return sum(1 for r in prof if r.index(u) < r.index(v)) > len(prof) / 2
    assert beats('a', 'b') and beats('b', 'c') and beats('c', 'a')
    rr = rrf(prof)
    assert len({round(v, 12) for v in rr.values()}) == 1 and len(set(borda(prof).values())) == 1
    print('   voting paradox profile: a beats b, b beats c, c beats a (2 to 1 each); RRF and Borda tie all three')


# ---------------------------------------------------------------- 3. Cranfield
def cranfield():
    from cranexp import (N, queries, qrels, postings, df, dlen, avgdl, lnc_len, bm25, tfidf, ap, ndcg, mean, randtest)
    from lm_example import ql_dirichlet, pc

    MU = 200.0

    def s_bm25(q, k1=1.2, b=0.75):
        sc = collections.defaultdict(float)
        for t in q:
            if t not in postings: continue
            idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
            for d, c in postings[t].items():
                sc[d] += idf * c * (k1 + 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
        return sc

    def s_tfidf(q):
        qtf = collections.Counter(t for t in q if t in postings)
        w = {t: (1 + math.log10(c)) * math.log10(N / df[t]) for t, c in qtf.items()}
        norm = math.sqrt(sum(x * x for x in w.values())) or 1
        sc = collections.defaultdict(float)
        for t, wq in w.items():
            for d, c in postings[t].items():
                sc[d] += (1 + math.log10(c)) / lnc_len[d] * wq / norm
        return sc

    def s_ql(q, mu=MU):
        qtf = collections.Counter(t for t in q if t in postings)
        n = sum(qtf.values())
        sc = collections.defaultdict(float)
        for t, c in qtf.items():
            for d, tf in postings[t].items():
                sc[d] += c * math.log(1 + tf / (mu * pc[t]))
        for d in sc:
            sc[d] += n * math.log(mu / (dlen[d] + mu))
        return sc

    INPUTS = [('BM25', s_bm25, bm25), ('QL', s_ql, lambda q: ql_dirichlet(q, MU)), ('TF-IDF', s_tfidf, tfidf)]
    qids = sorted(queries, key=int)
    assert len(qids) == 225

    print('\n3. Cranfield: inputs (each cut at 1,000 documents), re-scored and checked against the original rankers')
    scores, runs = {}, {}
    for name, sfn, rfn in INPUTS:
        scores[name], runs[name] = {}, {}
        for q in qids:
            sc = sfn(queries[q])
            r = order(sc)[:DEPTH]
            assert r == rfn(queries[q])[:DEPTH], (name, q)
            runs[name][q] = r
            scores[name][q] = {d: sc[d] for d in r}
    names = [n for n, _, _ in INPUTS]

    def fuse(method, q, use=names):
        rl = [runs[n][q] for n in use]
        sl = [scores[n][q] for n in use]
        if method == 'CombSUM raw': return comb_sum(sl)
        if method == 'CombMNZ raw': return comb_mnz(sl)
        if method == 'CombSUM': return comb_sum([minmax(s) for s in sl])
        if method == 'CombMNZ': return comb_mnz([minmax(s) for s in sl])
        if method == 'Borda': return borda(rl)
        if method == 'RRF': return rrf(rl)
        raise ValueError(method)

    METHODS = ['CombSUM raw', 'CombMNZ raw', 'CombSUM', 'CombMNZ', 'Borda', 'RRF']
    final = {n: runs[n] for n in names}
    for m in METHODS:
        final[m] = {q: order(fuse(m, q))[:DEPTH] for q in qids}
    final['RRF BM25+QL'] = {q: order(fuse('RRF', q, ['BM25', 'QL']))[:DEPTH] for q in qids}
    final['RRF BM25+TF-IDF'] = {q: order(fuse('RRF', q, ['BM25', 'TF-IDF']))[:DEPTH] for q in qids}
    final['CombSUM BM25+TF-IDF'] = {q: order(fuse('CombSUM', q, ['BM25', 'TF-IDF']))[:DEPTH] for q in qids}

    rng = random.Random(7); sh = qids[:]; rng.shuffle(sh)           # the split of cranexp.py
    test = sorted(sh[112:], key=int)
    apq = {m: {q: ap(final[m][q], qrels[q]) for q in qids} for m in final}
    ndq = {m: {q: ndcg(final[m][q], qrels[q]) for q in qids} for m in final}
    res = {}
    print(f'   {"run":20s}  MAP    nDCG@10 | test half MAP  nDCG@10 | vs BM25: MAP diff, better, worse, p')
    for m in final:
        a = [apq[m][q] for q in qids]; base = [apq['BM25'][q] for q in qids]
        w = sum(1 for x, y in zip(base, a) if y > x + 1e-12); l = sum(1 for x, y in zip(base, a) if y < x - 1e-12)
        p = randtest(base, a) if m != 'BM25' else float('nan')
        res[m] = dict(map=mean(a), ndcg=mean(list(ndq[m].values())), tmap=mean([apq[m][q] for q in test]),
                      tndcg=mean([ndq[m][q] for q in test]), diff=mean(a) - mean(base), w=w, l=l, p=p)
        print(f'   {m:20s}  {res[m]["map"]:.3f}  {res[m]["ndcg"]:.3f}   |   {res[m]["tmap"]:.3f}      {res[m]["tndcg"]:.3f}  | '
              f'{res[m]["diff"]:+.3f}  {w:3d} {l:3d}  {p:.4f}')

    # how often the three cut runs retrieve exactly the same documents, and whether CombSUM and CombMNZ then differ
    same = [q for q in qids if len({frozenset(runs[n][q]) for n in names}) == 1]
    eq_same = sum(1 for q in same if final['CombSUM'][q] == final['CombMNZ'][q])
    eq_other = sum(1 for q in qids if q not in same and final['CombSUM'][q] == final['CombMNZ'][q])
    full = sum(1 for q in qids if q not in same and all(len(runs[n][q]) == DEPTH for n in names))
    print(f'   identical retrieved sets on {len(same)} of {len(qids)} queries (CombSUM = CombMNZ order on {eq_same} of them); '
          f'on the other {len(qids) - len(same)}: every run is cut at {DEPTH} on {full}, same fused order on {eq_other}')
    setcounts = (len(same), eq_same, len(qids) - len(same), full, eq_other)
    # sensitivity of RRF to k
    print('   RRF over the three inputs, by k:', end='')
    ks = {}
    for k in (0, 1, 10, 30, 60, 100, 500):
        ks[k] = mean([ap(order(rrf([runs[n][q] for n in names], k))[:DEPTH], qrels[q]) for q in qids])
        print(f'  k={k}: {ks[k]:.3f}', end='')
    print()

    # overlap (Lee 1997): share of each pair's relevant and nonrelevant documents in the top 100 that both runs retrieve
    print('   overlap in the top 100 of two runs, summed over queries: 2 * common / (n1 + n2)')
    ov = {}
    for a, b in itertools.combinations(names, 2):
        cr = cn = r1 = r2 = n1 = n2 = 0
        for q in qids:
            rel = {d for d, g in qrels[q].items() if g > 0}
            A, B = set(runs[a][q][:100]), set(runs[b][q][:100])
            cr += len(A & B & rel); cn += len((A & B) - rel)
            r1 += len(A & rel); r2 += len(B & rel); n1 += len(A - rel); n2 += len(B - rel)
        ov[(a, b)] = (2 * cr / (r1 + r2), 2 * cn / (n1 + n2))
        print(f'      {a:6s} and {b:6s}: relevant overlap {ov[(a, b)][0]:.3f}, nonrelevant overlap {ov[(a, b)][1]:.3f}')

    # query 185, the running example of the Cranfield pages
    q = '185'
    rel = sorted((d for d, g in qrels[q].items() if g > 0), key=int)
    print(f'\n   query 185: ranks of the {len(rel)} relevant abstracts, and average precision')
    for m in names + ['CombSUM', 'CombMNZ', 'Borda', 'RRF']:
        r = final[m][q]
        print(f'      {m:8s} AP {apq[m][q]:.3f}  ranks {sorted(r.index(d) + 1 for d in rel)}  top 6 {r[:6]}')
    rr = fuse('RRF', q)
    print('      RRF by hand (ranks in BM25, QL, TF-IDF; score):')
    hand = {}
    for d in final['RRF'][q][:8] + ['390']:
        rk = [runs[n][q].index(d) + 1 for n in names]
        hand[d] = (rk, rr[d])
        print(f'        abstract {d:>4s} {"R" if d in rel else " "} ranks {rk}  sum 1/(60 + r) = {rr[d]:.5f}  fused rank {final["RRF"][q].index(d) + 1}')
        assert abs(rr[d] - sum(1 / (60 + x) for x in rk)) < 1e-15
    cs = fuse('CombSUM', q)
    nm = {n: minmax(scores[n][q]) for n in names}
    for d in ('856', '390', '859'):
        print(f'        CombSUM abstract {d}: raw scores {[round(scores[n][q][d], 3) for n in names]}, normalized '
              f'{[round(nm[n][d], 3) for n in names]}, sum {cs[d]:.3f}, fused rank {final["CombSUM"][q].index(d) + 1}')
    print('      score ranges of the three runs for query 185 (min, max over the retrieved documents):',
          {n: (round(min(scores[n][q].values()), 3), round(max(scores[n][q].values()), 3)) for n in names})
    # Condorcet fusion for the pair 766, 1008 (Montague and Aslam 2002, Theorem 2): if no chain of
    # pairwise majorities leads from 1008 back to 766, the two are in different strongly connected
    # components of the majority graph, and every order Condorcet-fuse can return puts 766 first.
    cpos = [{d: i for i, d in enumerate(runs[n][q])} for n in names]
    cpool = sorted(cpos[0], key=int)
    assert all(set(p) == set(cpool) for p in cpos)          # the three runs retrieve the same abstracts
    def cbeats(u, v): return sum(1 for p in cpos if p[u] < p[v]) >= 2
    assert cbeats('766', '1008')
    seen, stack = {'1008'}, ['1008']
    while stack:
        u = stack.pop()
        for v in cpool:
            if v not in seen and cbeats(u, v):
                seen.add(v); stack.append(v)
    assert '766' not in seen
    print(f'      Condorcet, query 185: 766 beats 1008 by 2 runs to 1, and no chain of majorities leads from 1008 '
          f'to 766 (1008 reaches {len(seen) - 1} of the other {len(cpool) - 1} abstracts), so Condorcet-fuse ranks 766 above 1008')
    return res, ks, ov, hand, apq, final, runs, scores, names, qrels, setcounts


def worked_problems():
    print('\n4. Worked problems')
    # Problem 1: two runs, five documents
    r1 = {'a': 12.0, 'b': 9.0, 'c': 6.0, 'd': 3.0}
    r2 = {'c': 0.9, 'a': 0.5, 'e': 0.4, 'b': 0.1}
    n1, n2 = minmax(r1), minmax(r2)
    assert [round(n1[d], 3) for d in 'abcd'] == [1.0, 0.667, 0.333, 0.0] and [round(n2[d], 3) for d in 'caeb'] == [1.0, 0.5, 0.375, 0.0]
    cs, mz = comb_sum([n1, n2]), comb_mnz([n1, n2])
    assert [round(cs[d], 3) for d in 'abcde'] == [1.5, 0.667, 1.333, 0.0, 0.375]
    assert [round(mz[d], 3) for d in 'abcde'] == [3.0, 1.333, 2.667, 0.0, 0.375]
    rr = rrf([order(r1), order(r2)])
    assert [round(rr[d], 5) for d in 'abcde'] == [0.03252, 0.03175, 0.03227, 0.01562, 0.01587]
    assert abs(rr['d'] - 0.015625) < 1e-15
    bo = borda([order(r1), order(r2)])
    assert bo == {'a': 9.0, 'b': 6.0, 'c': 8.0, 'd': 3.0, 'e': 4.0}
    for s in (cs, mz, rr, bo):
        assert order(s) == ['a', 'c', 'b', 'e', 'd']
    print('   1. CombSUM', {d: round(v, 3) for d, v in sorted(cs.items())}, 'RRF', {d: round(v, 5) for d, v in sorted(rr.items())}, 'Borda', dict(sorted(bo.items())))
    # Problem 2: agreement against one first place
    assert 2 / 100 > 1 / 61 and 2 / 40 < 1 and round(2 / 100, 4) == 0.02 and round(1 / 61, 5) == 0.01639
    assert 2 / (60 + 61) > 1 / 61 and abs(2 / (60 + 62) - 1 / 61) < 1e-15 and 2 / (60 + 63) < 1 / 61
    assert 3 / (60 + 122) > 1 / 61 and abs(3 / (60 + 123) - 1 / 61) < 1e-15
    # Problem 3: CombMNZ against CombSUM
    u = [{'u': 1.0, 'v': 0.45, 'w': 0.0}, {'x': 1.0, 'v': 0.45, 'y': 0.0}]
    assert all(minmax(s) == s for s in u)             # both runs are already min-max normalized
    assert order(comb_sum(u))[0] == 'u' and order(comb_mnz(u))[0] == 'v'
    assert round(comb_sum(u)['v'], 2) == 0.9 and round(comb_mnz(u)['v'], 2) == 1.8 and comb_mnz(u)['u'] == 1.0
    # Problem 4: abstracts 1008 and 766 of query 185
    s1008 = 2 / 66 + 1 / 62; s766 = 2 / 63 + 1 / 69
    assert round(s1008, 5) == 0.04643 and round(s766, 5) == 0.04624
    assert round(2 * (1 / 63 - 1 / 66), 5) == 0.00144 and round(1 / 62 - 1 / 69, 5) == 0.00164
    print('   all asserts passed')


if __name__ == '__main__':
    changed = constructed()
    assert changed == 1981
    rrf_properties()
    worked_problems()
    res, ks, ov, hand, apq, final, runs, scores, names, qrels, setcounts = cranfield()
    print('   set counts', setcounts, 'CombSUM/CombMNZ MAP', res['CombSUM']['map'], res['CombMNZ']['map'], 'nDCG', res['CombSUM']['ndcg'], res['CombMNZ']['ndcg'])
    assert setcounts[:4] == (102, 102, 123, 123), setcounts
    assert all(len(runs[n]['185']) == 542 and set(runs[n]['185']) == set(runs['BM25']['185']) for n in names)

    # the numbers the article quotes
    R3 = lambda x: round(x, 3)
    table = {m: (R3(v['map']), R3(v['ndcg']), R3(v['tmap']), R3(v['tndcg'])) for m, v in res.items()}
    assert table == {
        'BM25': (0.307, 0.368, 0.297, 0.347), 'QL': (0.284, 0.350, 0.284, 0.338), 'TF-IDF': (0.294, 0.356, 0.289, 0.341),
        'CombSUM raw': (0.301, 0.364, 0.295, 0.345), 'CombMNZ raw': (0.301, 0.364, 0.295, 0.345),
        'CombSUM': (0.299, 0.362, 0.293, 0.348), 'CombMNZ': (0.299, 0.362, 0.293, 0.348),
        'Borda': (0.296, 0.360, 0.288, 0.343), 'RRF': (0.298, 0.362, 0.290, 0.344),
        'RRF BM25+QL': (0.299, 0.362, 0.296, 0.348), 'RRF BM25+TF-IDF': (0.300, 0.362, 0.290, 0.342),
        'CombSUM BM25+TF-IDF': (0.306, 0.368, 0.302, 0.355)}, table
    assert (res['RRF']['w'], res['RRF']['l'], round(res['RRF']['p'], 3)) == (85, 122, 0.008)
    assert (res['CombSUM']['w'], res['CombSUM']['l'], round(res['CombSUM']['p'], 3)) == (87, 122, 0.081)
    assert (res['Borda']['w'], res['Borda']['l'], round(res['Borda']['p'], 3)) == (88, 121, 0.002)
    assert (res['CombSUM BM25+TF-IDF']['w'], res['CombSUM BM25+TF-IDF']['l'], round(res['CombSUM BM25+TF-IDF']['p'], 2)) == (101, 109, 0.97)
    assert all(v['map'] < res['BM25']['map'] for m, v in res.items() if m != 'BM25')
    assert all(v['map'] > res['QL']['map'] for m, v in res.items() if m not in ('BM25', 'QL', 'TF-IDF'))
    assert {k: R3(v) for k, v in ks.items()} == {0: 0.301, 1: 0.302, 10: 0.300, 30: 0.299, 60: 0.298, 100: 0.299, 500: 0.299}
    assert {k: (R3(a), R3(b)) for k, (a, b) in ov.items()} == {('BM25', 'QL'): (0.930, 0.722), ('BM25', 'TF-IDF'): (0.965, 0.867),
                                                               ('QL', 'TF-IDF'): (0.951, 0.803)}
    q = '185'
    assert {m: R3(apq[m][q]) for m in ('BM25', 'QL', 'TF-IDF', 'CombSUM', 'CombMNZ', 'Borda', 'RRF')} == {
        'BM25': 0.784, 'QL': 0.774, 'TF-IDF': 0.624, 'CombSUM': 0.761, 'CombMNZ': 0.761, 'Borda': 0.769, 'RRF': 0.791}
    assert final['RRF'][q][:7] == ['856', '857', '1008', '766', '390', '858', '864']
    assert hand['856'][0] == [1, 1, 3] and hand['864'][0] == [8, 11, 1] and hand['1008'][0] == [6, 6, 2] and hand['766'][0] == [3, 3, 9]
    assert hand['390'][0] == [4, 5, 6] and [round(hand[d][1], 5) for d in ('856', '864', '390')] == [0.04866, 0.04518, 0.04616]
    assert [R3(scores[n][q]['856']) for n in names] == [18.038, 9.373, 0.326] and [R3(scores[n][q]['390']) for n in names] == [14.681, 5.745, 0.297]
    assert {n: (R3(min(scores[n][q].values())), R3(max(scores[n][q].values()))) for n in names} == {
        'BM25': (0.767, 18.038), 'QL': (-3.092, 9.373), 'TF-IDF': (0.017, 0.369)}
    assert runs['TF-IDF'][q][0] == '864' and final['CombSUM'][q].index('390') + 1 == 4 and final['CombSUM'][q].index('859') + 1 == 12
    assert len(runs['BM25'][q]) == 542
    print('\nall asserts passed')
