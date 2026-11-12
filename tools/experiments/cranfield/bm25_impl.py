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
    print("BM25Index.search:", [(d, round(s, 4)) for d, s in res],
          "agrees:", all(abs(s - acc[d]) < 1e-12 for d, s in res) and len(res) == len(acc))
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
    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "bm25_grid.json").write_text(json.dumps(
        {"k1": k1s, "b": bs, "map": [[round(x, 4) for x in r] for r in grid_map],
         "ndcg10": [[round(x, 4) for x in r] for r in grid_ndcg]}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    toy_report()
    cranfield()
