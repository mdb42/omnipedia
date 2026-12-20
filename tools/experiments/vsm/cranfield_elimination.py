"""Index elimination on Cranfield: skip low-IDF query terms and measure what it saves and costs.

Term-at-a-time lnc.ltc scoring of all 225 queries. For each IDF threshold, query terms whose
IDF (log10 N/df) is below it are skipped. Reported, as medians over queries and as totals:
accumulators created, postings read, overlap of the top 10 with the exact top 10, and MAP.
No randomness.
"""
import collections
import math
import statistics

from cranfield import average_precision, load

DOCS, QUERIES, QRELS = load()
N = len(DOCS)
POST = collections.defaultdict(dict)
for d, terms in DOCS.items():
    for t, c in collections.Counter(terms).items():
        POST[t][d] = c
DF = {t: len(p) for t, p in POST.items()}
LNC_LEN = {d: math.sqrt(sum((1 + math.log10(x)) ** 2 for x in collections.Counter(t).values())) or 1.0
           for d, t in DOCS.items()}


def score(q, min_idf=0.0):
    qtf = collections.Counter(t for t in q if t in POST)
    w = {t: (1 + math.log10(c)) * math.log10(N / DF[t]) for t, c in qtf.items()}
    norm = math.sqrt(sum(x * x for x in w.values())) or 1.0
    acc, read = collections.defaultdict(float), 0
    for t, wq in w.items():
        if math.log10(N / DF[t]) < min_idf:
            continue
        for d, c in POST[t].items():
            acc[d] += (1 + math.log10(c)) / LNC_LEN[d] * wq / norm
            read += 1
    return sorted(acc, key=lambda d: (-acc[d], int(d))), len(acc), read


def main():
    exact = {q: score(t)[0] for q, t in QUERIES.items()}
    print(f'{N} documents, {len(QUERIES)} queries; median query length '
          f'{statistics.median(len(set(t)) for t in QUERIES.values())} distinct terms')
    print('min idf | median accumulators | total postings read | median top-10 overlap | MAP')
    assert len(DOCS) == 1400 and len(QUERIES) == 225
    assert statistics.median(len(set(t)) for t in QUERIES.values()) == 11
    rows = {}
    for th in (0.0, 0.5, 0.75, 1.0, 1.25, 1.5):
        accs, reads, overlap, aps = [], 0, [], []
        for q, t in QUERIES.items():
            r, a, n = score(t, th)
            accs.append(a)
            reads += n
            overlap.append(len(set(r[:10]) & set(exact[q][:10])))
            aps.append(average_precision(r[:1000], QRELS.get(q, {})))
        print(f'  {th:4.2f} | {statistics.median(accs):6.0f} | {reads:7d} | {statistics.median(overlap):4.1f} '
              f'(mean {statistics.mean(overlap):.2f}) | {statistics.mean(aps):.4f}')
        rows[th] = (statistics.median(accs), reads, statistics.median(overlap), statistics.mean(aps))
    # The index-elimination table of the page, as printed there
    table = [(th, f'{rows[th][0]:.0f}', rows[th][1], f'{rows[th][2]:.0f}', f'{rows[th][3]:.3f}')
             for th in (0.0, 0.5, 0.75, 1.0, 1.5)]
    assert table == [(0.0, '1027', 465318, '10', '0.294'),
                     (0.5, '816', 322731, '9', '0.287'),
                     (0.75, '563', 182094, '8', '0.281'),
                     (1.0, '276', 78779, '6', '0.234'),
                     (1.5, '47', 13191, '3', '0.140')], table
    assert f'{rows[0.0][3]:.4f}' == '0.2941' and f'{rows[0.5][3]:.4f}' == '0.2872'
    assert round(rows[0.0][3] - rows[0.5][3], 3) == 0.007          # "cost 0.007 of it"
    assert round(1027 / 1400, 3) == 0.734                           # "nearly three-quarters"
    assert round(1 - 322731 / 465318, 3) == 0.306                   # "cuts the postings read by about a third"
    assert round(78779 / 465318, 3) == 0.169                        # "about a sixth"
    assert round(10 ** -0.5, 3) == 0.316 and round(math.log10(3), 3) == 0.477   # IDF 0.5: about a third
    assert round(math.log10(10), 3) == 1.0                          # IDF 1.0: a tenth
    print('idf of a term in a fraction f of documents: f=1/3 ->', f'{math.log10(3):.3f}',
          ' f=1/10 -> 1.000, f=1/30 ->', f'{math.log10(30):.3f}')


def reference_pass():
    """Champion lists and cluster pruning (Manning, Raghavan and Schutze 2008, sections 7.1.3
    and 7.1.6) on the same collection, scoring and queries as main().

    Champion lists: for each term, the r documents with the largest lnc weight for it (ties by
    docID); a query scores only the union of its terms' champion lists, with their exact scores.
    Cluster pruning: sqrt(N) rounded = 37 leaders drawn at random; every other document follows
    the leader nearest to it by cosine of lnc vectors (b1 = 1); a query is compared with the 37
    leaders and then scores the leaders' groups nearest to it (b2 = 1, 2, 4, 8 groups). The leaders
    are random, so each setting is run with 30 seeds (790 .. 819) and the median and the
    quartiles over seeds are reported.
    """
    import random

    import numpy as np

    print('\n== Reference pass (Nov 2026)')
    ids = sorted(DOCS, key=int)
    col = {d: i for i, d in enumerate(ids)}
    terms = sorted(POST)
    row = {t: i for i, t in enumerate(terms)}
    D = np.zeros((len(ids), len(terms)))
    for t, p in POST.items():
        for d, c in p.items():
            D[col[d], row[t]] = (1 + math.log10(c)) / LNC_LEN[d]
    qids = list(QUERIES)
    Q = np.zeros((len(qids), len(terms)))
    for i, q in enumerate(qids):
        for t, c in collections.Counter(t for t in QUERIES[q] if t in POST).items():
            Q[i, row[t]] = (1 + math.log10(c)) * math.log10(N / DF[t])
        Q[i] /= np.linalg.norm(Q[i]) or 1.0
    S = Q @ D.T                                           # exact lnc.ltc scores, 225 x 1400

    def rank(i, allowed=None):
        s = S[i]
        cand = np.flatnonzero(s > 0) if allowed is None else np.array(sorted(a for a in allowed if s[a] > 0), int)
        order = cand[np.lexsort((cand, -s[cand]))]
        return [ids[j] for j in order]

    exact = {q: rank(i) for i, q in enumerate(qids)}
    m0 = statistics.mean(average_precision(exact[q][:1000], QRELS.get(q, {})) for q in qids)
    # the matrix form reproduces the term-at-a-time scores of main()
    for q in qids[:25]:
        assert exact[q][:10] == score(QUERIES[q])[0][:10], q
    print(f'exact, matrix form: MAP {m0:.4f}')
    assert f'{m0:.4f}' == '0.2941'

    def evaluate(allowed_of):
        n_scored, overlap, aps = [], [], []
        for i, q in enumerate(qids):
            allowed = allowed_of(i)
            r = rank(i, allowed)
            n_scored.append(len(allowed))
            overlap.append(len(set(r[:10]) & set(exact[q][:10])))
            aps.append(average_precision(r[:1000], QRELS.get(q, {})))
        return statistics.median(n_scored), statistics.median(overlap), statistics.mean(overlap), statistics.mean(aps)

    print('champion lists: r | median documents scored | median top-10 overlap (mean) | MAP')
    champ_rows = {}
    for r in (10, 25, 50, 100, 200):
        champ = {}
        for t in terms:
            w = D[:, row[t]]
            nz = np.flatnonzero(w)
            champ[t] = set(nz[np.lexsort((nz, -w[nz]))][:r].tolist())
        res = evaluate(lambda i: set().union(*[champ[t] for t in set(QUERIES[qids[i]]) if t in champ]))
        champ_rows[r] = res
        print(f'  {r:4d} | {res[0]:6.0f} | {res[1]:4.1f} ({res[2]:.2f}) | {res[3]:.4f}')
    assert [f'{champ_rows[r][0]:.0f} {champ_rows[r][1]:.0f} {champ_rows[r][3]:.3f}' for r in (10, 25, 50, 100)] == CHAMPION_EXPECTED, \
        [f'{champ_rows[r][0]:.0f} {champ_rows[r][1]:.0f} {champ_rows[r][3]:.3f}' for r in (10, 25, 50, 100)]
    assert [f'{champ_rows[r][2]:.2f}' for r in (10, 25, 50, 100)] == ['6.97', '9.16', '9.89', '10.00']
    assert f'{champ_rows[50][3]:.4f}' == '0.2874' and round(m0 - champ_rows[50][3], 3) == 0.007

    n_leaders = round(math.sqrt(N))
    assert n_leaders == 37
    print(f'cluster pruning: {n_leaders} leaders, 30 seeds; median [quartiles] over seeds')
    print('  b2 | documents compared (leaders + followers), median over queries | mean top-10 overlap | MAP')
    cp = {}
    for b2 in (1, 2, 4, 8):
        runs = []
        for seed in range(790, 820):
            rng = random.Random(seed)
            leaders = np.array(sorted(rng.sample(range(len(ids)), n_leaders)))
            near = np.argmax(D @ D[leaders].T, axis=1)            # nearest leader of every document
            near[leaders] = np.arange(n_leaders)                    # a leader leads its own group
            groups = [set(np.flatnonzero(near == g).tolist()) for g in range(n_leaders)]
            lead_scores = S[:, leaders]

            def allowed_of(i):
                best = np.lexsort((leaders, -lead_scores[i]))[:b2]
                return set().union(*[groups[g] for g in best])
            med, _, ov, m = evaluate(allowed_of)
            runs.append((med + n_leaders, ov, m))
        qs = [statistics.quantiles([r[k] for r in runs], n=4) for k in range(3)]
        cp[b2] = qs
        print(f'  {b2} | {qs[0][1]:.0f} [{qs[0][0]:.0f}, {qs[0][2]:.0f}] | {qs[1][1]:.2f} [{qs[1][0]:.2f}, {qs[1][2]:.2f}] '
              f'| {qs[2][1]:.3f} [{qs[2][0]:.3f}, {qs[2][2]:.3f}]')
    got = [f'{cp[b][0][1]:.0f} {cp[b][1][1]:.2f} {cp[b][2][1]:.3f}' for b in (1, 2, 4, 8)]
    assert got == CLUSTER_EXPECTED, got
    quart = [f'{cp[b][0][1]:.0f} [{cp[b][0][0]:.0f}, {cp[b][0][2]:.0f}] | {cp[b][1][1]:.2f} [{cp[b][1][0]:.2f}, {cp[b][1][2]:.2f}] '
             f'| {cp[b][2][1]:.3f} [{cp[b][2][0]:.3f}, {cp[b][2][2]:.3f}]' for b in (1, 2, 4, 8)]
    assert quart == ['72 [68, 78] | 2.27 [2.17, 2.34] | 0.105 [0.094, 0.110]',
                     '113 [109, 122] | 3.42 [3.27, 3.58] | 0.140 [0.127, 0.152]',
                     '209 [199, 221] | 4.85 [4.69, 5.01] | 0.181 [0.174, 0.192]',
                     '402 [387, 416] | 6.52 [6.34, 6.69] | 0.223 [0.214, 0.232]'], quart

    # Worked problems: expected heap replacements for J scores in random order, K = 10
    for J, K in ((1027, 10), (10 ** 6, 10)):
        e = K * sum(1 / j for j in range(K + 1, J + 1))
        print(f'heap: J = {J}, K = {K}: expected replacements K (H_J - H_K) = {e:.1f}; K ln(J/K) = {K * math.log(J / K):.1f}')
    assert f'{10 * sum(1 / j for j in range(11, 1028)):.1f}' == '45.8'
    assert f'{10 * sum(1 / j for j in range(11, 10 ** 6 + 1)):.1f}' == '114.6'
    assert f'{10 * math.log(1027 / 10):.1f}' == '46.3' and f'{10 * math.log(10 ** 6 / 10):.1f}' == '115.1'


CHAMPION_EXPECTED = ['93 7 0.223', '216 10 0.268', '375 10 0.287', '597 10 0.293']
CLUSTER_EXPECTED = ['72 2.27 0.105', '113 3.42 0.140', '209 4.85 0.181', '402 6.52 0.223']


if __name__ == '__main__':
    main()
    reference_pass()
