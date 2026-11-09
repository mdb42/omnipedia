"""Further numbers for the relevance-feedback article (cranfb.py has the main table).

- a worked RSJ reweighting for one query: S, s, df and the weight of each query term before and
  after feedback, and the expansion candidates ranked by offer weight;
- BM25 with RSJ reweighting plus expansion terms chosen by offer weight, which isolates the
  effect of expansion within one model;
- Rocchio with other beta/gamma settings, and Ide's two variants (Salton and Buckley, 1990),
  all on the same lnc document vectors as cranfb.py, evaluated on the residual collection;
- per-query residual AP before and after for the figure (data/feedback.json).

Run from this directory: python feedback_detail.py
"""
import collections
import json
import math
from pathlib import Path

from cranexp import queries, qrels, postings, df, N, docs, dlen, avgdl, lnc_len, bim, bm25, tfidf, ap, mean, randtest

qids = sorted(queries, key=int)
K = 10


def rsj(s, S, n):
    return math.log(((s + .5) / (S - s + .5)) / ((n - s + .5) / (N - n - S + s + .5)))


def rsj_weights(terms, rel):
    S = len(rel)
    return {t: rsj(sum(1 for d in rel if d in postings[t]), S, df[t]) for t in terms if t in postings}


def rank(sc):
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


def score_binary(w):
    sc = collections.defaultdict(float)
    for t, wt in w.items():
        for d in postings[t]:
            sc[d] += wt
    return rank(sc)


def bm25_w(q_weighted, k1=1.2, b=0.75):
    """q_weighted: list of (term, term weight) pairs; repeated terms appear repeatedly."""
    sc = collections.defaultdict(float)
    for t, wt in q_weighted:
        for d, c in postings[t].items():
            sc[d] += wt * c * (k1 + 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
    return rank(sc)


def residual(r, seen):
    return [d for d in r if d not in seen]


def rq(q, seen):
    return {d: g for d, g in qrels[q].items() if d not in seen}


def offer_candidates(q, rel):
    """Terms of the judged relevant documents not in the query, by offer weight s * RSJ."""
    S = len(rel)
    cand = {t for d in rel for t in docs[d]} - set(queries[q])
    out = []
    for t in cand:
        s = sum(1 for d in rel if d in postings[t])
        w = rsj(s, S, df[t])
        out.append((s * w, t, s, df[t], w))
    return sorted(out, key=lambda x: (-x[0], x[1]))


# ---------------------------------------------------------------- worked example
def worked(q):
    r0 = bim(queries[q])
    top = r0[:K]
    rel = [d for d in top if qrels[q].get(d, 0) > 0]
    seen = set(top)
    jq = rq(q, seen)
    print(f"query {q}: {' '.join(queries[q])}")
    print(f"  BIM top 10: {top}; judged relevant: {rel} (S = {len(rel)}); relevant in collection "
          f"{sum(1 for g in qrels[q].values() if g > 0)}")
    w0 = {t: rsj(0, 0, df[t]) for t in set(queries[q]) if t in postings}
    w1 = rsj_weights(set(queries[q]), rel)
    for t in sorted(w1, key=lambda t: -w1[t]):
        s = sum(1 for d in rel if d in postings[t])
        print(f"   {t:10s} df {df[t]:4d}  s {s}  before {w0[t]:6.3f}  after {w1[t]:6.3f}  change {w1[t]-w0[t]:+.3f}")
    b = residual(score_binary(w0), seen)
    a = residual(score_binary(w1), seen)
    print(f"  residual AP before {ap(b, jq):.3f} after {ap(a, jq):.3f}")
    relres = sorted(d for d, g in jq.items() if g > 0)
    print("  residual relevant docs and ranks before -> after:",
          [(d, b.index(d) + 1 if d in b else None, a.index(d) + 1 if d in a else None) for d in relres])
    print("  expansion candidates by offer weight (offer, term, s, df, rsj):")
    for x in offer_candidates(q, rel)[:10]:
        print(f"     {x[0]:6.3f} {x[1]:12s} s {x[2]} df {x[3]:4d} rsj {x[4]:.3f}")


# ---------------------------------------------------------------- experiments
def doc_vec(d):
    c = collections.Counter(docs[d])
    v = {t: (1 + math.log10(x)) for t, x in c.items()}
    n = math.sqrt(sum(x * x for x in v.values()))
    return {t: x / n * math.log10(N / df[t]) for t, x in v.items()}


def query_vec(q):
    qtf = collections.Counter(t for t in q if t in postings)
    qv = {t: (1 + math.log10(c)) * math.log10(N / df[t]) for t, c in qtf.items()}
    qn = math.sqrt(sum(x * x for x in qv.values())) or 1
    return {t: x / qn for t, x in qv.items()}


def vec_rank(new):
    new = {t: x for t, x in new.items() if x > 0}
    sc = collections.defaultdict(float)
    for t, wq in new.items():
        for d, c in postings[t].items():
            sc[d] += (1 + math.log10(c)) / lnc_len[d] * wq
    return rank(sc)


def modify(q, relD, nonD, kind, beta=0.75, gamma=0.15):
    new = collections.defaultdict(float)
    for t, x in query_vec(queries[q]).items():
        new[t] += x
    if kind == "rocchio":
        for d in relD:
            for t, x in doc_vec(d).items():
                new[t] += beta * x / len(relD)
        for d in nonD:
            for t, x in doc_vec(d).items():
                new[t] -= gamma * x / len(nonD)
    else:  # Ide: add document vectors without dividing by the number of documents
        for d in relD:
            for t, x in doc_vec(d).items():
                new[t] += x
        for d in (nonD[:1] if kind == "ide-dec-hi" else nonD):
            for t, x in doc_vec(d).items():
                new[t] -= x
    return vec_rank(new)


def compare(name, a, b):
    w = sum(1 for x, y in zip(a, b) if y > x + 1e-12)
    l = sum(1 for x, y in zip(a, b) if y < x - 1e-12)
    print(f"{name:44s} residual MAP {mean(a):.3f} -> {mean(b):.3f}  improved {w} harmed {l}  p {randtest(a, b):.4f}")


def experiments():
    # vector-space family, starting from the same TF-IDF ranking
    base, res = [], collections.defaultdict(list)
    settings = [("Rocchio beta 0.75 gamma 0.15", "rocchio", 0.75, 0.15),
                ("Rocchio beta 0.75 gamma 0 (positive only)", "rocchio", 0.75, 0.0),
                ("Rocchio beta 0.5 gamma 0.5", "rocchio", 0.5, 0.5),
                ("Ide regular", "ide-regular", 0, 0),
                ("Ide dec-hi", "ide-dec-hi", 0, 0)]
    for q in qids:
        r = tfidf(queries[q])
        seen = set(r[:K])
        jq = rq(q, seen)
        relD = [d for d in r[:K] if qrels[q].get(d, 0) > 0]
        nonD = [d for d in r[:K] if qrels[q].get(d, 0) <= 0]   # in rank order, so nonD[0] is the top one
        base.append(ap(residual(r, seen), jq))
        for name, kind, be, ga in settings:
            res[name].append(ap(residual(modify(q, relD, nonD, kind, be, ga), seen), jq))
    for name, *_ in settings:
        compare("TF-IDF -> " + name, base, res[name])

    # probabilistic family, starting from BM25: reweighting only, then reweighting plus expansion
    b0, b1 = [], []
    bx = collections.defaultdict(list)
    for q in qids:
        r = bm25(queries[q])
        seen = set(r[:K])
        jq = rq(q, seen)
        rel = [d for d in r[:K] if qrels[q].get(d, 0) > 0]
        w = rsj_weights(set(queries[q]), rel)
        qw = [(t, w[t]) for t in queries[q] if t in w]
        b0.append(ap(residual(r, seen), jq))
        b1.append(ap(residual(bm25_w(qw), seen), jq))
        cands = offer_candidates(q, rel) if rel else []
        for n in (10, 20):
            extra = [(c[1], c[4]) for c in cands[:n]]
            bx[n].append(ap(residual(bm25_w(qw + extra), seen), jq))
    compare("BM25 -> RSJ reweighting", b0, b1)
    for n in (10, 20):
        compare(f"BM25 -> RSJ reweighting + {n} offer-weight terms", b0, bx[n])
    compare(f"  (expansion over reweighting alone, 10 terms)", b1, bx[10])
    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "feedback.json").write_text(json.dumps({
        "qids": qids, "tfidf_before": [round(x, 10) for x in base],
        "rocchio_after": [round(x, 10) for x in res["Rocchio beta 0.75 gamma 0.15"]],
        "bm25_before": [round(x, 10) for x in b0], "rsj_after": [round(x, 10) for x in b1],
        "rsj_exp10_after": [round(x, 10) for x in bx[10]]}, indent=0), encoding="utf-8")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "find":
        # list queries with a few judged relevant documents in the BIM top 10, for choosing the example
        for q in qids:
            r0 = bim(queries[q])
            rel = [d for d in r0[:K] if qrels[q].get(d, 0) > 0]
            if 2 <= len(rel) <= 4 and len(set(queries[q])) <= 7:
                print(q, len(rel), " ".join(queries[q]))
    else:
        worked(sys.argv[1] if len(sys.argv) > 1 else "180")
        experiments()
