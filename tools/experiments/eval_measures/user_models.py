"""Numbers for the article user-models-for-retrieval-metrics: precision at k, rank-biased
precision (Moffat and Zobel, 2008), expected reciprocal rank (Chapelle, Metzler, Zhang and
Grinspan, 2009) and average precision (Robertson, 2008) as expectations under models of a user
reading a ranking. Every identity the article derives is asserted here, exactly where it is
exact and by seeded simulation where it is an expectation over simulated users.

    python user_models.py

Needs only the standard library for the hand-sized part; the Cranfield part needs nltk and the
cached Cranfield files (see cranruns.py) and is skipped without them.
"""
import itertools
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measures import ap_list, dcg, err, pr_points, rbp, rbp_residual, stop_probability  # noqa: E402

SEED = 20261116
Q1, R1 = [1, 0, 1, 0, 0, 1, 0, 0, 1, 0], 5          # the worked ranking
Q2, R2 = [0, 1, 0, 0, 1, 0, 0, 1, 0, 0], 3          # the second worked query
GRADED = [3, 2, 3, 0, 1, 2]                          # the graded example of the nDCG article
PS = (0.5, 0.8, 0.95)


def check(name, got, want, tol=5e-4):
    ok = abs(got - want) <= tol
    print(f"  {'ok ' if ok else 'BAD'} {name}: {got:.4f} (article {want})")
    if not ok:
        raise SystemExit(f"mismatch in {name}")


def position_models():
    print("\n== position models: precision at k and the DCG discount")
    # P@k is the chance that a document drawn uniformly from the top k is relevant: by simulation
    rng = random.Random(SEED + 3)
    for k in (5, 10):
        n = 200000
        hit = sum(Q1[rng.randrange(k)] for _ in range(n)) / n
        print(f"  simulated: a uniformly drawn document of the top {k} is relevant {hit:.4f} (P@{k} {sum(Q1[:k]) / k:.1f})")
        assert abs(hit - sum(Q1[:k]) / k) < 0.004
    check("P@5", sum(Q1[:5]) / 5, 0.4)
    check("P@10", sum(Q1[:10]) / 10, 0.4)
    # the DCG discount cannot be normalized over all ranks: log2(i+1) <= i, so the sum of
    # 1/log2(i+1) is at least the harmonic sum, which diverges
    assert all(math.log2(i + 1) <= i for i in range(1, 100001))
    for n in (10, 100, 1000, 10000):
        print(f"  sum of 1/log2(i+1) for i <= {n}: {sum(1 / math.log2(i + 1) for i in range(1, n + 1)):.2f}")
    check("sum of the first 100 discount factors", sum(1 / math.log2(i + 1) for i in range(1, 101)), 20.94, 5e-3)
    check("sum of the first 1,000 discount factors", sum(1 / math.log2(i + 1) for i in range(1, 1001)), 123.09, 5e-3)
    w10 = [1 / math.log2(i + 1) for i in range(1, 11)]
    check("binary DCG@10 of the worked ranking", dcg(Q1), 2.157)
    check("ideal binary DCG@10, five relevant", dcg([1] * 5), 2.948)
    # the DCG@10 reader as continuation probabilities: C(i) = W(i+1)/W(i) = log2(i+1)/log2(i+2)
    for i in range(1, 10):
        assert abs(w10[i] / w10[i - 1] - math.log2(i + 1) / math.log2(i + 2)) < 1e-12
    check("expected depth 1/W(1)", sum(w10) / w10[0], 4.544)
    check("DCG reader leaves after rank 1", 1 - 1 / math.log2(3), 0.369)
    check("DCG reader leaves after rank 9", 1 - math.log2(10) / math.log2(11), 0.040)
    check("sum of the first ten discount factors", sum(w10), 4.544)
    check("share of rank 1 among ten", w10[0] / sum(w10), 0.220)
    check("share of rank 10 among ten", w10[9] / sum(w10), 0.064)
    check("DCG@10 of the worked ranking / sum of ten discounts", dcg(Q1) / sum(w10), 0.475)


def rbp_section():
    print("\n== rank-biased precision")
    rng = random.Random(SEED)
    for p in PS:
        # weights: (1-p) p^(i-1) is a geometric distribution; the first d weights sum to 1 - p^d
        for d in (1, 5, 10, 50):
            assert abs(sum((1 - p) * p ** (i - 1) for i in range(1, d + 1)) - (1 - p ** d)) < 1e-12
        # the residual of a fully judged ranking of depth d is p^d
        assert abs(rbp_residual(Q1, p) - p ** len(Q1)) < 1e-15
        # base value plus residual never exceeds 1, and an all-relevant ranking attains 1 - p^d
        assert rbp(Q1, p) + rbp_residual(Q1, p) <= 1 + 1e-12
        assert abs(rbp([1] * 10, p) - (1 - p ** 10)) < 1e-12
        # best value for a query with R relevant documents: 1 - p^R
        for R in (1, 3, 5):
            assert abs(rbp([1] * R + [0] * 20, p) - (1 - p ** R)) < 1e-12
        print(f"  p = {p}: RBP worked ranking {rbp(Q1, p):.4f}, residual {rbp_residual(Q1, p):.4f}, "
              f"expected documents viewed {1 / (1 - p):.1f}, second query {rbp(Q2, p):.4f}")
    check("RBP p=0.5", rbp(Q1, 0.5), 0.643)
    check("RBP p=0.8", rbp(Q1, 0.8), 0.427)
    check("RBP p=0.95", rbp(Q1, 0.95), 0.167)
    check("residual p=0.5", rbp_residual(Q1, 0.5), 0.001)
    check("residual p=0.8", rbp_residual(Q1, 0.8), 0.107)
    check("residual p=0.95", rbp_residual(Q1, 0.95), 0.599)
    check("sum behind p=0.8", 1 + 0.8 ** 2 + 0.8 ** 5 + 0.8 ** 8, 2.135)
    # the missed fifth relevant document at rank 11 would add (1 - p) p^10
    check("fifth relevant document at rank 11, p=0.8", (1 - 0.8) * 0.8 ** 10, 0.021)
    assert (1 - 0.8) * 0.8 ** 10 <= rbp_residual(Q1, 0.8)
    # ranks 2 and 4 unjudged: residual (1-p)(p + p^3) + p^10
    part = [1, None, 1, None, 0, 1, 0, 0, 1, 0]
    for p in PS:
        assert abs(rbp_residual(part, p) - ((1 - p) * (p + p ** 3) + p ** 10)) < 1e-12
        assert abs(rbp(part, p) - rbp(Q1, p)) < 1e-15
    check("residual with ranks 2 and 4 unjudged, p=0.8", rbp_residual(part, 0.8), 0.370)
    check("upper bound, p=0.8", rbp(part, 0.8) + rbp_residual(part, 0.8), 0.797)
    both = [1, 1, 1, 1, 0, 1, 0, 0, 1, 0]
    check("RBP if both unjudged documents are relevant, p=0.8", rbp(both, 0.8), 0.690, 1e-3)
    assert rbp(part, 0.8) <= rbp(both, 0.8) <= rbp(part, 0.8) + rbp_residual(part, 0.8)
    # moving a relevant document up one place past a nonrelevant one: (1-p)^2 p^(k-2), whatever else is ranked
    for p in PS:
        for k in (3, 6, 9):
            sw = Q1[:]
            sw[k - 2], sw[k - 1] = sw[k - 1], sw[k - 2]
            assert abs(rbp(sw, p) - rbp(Q1, p) - (1 - p) ** 2 * p ** (k - 2)) < 1e-12
    check("gain of moving rank 3 to 2, p=0.8", 0.2 ** 2 * 0.8, 0.032)
    check("gain of moving rank 9 to 8, p=0.8", 0.2 ** 2 * 0.8 ** 7, 0.008)
    # depth at which the residual of a fully judged ranking falls to 0.01
    for p, want in ((0.5, 7), (0.8, 21), (0.95, 90)):
        d = math.ceil(math.log(0.01) / math.log(p))
        assert d == want and p ** d <= 0.01 < p ** (d - 1)
        print(f"  p = {p}: residual <= 0.01 from depth {d} (p^d = {p ** d:.4f})")
    # the ceiling for a query with five relevant documents, and the worked ranking's share of it
    check("ceiling 1 - 0.8^5", 1 - 0.8 ** 5, 0.672)
    check("share of the ceiling", rbp(Q1, 0.8) / (1 - 0.8 ** 5), 0.64, 5e-3)
    check("residual over score at p=0.95", rbp_residual(Q1, 0.95) / rbp(Q1, 0.95), 3.6, 0.05)
    # worked problem 2: depth for a residual of at most 0.05
    for p, want, pd in ((0.5, 5, 0.031), (0.8, 14, 0.044), (0.95, 59, 0.048)):
        d = math.ceil(math.log(0.05) / math.log(p))
        assert d == want and p ** d <= 0.05 < p ** (d - 1)
        check(f"p^d at p={p}", p ** d, pd)
    for p, ratio in ((0.5, 4.32), (0.8, 13.4), (0.95, 58.4)):
        check(f"ln 0.05 / ln p at p={p}", math.log(0.05) / math.log(p), ratio, 5e-2 if ratio > 10 else 5e-3)
    # worked problem 4: residual with ranks 2 and 4 unjudged, for three users
    for p, w, tail, res in ((0.5, 0.313, 0.001, 0.313), (0.8, 0.262, 0.107, 0.370), (0.95, 0.090, 0.599, 0.689)):
        check(f"weight of ranks 2 and 4, p={p}", (1 - p) * (p + p ** 3), w, 6e-4)
        check(f"tail, p={p}", p ** 10, tail)
        check(f"residual, p={p}", rbp_residual(part, p), res, 6e-4)
    # the second query
    check("second query, p=0.8", rbp(Q2, 0.8), 0.284)
    check("second query sum", 0.8 + 0.8 ** 4 + 0.8 ** 7, 1.419)
    check("AP of the second query", ap_list(Q2, R2), 0.425)
    # simulation of the persistence model: 200,000 users per p
    for p in PS:
        n = 200000
        viewed = gain = last_rel = 0
        long_ranking = Q1 + [0] * 2000                      # nothing relevant beyond rank 10
        for _ in range(n):
            i = 1
            while rng.random() < p:
                i += 1
            viewed += i
            gain += sum(long_ranking[:i])
            last_rel += long_ranking[i - 1] if i <= len(long_ranking) else 0
        print(f"  simulated p = {p}: mean documents viewed {viewed / n:.3f} (1/(1-p) = {1 / (1 - p):.1f}), "
              f"relevant seen per document viewed {gain / viewed:.4f}, last document relevant {last_rel / n:.4f}, "
              f"RBP {rbp(Q1, p):.4f}")
        if p == 0.8:
            check("simulated documents viewed, p=0.8", viewed / n, 5.004)
            check("simulated relevant per document viewed, p=0.8", gain / viewed, 0.4268, 5e-5)
            check("simulated share ending on a relevant document, p=0.8", last_rel / n, 0.4271, 5e-5)
        assert abs(viewed / n - 1 / (1 - p)) < 0.02 / (1 - p)
        assert abs(gain / viewed - rbp(Q1, p)) < 0.005
        assert abs(last_rel / n - rbp(Q1, p)) < 0.005


def err_section():
    print("\n== expected reciprocal rank")
    rng = random.Random(SEED + 1)
    check("R(3), g_max = 3", stop_probability(3, 3), 0.875)
    check("R(2), g_max = 3", stop_probability(2, 3), 0.375)
    check("R(1), g_max = 3", stop_probability(1, 3), 0.125)
    # term by term on the graded example, against the article's table
    reach, total = 1.0, 0.0
    table = [(1.000, 0.8750, 0.8750), (0.125, 0.0469, 0.0234), (0.0781, 0.0684, 0.0228),
             (0.0098, 0.0, 0.0), (0.0098, 0.0012, 0.0002), (0.0085, 0.0032, 0.0005)]
    for (r, g), (w_reach, w_stop, w_add) in zip(enumerate(GRADED, 1), table):
        R = stop_probability(g, 3)
        print(f"  rank {r}: grade {g}, R = {R:.3f}, reaches {reach:.5f}, stops here {reach * R:.5f}, adds {reach * R / r:.5f}")
        check(f"reaching rank {r}", reach, w_reach, 5e-5)
        check(f"stopping at rank {r}", reach * R, w_stop, 5e-5)
        check(f"contribution of rank {r}", reach * R / r, w_add, 5e-5)
        total += reach * R / r
        reach *= 1 - R
    print(f"  never satisfied: {reach:.5f}")
    check("ERR of the graded example", err(GRADED, 3), 0.922)
    assert abs(total - err(GRADED, 3)) < 1e-15
    check("never satisfied", reach, 0.0053, 5e-5)
    check("third term", (1 / 8) * (5 / 8) * (7 / 8) / 3, 0.0228, 5e-5)
    # ERR is between 0 and 1 for every ordering of the six documents, and the sorted order is best
    pool = GRADED
    orders = sorted(set(itertools.permutations(pool)))
    vals = {o: err(list(o), 3) for o in orders}
    assert len(orders) == 180 and all(0 <= v <= 1 for v in vals.values())
    best = max(vals, key=vals.get)
    worst = min(vals, key=vals.get)
    assert list(best) == sorted(pool, reverse=True) and list(worst) == sorted(pool)
    print(f"  180 orderings: best {best} {vals[best]:.4f}, worst {worst} {vals[worst]:.4f}")
    check("ERR of the ideal ordering", vals[best], 0.933)
    check("ERR of the worst ordering", vals[worst], 0.289)
    check("ideal ordering minus the graded example's ERR", vals[best] - err(GRADED, 3), 0.011)
    # the adjacent exchange: a higher grade moved above a lower one never lowers ERR
    for o in orders:
        for i in range(5):
            if o[i] < o[i + 1]:
                sw = list(o)
                sw[i], sw[i + 1] = sw[i + 1], sw[i]
                assert err(sw, 3) >= vals[o] - 1e-15
    # the rankings of the nDCG article
    for name, rk, want in (("X", [3, 0, 0, 2, 2, 1], 0.894), ("Y", [2, 2, 1, 3, 0, 0], 0.583),
                           ("U", [1, 1, 1, 3, 0, 0], 0.358), ("V", [3, 0, 1, 1, 1, 0], 0.886)):
        check(f"ERR of {name}", err(rk, 3), want)
    from measures import ndcg_list
    pool2 = [3, 1, 1, 1, 0, 0]
    for name, rk, pl, lin, ex in (("X", [3, 0, 0, 2, 2, 1], pool, 0.699, 0.672), ("Y", [2, 2, 1, 3, 0, 0], pool, 0.708, 0.576),
                                  ("U", [1, 1, 1, 3, 0, 0], pool2, 0.750, 0.601), ("V", [3, 0, 1, 1, 1, 0], pool2, 0.946, 0.971)):
        check(f"nDCG@6 linear of {name}", ndcg_list(rk, pl), lin)
        check(f"nDCG@6 exponential of {name}", ndcg_list(rk, pl, gain='exp'), ex)
    # diminishing returns: the same grade-3 document at rank 3, after two grade-3 documents or after two zeros
    check("grade 3 at rank 3 after 3, 3", (1 / 8) * (1 / 8) * (7 / 8) / 3, 0.0046, 5e-5)
    check("grade 3 at rank 3 after 0, 0", (7 / 8) / 3, 0.2917, 5e-5)
    # binary judgments: with R(relevant) = 1 ERR is reciprocal rank; with g_max = 1 it is not
    for rk in (Q1, Q2, [0, 0, 0, 1], [0, 0, 0]):
        first = next((i for i, r in enumerate(rk, 1) if r), None)
        rr = 1 / first if first else 0.0
        total, reach = 0.0, 1.0
        for i, r in enumerate(rk, 1):
            total += reach * (1.0 if r else 0.0) / i
            reach *= 0.0 if r else 1.0
        assert abs(total - rr) < 1e-15
    check("ERR of the worked ranking, binary, g_max = 1", err(Q1, 1), 0.611)
    check("ERR of the second query, binary, g_max = 1", err(Q2, 1), 0.316)
    # ERR's reader in C/W/L terms, C(i) = 1 - R_i with the gain taken as R_i: the C/W/L score is the
    # expected gain per document inspected, sum R_i S_i / sum S_i with S_i the chance of reaching rank i.
    # It is not ERR once gains are graded (Azzopardi, Mackenzie and Moffat, 2021); with 0/1 gains it is RR.
    def cwl_rate(probs):
        reach, num, den = 1.0, 0.0, 0.0
        for R in probs:
            num += R * reach
            den += reach
            reach *= 1 - R
        return num / den
    check("C/W/L score of ERR's reader, graded example", cwl_rate([stop_probability(g, 3) for g in GRADED]), 0.808)
    check("C/W/L score of ERR's reader, worked ranking, g_max = 1", cwl_rate([stop_probability(g, 1) for g in Q1]), 0.294)
    for rk in (Q1, Q2, [0, 0, 0, 1]):
        first = next(i for i, r in enumerate(rk, 1) if r)
        assert abs(cwl_rate([float(r) for r in rk]) - 1 / first) < 1e-15
    # simulation of the cascade model: the mean reciprocal stopping rank is ERR
    for name, rk, gmax in (("graded example", GRADED, 3), ("worked ranking, binary", Q1, 1), ("V", [3, 0, 1, 1, 1, 0], 3)):
        n = 400000
        acc = 0.0
        stops = []
        for _ in range(n):
            for r, g in enumerate(rk, 1):
                if rng.random() < stop_probability(g, gmax):
                    acc += 1 / r
                    stops.append(r)
                    break
        print(f"  simulated cascade, {name}: mean 1/T {acc / n:.4f} (ERR {err(rk, gmax):.4f}), "
              f"satisfied {len(stops) / n:.4f}, mean stopping rank of the satisfied {statistics.mean(stops):.3f}")
        assert abs(acc / n - err(rk, gmax)) < 0.003
    # expected stopping rank of the satisfied users of the graded example, exactly
    reach, num, den = 1.0, 0.0, 0.0
    for r, g in enumerate(GRADED, 1):
        R = stop_probability(g, 3)
        num += r * reach * R
        den += reach * R
        reach *= 1 - R
    check("mean stopping rank of the satisfied, graded example", num / den, 1.206)
    check("reciprocal of that mean rank", den / num, 0.829)


def ap_section():
    print("\n== average precision under Robertson's model")
    rng = random.Random(SEED + 2)
    pts = pr_points(Q1, R1)
    precs = [p for (k, h, p, rc), r in zip(pts, Q1) if r] + [0.0]     # the unretrieved fifth scores 0
    assert abs(sum(precs) / 5 - ap_list(Q1, R1)) < 1e-15
    n = 200000
    acc = sum(precs[rng.randrange(5)] for _ in range(n)) / n
    print(f"  simulated: mean precision at a uniformly chosen relevant document {acc:.4f} (AP {ap_list(Q1, R1):.4f})")
    assert abs(acc - ap_list(Q1, R1)) < 0.004
    # stopping at the first relevant document gives reciprocal rank; at the last retrieved one, P at its rank
    check("stop at the first relevant document", precs[0], 1.0)
    check("stop at the fourth", precs[3], 0.444)
    # a population that stops at the j-th relevant document with probability proportional to 1/2^j
    w = [1 / 2 ** j for j in range(1, 6)]
    ncp = sum(a * b for a, b in zip(w, precs)) / sum(w)
    check("NCP with stopping weights 1/2, 1/4, ...", ncp, 0.781)
    # the table of the article
    check("AP", ap_list(Q1, R1), 0.522)
    check("binary nDCG@10", dcg(Q1) / dcg([1] * 5), 0.732)


def cranfield_section():
    print("\n== Cranfield (BIM, TF-IDF, BM25; needs nltk and the cached Cranfield files)")
    try:
        from cranruns import Cranfield
        c = Cranfield()
    except Exception as ex:                                  # noqa: BLE001
        print("  skipped:", type(ex).__name__, ex)
        return
    qids = c.qids()
    models = ('BIM', 'TF-IDF', 'BM25')
    gmax = 4
    gain = lambda q, d: (5 - c.raw_qrels[q][d]) if c.raw_qrels[q].get(d, 0) > 0 else 0
    per = {}
    for m in models:
        rows = []
        for q in qids:
            rk = c.ranking(m, q)                              # depth 1000
            grades = [gain(q, d) for d in rk]
            rels = [1 if g else 0 for g in grades]
            R = sum(1 for g in c.qrels[q].values() if g > 0)
            rows.append({
                'AP': ap_list(rels, R),
                **{f'RBP{p}': rbp(rels, p) for p in PS},
                **{f'RBP{p}@10': rbp(rels[:10], p) for p in PS},
                'ERR': err(grades, gmax),
                'ERR@10': err(grades, gmax, 10),
            })
        per[m] = rows
    keys = ['AP'] + [f'RBP{p}' for p in PS] + ['ERR', 'ERR@10']
    means = {m: {k: statistics.mean(r[k] for r in per[m]) for k in per[m][0]} for m in models}
    print("  model   " + "  ".join(f"{k:>8s}" for k in keys))
    for m in models:
        print(f"  {m:7s} " + "  ".join(f"{means[m][k]:8.4f}" for k in keys))
    want = {
        'BIM':    {'AP': 0.220, 'RBP0.5': 0.241, 'RBP0.8': 0.191, 'RBP0.95': 0.102, 'ERR': 0.186, 'ERR@10': 0.174},
        'TF-IDF': {'AP': 0.294, 'RBP0.5': 0.324, 'RBP0.8': 0.259, 'RBP0.95': 0.130, 'ERR': 0.245, 'ERR@10': 0.235},
        'BM25':   {'AP': 0.307, 'RBP0.5': 0.343, 'RBP0.8': 0.268, 'RBP0.95': 0.131, 'ERR': 0.255, 'ERR@10': 0.245},
    }
    for m in models:
        for k in keys:
            check(f"{m} mean {k}", means[m][k], want[m][k], 6e-4)
            assert 0 <= means[m][k] <= 1
    want10 = {'BIM': (0.241, 0.184, 0.072), 'TF-IDF': (0.324, 0.250, 0.097), 'BM25': (0.343, 0.259, 0.100)}
    for m in models:
        for p, w in zip(PS, want10[m]):
            check(f"{m} RBP at depth 10, p={p}", means[m][f'RBP{p}@10'], w, 6e-4)
    # depth-10 evaluation: base value and residual p^10; the full-depth value lies in between
    for m in models:
        for p in PS:
            lo = means[m][f'RBP{p}@10']
            hi = lo + p ** 10
            assert lo - 1e-12 <= means[m][f'RBP{p}'] <= hi + 1e-12
        print(f"  {m}: RBP at depth 10 + residual: " +
              "; ".join(f"p={p}: {means[m][f'RBP{p}@10']:.4f} + {p ** 10:.4f}" for p in PS))
    # every measure orders the three models the same way?
    for k in keys:
        order = sorted(models, key=lambda m: -means[m][k])
        print(f"  order by {k}: {order}")
    # per-query: BM25 against TF-IDF, wins / losses / ties under each measure
    for k in keys:
        d = [a[k] - b[k] for a, b in zip(per['BM25'], per['TF-IDF'])]
        if k == 'RBP0.95':
            assert (sum(x > 1e-12 for x in d), sum(x < -1e-12 for x in d)) == (121, 91)
        if k == 'ERR':
            assert (sum(x > 1e-12 for x in d), sum(x < -1e-12 for x in d)) == (126, 87)
        if k == 'RBP0.5':
            check("BM25 lead over TF-IDF, p=0.5", statistics.mean(d), 0.018)
        if k == 'RBP0.95':
            check("BM25 lead over TF-IDF, p=0.95", statistics.mean(d), 0.002)
        print(f"  BM25 - TF-IDF by {k}: mean {statistics.mean(d):+.4f}, wins {sum(x > 1e-12 for x in d)}, "
              f"losses {sum(x < -1e-12 for x in d)}, ties {sum(abs(x) <= 1e-12 for x in d)}")
    # the stopping probabilities used
    print("  stopping probabilities for Cranfield grades 1..4 (gain 5 - grade, g_max 4):",
          [stop_probability(5 - g, gmax) for g in (1, 2, 3, 4)])
    return means


if __name__ == "__main__":
    position_models()
    rbp_section()
    err_section()
    ap_section()
    cranfield_section()
    print("\nall checks passed")
