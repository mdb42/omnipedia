"""Cranfield runs for the Retrieval Evaluation articles.

Reproduces the BIM, TF-IDF (lnc.ltc) and BM25 runs of tools/experiments/cranfield/cranexp.py
(same analyzer, same formulas, same tie-break by ascending numeric docno) and returns the
scores as well as the rankings, so that tie-breaking conventions can be compared.

The collection is read with ir_datasets if it is installed; otherwise from the files that
ir_datasets caches (IR_DATASETS_HOME, default ~/.ir_datasets/cranfield), parsed the same way:
queries are numbered 1..225 in file order, which is how the qrels refer to them.
"""
import collections
import math
import os
import re
from pathlib import Path

from nltk.stem import PorterStemmer

STOP = set("a an and are as at be but by for if in into is it no not of on or such that the their then "
           "there these they this to was will with".split())
_stem = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem


def analyze(text):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP]


def _fields(block):
    out, key = {}, None
    for line in block.split('\n'):
        m = re.match(r'^\.([TAWB])\s*$', line)
        if m:
            key = m.group(1); out.setdefault(key, [])   # docs 576 and 578 repeat .W; ir_datasets appends
        elif key:
            out[key].append(line)
    return {k: '\n'.join(v).strip() for k, v in out.items()}


def load():
    """Returns docs {id: (title, text)}, queries {id: text}, qrels {qid: {docid: grade}} (raw grades)."""
    try:
        import ir_datasets
        ds = ir_datasets.load('cranfield')
        docs = {d.doc_id: (d.title, d.text) for d in ds.docs_iter()}
        queries = {q.query_id: q.text for q in ds.queries_iter()}
        qrels = collections.defaultdict(dict)
        for r in ds.qrels_iter():
            qrels[r.query_id][r.doc_id] = r.relevance
        return docs, queries, dict(qrels)
    except ImportError:
        pass
    home = Path(os.environ.get('IR_DATASETS_HOME', Path.home() / '.ir_datasets')) / 'cranfield'
    raw = (home / 'docs.txt').read_text(encoding='utf-8', errors='replace')
    docs = {}
    for block in re.split(r'^\.I ', raw, flags=re.M)[1:]:
        did, rest = block.split('\n', 1)
        f = _fields(rest)
        docs[did.strip()] = (f.get('T', ''), f.get('W', ''))
    rawq = (home / 'queries.txt').read_text(encoding='utf-8', errors='replace')
    queries = {}
    for i, block in enumerate(re.split(r'^\.I ', rawq, flags=re.M)[1:], 1):
        queries[str(i)] = _fields(block.split('\n', 1)[1]).get('W', '')
    qrels = collections.defaultdict(dict)
    for line in (home / 'qrels.txt').read_text().split('\n'):
        p = line.split()
        if len(p) >= 3:
            qrels[p[0]][p[1]] = int(p[2])
    return docs, queries, dict(qrels)


class Cranfield:
    def __init__(self):
        rawdocs, rawq, rawqrels = load()
        self.docs = {d: analyze(t + ' ' + x) for d, (t, x) in rawdocs.items()}
        self.queries = {q: analyze(t) for q, t in rawq.items()}
        self.qtext = rawq
        self.raw_qrels = rawqrels
        # binary/graded use as in cranexp.py: grades 1..4 relevant, -1 -> 0 (judged nonrelevant)
        self.qrels = {q: {d: max(g, 0) for d, g in j.items()} for q, j in rawqrels.items()}
        self.N = len(self.docs)
        self.postings = collections.defaultdict(dict)
        for d, terms in self.docs.items():
            for t, c in collections.Counter(terms).items():
                self.postings[t][d] = c
        self.df = {t: len(p) for t, p in self.postings.items()}
        self.dlen = {d: len(t) for d, t in self.docs.items()}
        self.avgdl = sum(self.dlen.values()) / self.N
        self.lnc_len = {d: math.sqrt(sum((1 + math.log10(c)) ** 2 for c in collections.Counter(t).values())) or 1
                        for d, t in self.docs.items()}

    # scorers return {docid: score}
    def bim_scores(self, q):
        sc = collections.defaultdict(float)
        for t in set(q):
            if t not in self.postings: continue
            u = (self.df[t] + 0.5) / (self.N + 1)
            w = math.log10(0.5 * (1 - u) / (0.5 * u))
            for d in self.postings[t]:
                sc[d] += w
        return dict(sc)

    def tfidf_scores(self, q):
        qtf = collections.Counter(t for t in q if t in self.postings)
        w = {t: (1 + math.log10(c)) * math.log10(self.N / self.df[t]) for t, c in qtf.items()}
        norm = math.sqrt(sum(x * x for x in w.values())) or 1
        sc = collections.defaultdict(float)
        for t, wq in w.items():
            for d, c in self.postings[t].items():
                sc[d] += (1 + math.log10(c)) / self.lnc_len[d] * wq / norm
        return dict(sc)

    def bm25_scores(self, q, k1=1.2, b=0.75):
        sc = collections.defaultdict(float)
        for t in q:
            if t not in self.postings: continue
            idf = math.log(1 + (self.N - self.df[t] + 0.5) / (self.df[t] + 0.5))
            for d, c in self.postings[t].items():
                sc[d] += idf * c * (k1 + 1) / (c + k1 * (1 - b + b * self.dlen[d] / self.avgdl))
        return dict(sc)

    MODELS = {'BIM': 'bim_scores', 'TF-IDF': 'tfidf_scores', 'BM25': 'bm25_scores'}

    def scores(self, model, qid):
        # Rounded to 10 decimals so that scores which are equal mathematically but differ in the
        # last bits of a float (the BIM sums its weights in set order, which depends on the
        # string hash seed) tie deterministically; otherwise tie counts change from run to run.
        return {d: round(s, 10) for d, s in getattr(self, self.MODELS[model])(self.queries[qid]).items()}

    def ranking(self, model, qid, depth=1000, tiebreak='numeric'):
        """tiebreak: 'numeric' (ascending int docno, as cranexp.py), 'asc' (ascending string),
        'desc' (descending string, as trec_eval)."""
        sc = self.scores(model, qid)
        items = list(sc.items())
        if tiebreak == 'numeric':
            items.sort(key=lambda x: (-x[1], int(x[0])))
        elif tiebreak == 'asc':
            items.sort(key=lambda x: (-x[1], x[0]))
        elif tiebreak == 'desc':
            items.sort(key=lambda x: x[0], reverse=True)
            items.sort(key=lambda x: -x[1])          # stable: ties stay in descending docno
        else:
            raise ValueError(tiebreak)
        return [d for d, _ in items[:depth]]

    def qids(self):
        return sorted(self.queries, key=int)
