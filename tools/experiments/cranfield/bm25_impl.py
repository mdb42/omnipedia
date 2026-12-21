"""Numbers for the implementing-bm25 article.

1. The four Arctic sentences of search-engine-architecture, inverted-index and
   computing-vector-scores, analyzed as there (lowercase, runs of letters, the eight-word stop
   list, the original Porter stemmer in app/porter.py), with the query `arctic climate warming`:
   postings, precomputed IDF and K_d, the accumulators after each query term (term at a time),
   a document-at-a-time pass with upper-bound pruning (top 1), the article's BM25Index class run
   on the same documents, and the original RSJ IDF of the query terms (negative above df = N/2).
2. Cranfield: how many accumulators term-at-a-time scoring creates, and how much a MaxScore-style
   document-at-a-time evaluation (top 10) avoids, checked to return the same top 10.
3. Cranfield: MAP and nDCG@10 of BM25 over a k1 x b grid on all 225 queries (descriptive, not
   tuning; the tuned dev/test split is in cranexp.py). Written to data/bm25_grid.json for the
   figure script tools/figures/implementing-bm25.py.

Run from this directory: python bm25_impl.py
"""
import collections
import json
import math
from pathlib import Path

# ---------------------------------------------------------------- 1. the Arctic sentences
ARCTIC_TEXT = {
    1: 'Arctic sea ice is declining as the climate warms.',
    2: 'A warming climate threatens Arctic seabirds and their food.',
    3: 'Climate models predict warmer winters in Europe.',
    4: 'Seabirds of the Arctic: a field guide.',
}
ARCTIC_STOP = {'a', 'and', 'as', 'in', 'is', 'of', 'the', 'their'}


def analyze(text):
    import re
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'app'))
    from porter import stem  # original Porter algorithm, as the site uses
    return [stem(tok) for tok in re.findall(r'[a-z]+', text.lower()) if tok not in ARCTIC_STOP]


TOY = {d: analyze(text) for d, text in ARCTIC_TEXT.items()}
QUERY = analyze('arctic climate warming')


class BM25Index:
    """The article's implementation (its imports moved inside), run here on the same documents."""

    def __init__(self, docs, k1=1.2, b=0.75):
        """docs: {doc_id: list of analyzed terms}"""
        from collections import Counter, defaultdict
        self.k1, self.b = k1, b
        self.N = len(docs)
        self.postings = defaultdict(list)            # term -> [(doc_id, tf), ...]
        lengths = {}
        for doc_id, terms in docs.items():
            lengths[doc_id] = len(terms)
            for term, tf in Counter(terms).items():
                self.postings[term].append((doc_id, tf))
        avgdl = sum(lengths.values()) / self.N
        # Everything that does not depend on the query is computed once, here.
        self.norm = {d: k1 * (1 - b + b * L / avgdl) for d, L in lengths.items()}
        self.idf = {t: math.log(1 + (self.N - len(p) + 0.5) / (len(p) + 0.5))
                    for t, p in self.postings.items()}

    def search(self, query_terms, k=10):
        import heapq
        from collections import defaultdict
        scores = defaultdict(float)                  # accumulators, term at a time
        for term in query_terms:
            idf = self.idf.get(term)
            if idf is None:
                continue
            for doc_id, tf in self.postings[term]:
                scores[doc_id] += idf * tf * (self.k1 + 1) / (tf + self.norm[doc_id])
        return heapq.nlargest(k, scores.items(), key=lambda item: item[1])


def toy_index(docs, k1=1.2, b=0.75):
    N = len(docs)
    post = collections.defaultdict(list)
    for d in sorted(docs):
        for t, c in collections.Counter(docs[d]).items():
            post[t].append((d, c))
    avgdl = sum(len(v) for v in docs.values()) / N
    K = {d: k1 * (1 - b + b * len(v) / avgdl) for d, v in docs.items()}
    idf = {t: math.log(1 + (N - len(p) + 0.5) / (len(p) + 0.5)) for t, p in post.items()}
    return post, K, idf, avgdl


def contribution(idf, tf, K, k1=1.2):
    return idf * tf * (k1 + 1) / (tf + K)


def toy_report():
    post, K, idf, avgdl = toy_index(TOY)
    q = QUERY
    print("documents:", {d: ' '.join(v) for d, v in TOY.items()}, "lengths", {d: len(v) for d, v in TOY.items()})
    print("query:", q, "all tf = 1:", all(c == 1 for p in post.values() for _, c in p))
    print("avgdl", avgdl, "K", {d: round(v, 4) for d, v in K.items()})
    print("frequency factor tf=1:", {d: round(2.2 / (1 + v), 4) for d, v in K.items()})
    for t in q:
        print(t, "postings", post[t], "idf", round(idf[t], 4), "UB (k1+1)*idf", round(2.2 * idf[t], 4),
              "UB exact", round(max(contribution(idf[t], c, K[d]) for d, c in post[t]), 4))
    acc = collections.defaultdict(float)
    for t in q:
        for d, c in post[t]:
            acc[d] += contribution(idf[t], c, K[d])
        print("after", t, {d: round(v, 4) for d, v in sorted(acc.items())})
    # document at a time, top 1, bound = (k1+1)*idf per term
    ub = {t: 2.2 * idf[t] for t in q}
    theta, best = 0.0, None
    cand = sorted({d for t in q for d, _ in post[t]})
    for d in cand:
        has = [t for t in q if any(x == d for x, _ in post[t])]
        bound = sum(ub[t] for t in has)
        if bound <= theta:
            print(f"doc {d}: terms {has} bound {bound:.4f} <= threshold {theta:.4f}: skipped")
            continue
        s = sum(contribution(idf[t], dict(post[t])[d], K[d]) for t in has)
        print(f"doc {d}: terms {has} bound {bound:.4f} > threshold {theta:.4f}: scored {s:.4f}")
        if s > theta:
            theta, best = s, d
    print("top 1:", best, round(theta, 4))
    # the article's class on the same documents must give the same scores
    res = BM25Index(TOY).search(q)
    print("BM25Index.search:", [(d, round(s, 4)) for d, s in res])
    # the class agrees with the step-by-step trace above, and both with the page's hand calculation
    assert len(res) == len(acc) and all(abs(s - acc[d]) < 1e-12 for d, s in res)
    r4 = lambda x: f"{x:.4f}"
    assert [r4(idf[t]) for t in q] == ["0.3567", "0.3567", "0.6931"] and [len(post[t]) for t in q] == [3, 3, 2]
    assert avgdl == 5.5 and r4(K[1]) == "1.2818" and r4(K[4]) == "0.9545"
    assert r4(2.2 / (1 + K[1])) == "0.9641" and r4(2.2 / (1 + K[4])) == "1.1256"
    assert [r4(2.2 * idf[t]) for t in q] == ["0.7847", "0.7847", "1.5249"] and r4(sum(2.2 * idf[t] for t in q)) == "3.0943"
    assert {d: r4(v) for d, v in acc.items()} == {1: "1.3561", 2: "1.3561", 3: "0.3439", 4: "0.4015"}
    assert r4(contribution(idf["arctic"], 1, K[1]) + contribution(idf["climat"], 1, K[1])) == "0.6878"
    assert [d for d, _ in res] == [1, 2, 4, 3] and best == 1
    N = len(TOY)
    for t in q:
        n = len(post[t])
        print(f"original RSJ IDF of {t}: ln(({N} - {n} + 0.5)/({n} + 0.5)) = "
              f"{math.log((N - n + 0.5) / (n + 0.5)):.4f}")
    rsj = collections.defaultdict(float)
    for t in q:
        w = math.log((N - len(post[t]) + 0.5) / (len(post[t]) + 0.5))
        for d, c in post[t]:
            rsj[d] += contribution(w, c, K[d])
    print("scores with the original RSJ IDF:", {d: round(v, 4) for d, v in sorted(rsj.items(), key=lambda x: -x[1])})
    assert f"{math.log(1.5 / 3.5):.4f}" == "-0.8473" and math.log(2.5 / 2.5) == 0
    assert {d: f"{v:.4f}" for d, v in rsj.items()} == {1: "-1.6338", 2: "-1.6338", 3: "-0.8169", 4: "-0.9537"}

    # rank_bm25 0.2.2, BM25Okapi (rank_bm25.py at that release), transcribed in plain Python: k1 = 1.5,
    # b = 0.75, epsilon = 0.25; raw RSJ IDF; each negative IDF replaced by epsilon times the mean of the raw
    # IDFs over the whole vocabulary (an IDF of exactly 0 is kept); (k1 + 1) in the numerator.
    k1r, br, eps = 1.5, 0.75, 0.25
    vocab_df = collections.Counter(t for d in TOY for t in set(TOY[d]))
    raw = {t: math.log(N - n + 0.5) - math.log(n + 0.5) for t, n in vocab_df.items()}
    mean_idf = sum(raw.values()) / len(raw)
    floor = eps * mean_idf
    rb_idf = {t: (floor if v < 0 else v) for t, v in raw.items()}
    avg_r = sum(len(v) for v in TOY.values()) / N
    rb = {d: sum(rb_idf[t] * TOY[d].count(t) * (k1r + 1) / (TOY[d].count(t) + k1r * (1 - br + br * len(TOY[d]) / avg_r))
                 for t in q) for d in TOY}
    print(f"rank_bm25 0.2.2 BM25Okapi: vocabulary {len(raw)}, mean raw IDF {mean_idf:.4f}, floor {floor:.4f}, "
          f"IDF {({t: round(rb_idf[t], 4) for t in q})}, scores {({d: round(v, 4) for d, v in rb.items()})}")
    assert len(raw) == 16 and f"{mean_idf:.4f}" == "0.5296" and f"{floor:.4f}" == "0.1324"
    assert rb_idf["arctic"] == rb_idf["climat"] == floor and rb_idf["warm"] == 0
    assert {d: f"{v:.4f}" for d, v in rb.items()} == {1: "0.2544", 2: "0.2544", 3: "0.1272", 4: "0.1509"}


# ---------------------------------------------------------------- 2 and 3: Cranfield
def cranfield():
    from cranexp import queries, postings, df, dlen, avgdl, N, qrels, ap, ndcg
    qids = sorted(queries, key=int)

    def idf(t):
        return math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))

    def bm25_scores(q, k1=1.2, b=0.75):
        sc = collections.defaultdict(float)
        for t in q:
            if t not in postings:
                continue
            w = idf(t)
            for d, c in postings[t].items():
                sc[d] += w * c * (k1 + 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
        return sc

    def rank(sc):
        return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]

    # accumulators and postings, term at a time
    accs, posts, qlen = [], [], []
    for q in qids:
        terms = [t for t in queries[q] if t in postings]
        qlen.append(len(terms))
        accs.append(len(bm25_scores(queries[q])))
        posts.append(sum(len(postings[t]) for t in terms))
    accs_s = sorted(accs)
    assert f"{sum(qlen)/len(qlen):.1f}" == "11.9" and f"{sum(posts)/len(posts):.0f}" == "2176"
    assert f"{sum(accs)/len(accs):.0f}" == "969" and accs_s[len(accs)//2] == 1027 and max(accs) == 1359
    print(f"query terms (in vocabulary, repeats counted): mean {sum(qlen)/len(qlen):.2f}")
    print(f"accumulators per query: mean {sum(accs)/len(accs):.1f} median {accs_s[len(accs)//2]} "
          f"max {max(accs)} of {N}; postings per query mean {sum(posts)/len(posts):.1f}")

    # MaxScore-style document at a time, top k = 10
    k1, b, k = 1.2, 0.75, 10
    Kd = {d: k1 * (1 - b + b * dlen[d] / avgdl) for d in dlen}
    full, cands, same = [], [], 0
    for q in qids:
        qtf = collections.Counter(t for t in queries[q] if t in postings)
        terms = list(qtf)
        # exact upper bound of each term's contribution (times its query count)
        ub = {t: qtf[t] * max(idf(t) * c * (k1 + 1) / (c + Kd[d]) for d, c in postings[t].items()) for t in terms}
        order = sorted(terms, key=lambda t: ub[t])            # ascending bound
        prefix = []
        s = 0.0
        for t in order:
            s += ub[t]
            prefix.append(s)
        lists = {t: sorted(postings[t], key=int) for t in terms}
        all_docs = sorted({d for t in terms for d in postings[t]}, key=int)
        heap = []                                             # (score, -int(doc)) min-heap of size k
        import heapq
        theta = 0.0
        n_cand = n_full = 0
        for d in all_docs:
            # non-essential terms: the cheapest prefix whose summed bound cannot beat theta
            ne = 0
            while ne < len(order) and prefix[ne] <= theta:
                ne += 1
            essential = order[ne:]
            if not any(d in postings[t] for t in essential):
                continue                                      # never visited by the essential lists
            n_cand += 1
            score = sum(qtf[t] * idf(t) * postings[t][d] * (k1 + 1) / (postings[t][d] + Kd[d])
                        for t in essential if d in postings[t])
            remaining = prefix[ne - 1] if ne else 0.0
            pruned = False
            for i in range(ne - 1, -1, -1):                   # non-essential, largest bound first
                if score + remaining <= theta:
                    pruned = True
                    break
                t = order[i]
                remaining -= ub[t]
                if d in postings[t]:
                    score += qtf[t] * idf(t) * postings[t][d] * (k1 + 1) / (postings[t][d] + Kd[d])
            if pruned:
                continue
            n_full += 1
            item = (score, -int(d))
            if len(heap) < k:
                heapq.heappush(heap, item)
            elif item > heap[0]:
                heapq.heapreplace(heap, item)
            if len(heap) == k:
                theta = heap[0][0]
        top = [str(-x[1]) for x in sorted(heap, reverse=True)]
        if top == rank(bm25_scores(queries[q]))[:k]:
            same += 1
        cands.append(n_cand)
        full.append(n_full)
    print(f"MaxScore-style top {k}: same top {k} as exhaustive for {same}/{len(qids)} queries; "
          f"candidates mean {sum(cands)/len(cands):.1f}, fully scored mean {sum(full)/len(full):.1f} "
          f"(exhaustive {sum(accs)/len(accs):.1f}); fully scored = {100*sum(full)/sum(accs):.1f}% of exhaustive")

    assert same == len(qids) == 225 and f"{sum(cands)/len(cands):.0f}" == "510" and f"{sum(full)/len(full):.0f}" == "89"
    assert f"{100*sum(full)/sum(accs):.1f}" == "9.2"

    # grid
    k1s = [0.0, 0.3, 0.6, 0.9, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0]
    bs = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0]
    grid_map, grid_ndcg = [], []
    for k1v in k1s:
        rm, rn = [], []
        for bv in bs:
            aps, nds = [], []
            for q in qids:
                r = rank(bm25_scores(queries[q], k1v, bv))[:1000]
                aps.append(ap(r, qrels[q]))
                nds.append(ndcg(r, qrels[q]))
            rm.append(sum(aps) / len(aps))
            rn.append(sum(nds) / len(nds))
        grid_map.append(rm)
        grid_ndcg.append(rn)
        print("k1", k1v, " ".join(f"{x:.3f}" for x in rm))
    best = max((grid_map[i][j], k1s[i], bs[j]) for i in range(len(k1s)) for j in range(len(bs)))
    print("best MAP on all queries", round(best[0], 4), "k1", best[1], "b", best[2],
          "default", round(grid_map[k1s.index(1.2)][bs.index(0.75)], 4),
          "k1=0 (binary)", round(grid_map[0][0], 4), "b=0 at k1=1.2", round(grid_map[k1s.index(1.2)][0], 4),
          "b=1 at k1=1.2", round(grid_map[k1s.index(1.2)][-1], 4))
    bestn = max((grid_ndcg[i][j], k1s[i], bs[j]) for i in range(len(k1s)) for j in range(len(bs)))
    print("best nDCG@10", round(bestn[0], 4), bestn[1:], "default", round(grid_ndcg[k1s.index(1.2)][bs.index(0.75)], 4))
    # Every grid number the implementing-bm25 page prints (and the four the two-poisson-model page quotes)
    r3 = lambda x: f"{x:.3f}"
    at = lambda grid, k, bb: grid[k1s.index(k)][bs.index(bb)]
    assert len(k1s) * len(bs) == 132 and len(k1s) * len(bs) * len(qids) == 29700
    assert r3(at(grid_map, 1.2, 0.75)) == "0.307" and r3(best[0]) == "0.316" and best[1:] == (6.0, 0.75)
    assert best[0] - at(grid_map, 1.2, 0.75) < 0.01
    assert r3(grid_map[0][0]) == "0.225" and len({round(x, 12) for x in grid_map[0]}) == 1
    assert r3(at(grid_map, 1.2, 0.0)) == "0.271" and r3(at(grid_map, 1.2, 1.0)) == "0.303"
    assert f"{at(grid_map, 1.2, 0.75) - grid_map[0][bs.index(0.75)]:.2f}" == "0.08"   # what term frequency is worth
    assert all(grid_map[i][j] > grid_map[0][j] for i in range(1, len(k1s)) for j in range(len(bs)))
    plateau = [at(grid_map, k, bb) for k in k1s if 1.2 <= k <= 6 for bb in bs if 0.5 <= bb <= 0.9]
    assert r3(min(plateau)) == "0.301" and r3(max(plateau)) == "0.316"
    assert r3(at(grid_ndcg, 1.2, 0.75)) == "0.368" and r3(bestn[0]) == "0.380" and bestn[1:] == (6.0, 0.5)
    assert [r3(at(grid_map, 0.3, 0.0)), r3(at(grid_map, 1.2, 0.0)), r3(at(grid_map, 0.3, 0.75)),
            r3(at(grid_map, 1.2, 0.75))] == ["0.252", "0.271", "0.273", "0.307"]   # two-poisson-model
    assert [f"{at(grid_map, k, bb):.4f}" for k, bb in ((0.3, 0.0), (1.2, 0.0), (0.3, 0.75), (1.2, 0.75))] == \
        ["0.2517", "0.2706", "0.2727", "0.3066"]                                   # two-poisson-model
    assert r3(at(grid_map, 6.0, 0.75)) == "0.316" and at(grid_map, 6.0, 0.75) > at(grid_map, 4.0, 0.75)  # still rising at k1 = 6
    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "bm25_grid.json").write_text(json.dumps(
        {"k1": k1s, "b": bs, "map": [[round(x, 4) for x in r] for r in grid_map],
         "ndcg10": [[round(x, 4) for x in r] for r in grid_ndcg]}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    import sys
    toy_report()
    if "reference" not in sys.argv:          # `reference`: the toy report and the block below only
        cranfield()

    print('\n== Reference pass (Nov 2026)')
    import heapq
    close = lambda a, b, tol=5e-5: abs(a - b) < tol

    # --- pruning on nested subsets of Cranfield: does the saving grow with collection size? ---
    def pruning_stats(doc_ids, k=10, k1=1.2, b=0.75):
        """Exhaustive scoring against the MaxScore-style evaluation of cranfield(), on the sub-collection
        doc_ids, with every collection statistic (N, df, average length) recomputed for it."""
        from cranexp import queries, docs
        keep = set(doc_ids)
        post = collections.defaultdict(dict)
        for d in doc_ids:
            for t, c in collections.Counter(docs[d]).items():
                post[t][d] = c
        n = len(doc_ids)
        avg = sum(len(docs[d]) for d in doc_ids) / n
        Kd = {d: k1 * (1 - b + b * len(docs[d]) / avg) for d in doc_ids}
        idf = {t: math.log(1 + (n - len(p) + 0.5) / (len(p) + 0.5)) for t, p in post.items()}
        w = lambda t, d: idf[t] * post[t][d] * (k1 + 1) / (post[t][d] + Kd[d])
        tot_acc = tot_full = tot_cand = same = nq = 0
        for q in sorted(queries, key=int):
            qtf = collections.Counter(t for t in queries[q] if t in post)
            terms = list(qtf)
            if not terms:
                continue
            nq += 1
            exhaustive = collections.defaultdict(float)
            for t in terms:
                for d in post[t]:
                    exhaustive[d] += qtf[t] * w(t, d)
            best = [d for d, _ in sorted(exhaustive.items(), key=lambda x: (-x[1], int(x[0])))][:k]
            ub = {t: qtf[t] * max(w(t, d) for d in post[t]) for t in terms}
            order = sorted(terms, key=lambda t: ub[t])
            prefix, s = [], 0.0
            for t in order:
                s += ub[t]
                prefix.append(s)
            heap, theta, n_cand, n_full = [], 0.0, 0, 0
            for d in sorted(exhaustive, key=int):
                ne = 0
                while ne < len(order) and prefix[ne] <= theta:
                    ne += 1
                essential = order[ne:]
                if not any(d in post[t] for t in essential):
                    continue
                n_cand += 1
                score = sum(qtf[t] * w(t, d) for t in essential if d in post[t])
                remaining = prefix[ne - 1] if ne else 0.0
                pruned = False
                for i in range(ne - 1, -1, -1):
                    if score + remaining <= theta:
                        pruned = True
                        break
                    t = order[i]
                    remaining -= ub[t]
                    if d in post[t]:
                        score += qtf[t] * w(t, d)
                if pruned:
                    continue
                n_full += 1
                item = (score, -int(d))
                if len(heap) < k:
                    heapq.heappush(heap, item)
                elif item > heap[0]:
                    heapq.heapreplace(heap, item)
                if len(heap) == k:
                    theta = heap[0][0]
            same += [str(-x[1]) for x in sorted(heap, reverse=True)] == best
            tot_acc += len(exhaustive)
            tot_full += n_full
            tot_cand += n_cand
        return n, nq, tot_acc / nq, tot_cand / nq, tot_full / nq, same

    from cranexp import docs as _docs
    all_ids = sorted(_docs, key=int)
    print("pruning on nested subsets (documents, queries, mean scored exhaustively, mean candidates, mean completed, "
          "completed as % of exhaustive, same top 10):")
    rows = []
    for size in (175, 350, 700, 1400):
        n, nq, acc, cand, full, same = pruning_stats(all_ids[:size])
        rows.append((n, acc, full, 100 * full / acc))
        print(f"   {n:5d} {nq:4d} {acc:7.1f} {cand:7.1f} {full:6.1f} {100 * full / acc:5.1f}% {same}/{nq}")
        assert same == nq
    assert close(rows[-1][1], 969.3, 0.05) and close(rows[-1][2], 89.2, 0.05) and close(rows[-1][3], 9.2, 0.05)
    assert [f"{r[1]:.1f}" for r in rows] == ["127.2", "253.2", "492.7", "969.3"]
    assert [f"{r[2]:.1f}" for r in rows] == ["44.6", "56.8", "69.5", "89.2"]
    assert [f"{r[3]:.1f}" for r in rows] == ["35.1", "22.4", "14.1", "9.2"]
    steps = [rows[i + 1][2] - rows[i][2] for i in range(3)]          # completed scores added per doubling
    assert 12 <= min(steps) and max(steps) <= 20, steps

    # --- the single-field case of this site's term score (app/search.py, SearchIndex._bm25f) ---
    def site_term_score(idf, tf_by_field, len_by_field, avg_by_field, weights, b, k1=1.2):
        """Transcribed from app/search.py: tf = sum_f w_f * tf_f / (1 - b_f + b_f * len_f / avg_f);
        score = idf * tf / (K1 + tf)."""
        x = sum(weights[f] * tf_by_field[f] / (1 - b[f] + b[f] * len_by_field[f] / avg_by_field[f])
                for f in tf_by_field)
        return idf * x / (k1 + x)

    post, K, idf, avgdl = toy_index(TOY, b=0.5)
    ref = dict(BM25Index(TOY, b=0.5).search(QUERY))
    for d in sorted(TOY):
        s = sum(site_term_score(idf[t], {"body": dict(post[t])[d]}, {"body": len(TOY[d])}, {"body": avgdl},
                                {"body": 1.0}, {"body": 0.5})
                for t in QUERY if d in dict(post[t]))
        print(f"site-form score of document {d}: {s:.4f}; BM25Index with b = 0.5: {ref[d]:.4f}; ratio {ref[d] / s:.4f}")
        assert abs(ref[d] / s - 2.2) < 1e-12

    print("\nWorked problems")
    post, K, idf, avgdl = toy_index(TOY)
    c1 = lambda t, d: contribution(idf[t], dict(post[t])[d], K[d])
    # 1. the query `seabirds climate`
    q2 = analyze("seabirds climate")
    sc = collections.defaultdict(float)
    for t in q2:
        for d, c in post[t]:
            sc[d] += contribution(idf[t], c, K[d])
    print("1. query", q2, "idf", {t: round(idf[t], 4) for t in q2}, "scores", {d: round(v, 4) for d, v in sorted(sc.items())})
    assert q2 == ["seabird", "climat"] and close(idf["seabird"], 0.6931) and close(idf["climat"], 0.3567)
    assert close(sc[1], 0.3439) and close(sc[2], 1.0122) and close(sc[3], 0.3439) and close(sc[4], 0.7802)
    assert close(idf["seabird"] * 2.2 / (1 + K[2]), 0.6683) and close(idf["seabird"] * 2.2 / (1 + K[4]), 0.7802)
    assert close(2.2 / (1 + K[2]), 0.9641) and close(2.2 / (1 + K[4]), 1.1256)
    # 2. document at a time, top 1, with the loose bound (k1 + 1) idf and with the exact bound
    for kind in ("loose", "exact"):
        ub = {t: (2.2 * idf[t] if kind == "loose" else max(contribution(idf[t], c, K[d]) for d, c in post[t])) for t in q2}
        theta, scored, skipped = 0.0, [], []
        for d in sorted({d for t in q2 for d, _ in post[t]}):
            has = [t for t in q2 if d in dict(post[t])]
            bound = sum(ub[t] for t in has)
            if bound <= theta:
                skipped.append((d, round(bound, 4)))
                continue
            s = sum(c1(t, d) for t in has)
            scored.append((d, round(bound, 4), round(s, 4)))
            theta = max(theta, s)
        print(f"2. {kind} bounds {({t: round(v, 4) for t, v in ub.items()})}: scored {scored}, skipped {skipped}")
        want = ({"seabird": "1.5249", "climat": "0.7847"} if kind == "loose" else {"seabird": "0.7802", "climat": "0.3439"})
        assert {t: f"{v:.4f}" for t, v in ub.items()} == want
        assert f"{sum(ub.values()):.4f}" == ("2.3096" if kind == "loose" else "1.1241")
        assert [x[0] for x in scored] == ([1, 2, 4] if kind == "loose" else [1, 2])
        assert [x[0] for x in skipped] == ([3] if kind == "loose" else [3, 4])
    # 3. saturation in document 1: the frequency factor for tf = 1, 2, 3, 10
    fac = {tf: tf * 2.2 / (tf + K[1]) for tf in (1, 2, 3, 10)}
    print("3. frequency factor in a 6-token document:", {tf: round(v, 4) for tf, v in fac.items()},
          "share of 2.2:", {tf: round(v / 2.2, 3) for tf, v in fac.items()})
    assert close(fac[1], 0.9641) and close(fac[2], 1.3407) and close(fac[3], 1.5414) and close(fac[10], 1.9500)
    assert [f"{100 * fac[tf] / 2.2:.1f}" for tf in (1, 2, 3, 10)] == ["43.8", "60.9", "70.1", "88.6"]
    assert f"{100 * fac[1] / 2.2:.0f}" == "44" and f"{100 * (fac[2] - fac[1]) / 2.2:.0f}" == "17"
    # 4. a fifth document changes every stored number
    toy5 = dict(TOY)
    toy5[5] = analyze("Arctic climate report")
    post5, K5, idf5, avg5 = toy_index(toy5)
    sc5 = collections.defaultdict(float)
    for t in QUERY:
        for d, c in post5[t]:
            sc5[d] += contribution(idf5[t], c, K5[d])
    print("4. document 5", toy5[5], "avgdl", avg5, "K", {d: round(v, 4) for d, v in K5.items()},
          "idf", {t: round(idf5[t], 4) for t in QUERY}, "scores", {d: round(v, 4) for d, v in sorted(sc5.items())})
    assert toy5[5] == ["arctic", "climat", "report"] and avg5 == 5.0
    assert close(K5[1], 1.38) and close(K5[4], 1.02) and close(K5[5], 0.84)
    assert close(idf5["arctic"], 0.2877) and close(idf5["warm"], 0.8755)
    assert close(sc5[1], 1.3411) and close(sc5[2], 1.3411) and close(sc5[3], 0.2659) and close(sc5[4], 0.3133) and close(sc5[5], 0.6879)
    assert (len(post5["arctic"]), len(post5["climat"]), len(post5["warm"]), len(toy5)) == (4, 4, 2, 5)
    assert close(2.2 / (1 + K5[1]), 0.9244) and close(2.2 / (1 + K5[4]), 1.0891) and close(2.2 / (1 + K5[5]), 1.1957)
    assert close(idf5["climat"], 0.2877) and sorted(sc5, key=lambda d_: (-sc5[d_], d_)) == [1, 2, 5, 4, 3]
    assert close(ref[1], 1.3725) and close(ref[3], 0.3480) and close(ref[4], 0.3853) and close(ref[1] / 2.2, 0.6238)
    assert close(ref[2], 1.3725) and f"{ref[3] / 2.2:.4f}" == "0.1582" and f"{ref[4] / 2.2:.4f}" == "0.1752"
    print("bm25_impl.py: all asserts passed")
