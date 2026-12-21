import math, re, random, collections, json, os
import ir_datasets
from nltk.stem import PorterStemmer

ds = ir_datasets.load("cranfield")
STOP = set("a an and are as at be but by for if in into is it no not of on or such that the their then there these they this to was will with".split())
stem = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem
def analyze(text):
    return [stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]

docs = {d.doc_id: analyze(d.title + " " + d.text) for d in ds.docs_iter()}
queries = {q.query_id: analyze(q.text) for q in ds.queries_iter()}
qrels = collections.defaultdict(dict)
for r in ds.qrels_iter():
    qrels[r.query_id][r.doc_id] = max(r.relevance, 0)
N = len(docs)
postings = collections.defaultdict(dict)
for d, terms in docs.items():
    for t, c in collections.Counter(terms).items():
        postings[t][d] = c
df = {t: len(p) for t, p in postings.items()}
dlen = {d: len(t) for d, t in docs.items()}
avgdl = sum(dlen.values()) / N
lnc_len = {d: math.sqrt(sum((1 + math.log10(c)) ** 2 for c in collections.Counter(t).values())) or 1 for d, t in docs.items()}

def boolean_and(q):
    terms = set(q)
    if not terms or any(t not in postings for t in terms): return []
    s = set.intersection(*(set(postings[t]) for t in terms))
    return sorted(s, key=int)

def tfidf(q):
    qtf = collections.Counter(t for t in q if t in postings)
    w = {t: (1 + math.log10(c)) * math.log10(N / df[t]) for t, c in qtf.items()}
    norm = math.sqrt(sum(x * x for x in w.values())) or 1
    sc = collections.defaultdict(float)
    for t, wq in w.items():
        for d, c in postings[t].items():
            sc[d] += (1 + math.log10(c)) / lnc_len[d] * wq / norm
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]

def bim(q):
    sc = collections.defaultdict(float)
    for t in sorted(set(q)):   # fixed order: summing in set order made ties depend on the hash seed
        if t not in postings: continue
        u = (df[t] + 0.5) / (N + 1)
        w = math.log10(0.5 * (1 - u) / (0.5 * u))
        for d in postings[t]:
            sc[d] += w
    # BIM scores are sums of a few term weights, so different term sets can give mathematically equal
    # scores that differ in the last bit; rounding makes such ties fall to the document number, as intended.
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-round(x[1], 9), int(x[0])))]

def bm25(q, k1=1.2, b=0.75):
    sc = collections.defaultdict(float)
    for t in q:  # repeated query terms count again, as in Lucene
        if t not in postings: continue
        idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
        for d, c in postings[t].items():
            sc[d] += idf * c * (k1 + 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]

def ap(rank, judged):
    R = sum(1 for g in judged.values() if g > 0)
    h = s = 0
    for k, d in enumerate(rank, 1):
        if judged.get(d, 0) > 0: h += 1; s += h / k
    return s / R if R else 0
def p_at(rank, judged, k=10): return sum(1 for d in rank[:k] if judged.get(d, 0) > 0) / k
def gain(grade):
    # Cranfield grades run 1 (complete answer) to 4 (minimum interest). The readme does not
    # define -1; it is treated as judged nonrelevant (see the test-collections article).
    return 5 - grade if grade > 0 else 0
def ndcg(rank, judged, k=10):
    dcg = sum(gain(judged.get(d, 0)) / math.log2(i + 1) for i, d in enumerate(rank[:k], 1))
    ideal = sorted((gain(g) for g in judged.values()), reverse=True)[:k]
    idcg = sum(g / math.log2(i + 1) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg else 0

def run(model, qids):
    res = {}
    for q in qids:
        r = model(queries[q])[:1000]
        res[q] = (ap(r, qrels[q]), p_at(r, qrels[q]), ndcg(r, qrels[q]), len(r))
    return res

def mean(xs): return sum(xs) / len(xs)
def randtest(a, b, trials=20000, seed=1):
    """Two-sided paired randomization (sign-flip) test of mean(b - a) = 0, trials random assignments.
    Monte Carlo p-value (b + 1)/(B + 1): b of the B sampled sign assignments are at least as extreme as
    the observed one, which is counted as one more sample (Theorem 6 of the library article
    permutation-tests; b/B is not a valid p-value and can be exactly 0)."""
    rng = random.Random(seed); d = [y - x for x, y in zip(a, b)]; obs = abs(mean(d)); c = 0
    for _ in range(trials):
        if abs(mean([x if rng.random() < .5 else -x for x in d])) >= obs - 1e-12: c += 1
    return (c + 1) / (trials + 1)

if __name__ == "__main__":
    qids = sorted(queries, key=int)
    print("docs", N, "queries", len(qids), "avgdl", round(avgdl, 1), "vocab", len(postings),
          "mean rel/query", round(mean([sum(1 for g in qrels[q].values() if g > 0) for q in qids]), 2))
    results = {}
    for name, m in [("Boolean AND", boolean_and), ("TF-IDF (lnc.ltc)", tfidf), ("BIM (no relevance info)", bim), ("BM25 (k1=1.2, b=0.75)", bm25)]:
        r = run(m, qids); results[name] = r
        empty = sum(1 for v in r.values() if v[3] == 0)
        print(f"{name:26s} MAP {mean([v[0] for v in r.values()]):.3f}  P@10 {mean([v[1] for v in r.values()]):.3f}  nDCG@10 {mean([v[2] for v in r.values()]):.3f}  empty {empty}")
    names = list(results)
    for a, b in [(1, 3), (2, 3), (1, 2)]:
        A = [results[names[a]][q][0] for q in qids]; B = [results[names[b]][q][0] for q in qids]
        wins = sum(1 for x, y in zip(A, B) if y > x); losses = sum(1 for x, y in zip(A, B) if y < x)
        print(names[b], "vs", names[a], "MAP diff", round(mean(B) - mean(A), 3), "p", randtest(A, B), "wins/losses", wins, losses)
    # tuning on dev, testing on test
    rng = random.Random(7); sh = qids[:]; rng.shuffle(sh); dev, test = sorted(sh[:112], key=int), sorted(sh[112:], key=int)
    best = None
    for k1 in [0.3, 0.6, 0.9, 1.2, 1.5, 2.0, 3.0]:
        for b in [0.0, 0.25, 0.5, 0.75, 1.0]:
            m = mean([v[0] for v in run(lambda q: bm25(q, k1, b), dev).values()])
            if best is None or m > best[0]: best = (m, k1, b)
    print("best on dev", best)
    d_test = mean([v[0] for v in run(bm25, test).values()])
    t_test = mean([v[0] for v in run(lambda q: bm25(q, best[1], best[2]), test).values()])
    t_dev_default = mean([v[0] for v in run(bm25, dev).values()])
    print("dev default", round(t_dev_default, 3), "dev tuned", round(best[0], 3), "test default", round(d_test, 3), "test tuned", round(t_test, 3))

    # TF-IDF on the same test half, against tuned and default BM25 (paired randomization test as above)
    T_tf = [results[names[1]][q][0] for q in test]
    T_tuned = [v[0] for v in run(lambda q: bm25(q, best[1], best[2]), test).values()]
    T_def = [v[0] for v in run(bm25, test).values()]
    p_tuned, p_def = randtest(T_tf, T_tuned), randtest(T_tf, T_def)
    print(f"test half: TF-IDF {mean(T_tf):.4f}, tuned BM25 {mean(T_tuned):.4f} (p {p_tuned:.4f}), "
          f"default BM25 {mean(T_def):.4f} (p {p_def:.4f})")

    # document lengths after analysis
    nonempty = [x for x in dlen.values() if x > 0]
    print("documents empty after analysis", N - len(nonempty), "shortest nonempty", min(nonempty), "longest", max(nonempty))

    # --- asserts: the numbers the library pages take from this script, as they print them ---
    assert (N, len(qids), round(avgdl, 1), len(postings)) == (1400, 225, 111.6, 4803) and round(avgdl, 2) == 111.65
    assert round(mean([sum(1 for g in qrels[q].values() if g > 0) for q in qids]), 1) == 7.2
    assert (N - len(nonempty), min(nonempty), max(nonempty)) == (2, 19, 414)
    table = {name: tuple(f"{mean([v[i] for v in r.values()]):.3f}" for i in range(3)) + (sum(1 for v in r.values() if v[3] == 0),)
             for name, r in results.items()}
    assert table == {"Boolean AND": ("0.010", "0.006", "0.013", 216), "TF-IDF (lnc.ltc)": ("0.294", "0.228", "0.356", 0),
                     "BIM (no relevance info)": ("0.220", "0.172", "0.268", 0),
                     "BM25 (k1=1.2, b=0.75)": ("0.307", "0.234", "0.368", 0)}, table
    pairs = {}
    for a, b in [(1, 3), (2, 3), (1, 2)]:
        A = [results[names[a]][q][0] for q in qids]; B = [results[names[b]][q][0] for q in qids]
        pairs[(a, b)] = (f"{mean(B) - mean(A):+.3f}", sum(1 for x, y in zip(A, B) if y > x),
                         sum(1 for x, y in zip(A, B) if y < x), randtest(A, B))
    assert pairs[(1, 3)][:3] == ("+0.012", 129, 84) and round(pairs[(1, 3)][3], 3) == 0.075        # BM25 over TF-IDF
    assert pairs[(2, 3)][:3] == ("+0.086", 192, 25) and pairs[(2, 3)][3] == 1 / 20001               # BM25 over the BIM
    assert pairs[(1, 2)][:3] == ("-0.074", 51, 166) and pairs[(1, 2)][3] == 1 / 20001               # TF-IDF over the BIM: +0.074, 166 to 51
    assert (len(dev), len(test)) == (112, 113) and best[1:] == (1.5, 0.75)
    assert [f"{x:.3f}" for x in (t_dev_default, best[0], d_test, t_test)] == ["0.316", "0.320", "0.297", "0.300"]
    assert f"{best[0] - t_dev_default:.3f}" == "0.004" and f"{t_test - d_test:.3f}" == "0.003"
    assert f"{mean(T_tf):.4f}" == "0.2886" and f"{mean(T_tuned):.4f}" == "0.3002" and round(p_tuned, 2) == 0.25
    assert f"{mean(T_def):.4f}" == "0.2974" and round(p_def, 2) == 0.41
    print("all asserts passed")
