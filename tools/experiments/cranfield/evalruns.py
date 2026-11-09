"""A family of twelve Cranfield runs for the retrieval-evaluation articles.

The runs differ in analysis (stemming, stop words) and in ranking model, so that they
behave like the varied systems that contribute to a TREC pool. They are used by
collection_stats.py, pooling.py and significance.py in this directory.

Relevance grades: Cranfield marks 1 = complete answer ... 4 = minimum interest
(cranqrel.readme in the cran.tar.gz that ir_datasets downloads; ir_datasets' own QREL_DEFS
invert the scale). The readme does not define -1, which appears once per query; ir_datasets
labels it "no interest", and it is plausibly the query's base document (see the test-collections
article). Binary measures here count grades 1 to 4 as relevant and -1 as nonrelevant.

Run with a Python that has ir_datasets and nltk, from this directory.
"""
import collections
import math
import re

import ir_datasets
from nltk.stem import PorterStemmer

ds = ir_datasets.load("cranfield")
STOP = set(("a an and are as at be but by for if in into is it no not of on or such that the their "
            "then there these they this to was will with").split())
_stem = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem

RAW_DOCS = {d.doc_id: d.title + " " + d.text for d in ds.docs_iter()}
RAW_QUERIES = {q.query_id: q.text for q in ds.queries_iter()}
QIDS = sorted(RAW_QUERIES, key=int)
QRELS = collections.defaultdict(dict)       # graded, as distributed (-1 kept)
for r in ds.qrels_iter():
    QRELS[r.query_id][r.doc_id] = r.relevance
REL = {q: {d for d, g in QRELS[q].items() if g > 0} for q in QIDS}


def analyzer(stem=True, stop=True):
    def f(text):
        toks = re.findall(r"[a-z0-9]+", text.lower())
        if stop:
            toks = [t for t in toks if t not in STOP]
        return [_stem(t) for t in toks] if stem else toks
    return f


class Index:
    def __init__(self, stem=True, stop=True):
        self.an = analyzer(stem, stop)
        self.docs = {d: self.an(t) for d, t in RAW_DOCS.items()}
        self.N = len(self.docs)
        self.post = collections.defaultdict(dict)
        for d, toks in self.docs.items():
            for t, c in collections.Counter(toks).items():
                self.post[t][d] = c
        self.df = {t: len(p) for t, p in self.post.items()}
        self.cf = {t: sum(p.values()) for t, p in self.post.items()}
        self.dlen = {d: len(t) for d, t in self.docs.items()}
        self.avgdl = sum(self.dlen.values()) / self.N
        self.clen = sum(self.dlen.values())
        self.lnc = {d: math.sqrt(sum((1 + math.log10(c)) ** 2 for c in collections.Counter(t).values())) or 1
                    for d, t in self.docs.items()}

    def q(self, qid):
        return [t for t in self.an(RAW_QUERIES[qid]) if t in self.post]


def _rank(sc, depth=1000):
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))][:depth]


def bm25(ix, q, k1=1.2, b=0.75):
    sc = collections.defaultdict(float)
    for t in q:
        idf = math.log(1 + (ix.N - ix.df[t] + 0.5) / (ix.df[t] + 0.5))
        for d, c in ix.post[t].items():
            sc[d] += idf * c * (k1 + 1) / (c + k1 * (1 - b + b * ix.dlen[d] / ix.avgdl))
    return _rank(sc)


def tfidf(ix, q):
    qtf = collections.Counter(q)
    w = {t: (1 + math.log10(c)) * math.log10(ix.N / ix.df[t]) for t, c in qtf.items()}
    norm = math.sqrt(sum(x * x for x in w.values())) or 1
    sc = collections.defaultdict(float)
    for t, wq in w.items():
        for d, c in ix.post[t].items():
            sc[d] += (1 + math.log10(c)) / ix.lnc[d] * wq / norm
    return _rank(sc)


def bim(ix, q):
    sc = collections.defaultdict(float)
    for t in sorted(set(q)):
        u = (ix.df[t] + 0.5) / (ix.N + 1)
        w = math.log10((1 - u) / u)
        for d in ix.post[t]:
            sc[d] += w
    return _rank(sc)


def ql_dirichlet(ix, q, mu=100):
    # query likelihood with Dirichlet smoothing, scored over documents matching a query term
    cand = sorted(set().union(*(ix.post[t] for t in q)), key=int) if q else []
    sc = {}
    for d in cand:
        s = 0.0
        for t in q:
            p = (ix.post[t].get(d, 0) + mu * ix.cf[t] / ix.clen) / (ix.dlen[d] + mu)
            s += math.log(p)
        sc[d] = s
    return _rank(sc)


def coordination(ix, q):
    # number of distinct query terms matched; a deliberately weak system
    sc = collections.defaultdict(float)
    for t in sorted(set(q)):
        for d in ix.post[t]:
            sc[d] += 1
    return _rank(sc)


def raw_tf(ix, q):
    # sum of raw term frequencies, no idf, no length normalization; also weak
    sc = collections.defaultdict(float)
    for t in q:
        for d, c in ix.post[t].items():
            sc[d] += c
    return _rank(sc)


_IX = {}


def index(stem=True, stop=True):
    key = (stem, stop)
    if key not in _IX:
        _IX[key] = Index(stem, stop)
    return _IX[key]


SYSTEMS = [
    # name, analysis (stem, stop), model
    ("BM25", (True, True), bm25),
    ("BM25 unstemmed", (False, True), bm25),
    ("BM25 b=0", (True, True), lambda ix, q: bm25(ix, q, 1.2, 0.0)),
    ("BM25 k1=3", (True, True), lambda ix, q: bm25(ix, q, 3.0, 0.75)),
    ("BM25 stop words kept", (True, False), bm25),
    ("TF-IDF", (True, True), tfidf),
    ("TF-IDF unstemmed", (False, True), tfidf),
    ("BIM", (True, True), bim),
    ("QL Dirichlet", (True, True), ql_dirichlet),
    ("QL unstemmed", (False, True), ql_dirichlet),
    ("Coordination", (True, True), coordination),
    ("Raw TF", (False, False), raw_tf),
]


def run(name):
    for n, (stem, stop), model in SYSTEMS:
        if n == name:
            ix = index(stem, stop)
            return {q: model(ix, ix.q(q)) for q in QIDS}
    raise KeyError(name)


def all_runs():
    return {n: run(n) for n, _, _ in SYSTEMS}


def ap(rank, rel):
    """Average precision; rel is the set of relevant documents (unretrieved ones count as 0)."""
    if not rel:
        return 0.0
    h = s = 0
    for k, d in enumerate(rank, 1):
        if d in rel:
            h += 1
            s += h / k
    return s / len(rel)


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def map_scores(runs, rel=REL):
    return {n: mean(ap(r[q], rel[q]) for q in QIDS) for n, r in runs.items()}


def kendall_tau(x, y):
    """Kendall's tau-a between two score lists over the same items (no ties expected)."""
    n = len(x)
    c = dd = 0
    for i in range(n):
        for j in range(i + 1, n):
            s = (x[i] - x[j]) * (y[i] - y[j])
            if s > 0:
                c += 1
            elif s < 0:
                dd += 1
    return (c - dd) / (n * (n - 1) / 2)


if __name__ == "__main__":
    runs = all_runs()
    for n, m in sorted(map_scores(runs).items(), key=lambda x: -x[1]):
        print(f"{n:22s} MAP {m:.4f}")
