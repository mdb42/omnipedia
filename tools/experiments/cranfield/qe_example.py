"""Numbers for the query-expansion article.

- an association thesaurus built from Cranfield itself, as in Manning, Raghavan and Schutze (2008,
  section 9.2.3): rows of a term-document matrix of 1 + log10(tf) weights, length-normalized, so that
  C = A A^T holds the cosine between terms. Nearest neighbors for query 185's terms and a few others;
- global expansion of every query from that thesaurus, term by term and by similarity to the whole
  query (in the manner of Qiu and Frei 1993), added to BM25 with a reduced weight; MAP against
  BM25 with a randomization test, improved and harmed counts, query 185 traced;
- RM3 (Lavrenko and Croft 2001; Abdul-Jaleel et al. 2004) on Dirichlet query likelihood:
  the relevance model for query 185 and query 180, and MAP on all queries.

Writes data/qe.json for tools/figures/query-expansion.py.
Run from this directory: python qe_example.py
"""
import collections
import json
import math
from pathlib import Path

import numpy as np

from cranexp import queries, qrels, postings, df, N, docs, dlen, avgdl, bm25, ap, mean, randtest
from lm_example import ql_dirichlet, pc
from prf_detail import prf

qids = sorted(queries, key=int)
vocab = sorted(postings)
tix = {t: i for i, t in enumerate(vocab)}
dids = sorted(docs, key=int)
dix = {d: i for i, d in enumerate(dids)}
A = np.zeros((len(vocab), len(dids)), dtype=np.float64)
for t, p in postings.items():
    for d, c in p.items():
        A[tix[t], dix[d]] = 1 + math.log10(c)
A /= np.linalg.norm(A, axis=1, keepdims=True)


def neighbors(t, k=8, min_df=2):
    s = A @ A[tix[t]]
    order = np.argsort(-s, kind="stable")
    out = []
    for i in order:
        u = vocab[i]
        if u != t and df[u] >= min_df:
            out.append((u, float(s[i])))
        if len(out) == k:
            break
    return out


def idf(t):
    return math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))


def bm25_weighted(qw, k1=1.2, b=0.75):
    """BM25 with a weight per query term (repeated terms add their weights)."""
    sc = collections.defaultdict(float)
    for t, w in qw.items():
        if t not in postings:
            continue
        i = idf(t)
        for d, c in postings[t].items():
            sc[d] += w * i * c * (k1 + 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


IDF = np.array([idf(t) for t in vocab])


def concept_terms(q, n, min_df=2, use_idf=False):
    """Candidates scored by similarity to the whole query: sum over query tokens of cosine,
    optionally times the candidate's IDF (row normalization removes any per-term weight)."""
    qt = [t for t in q if t in postings]
    if not qt:
        return []
    s = sum(A @ A[tix[t]] for t in qt)
    if use_idf:
        s = s * IDF
    order = np.argsort(-s, kind="stable")
    out = []
    for i in order:
        u = vocab[i]
        if u not in qt and df[u] >= min_df:
            out.append((u, float(s[i]) / len(qt)))
        if len(out) == n:
            break
    return out


def per_term_terms(q, n_each, min_df=2):
    out, seen = [], set(q)
    for t in dict.fromkeys(q):
        if t not in postings:
            continue
        for u, s in neighbors(t, n_each, min_df):
            if u not in seen:
                seen.add(u); out.append((u, s))
    return out


def expanded_query(q, terms, w):
    qw = collections.Counter(t for t in q)
    qw = {t: float(c) for t, c in qw.items()}
    for u, _ in terms:
        qw[u] = qw.get(u, 0) + w
    return qw


def rm3(q, mu=200.0, fb_docs=10, fb_terms=10, orig_weight=0.5, return_model=False):
    """RM3: relevance model from the top fb_docs of Dirichlet query likelihood, truncated to
    fb_terms terms and renormalized, mixed with the query's own maximum likelihood model, then
    used to rank by cross entropy (rank-equivalent Dirichlet form)."""
    first = ql_dirichlet(q, mu)[:fb_docs]
    qt = [t for t in q if t in postings]
    if not first or not qt:
        return (first, {}) if return_model else first
    logql = {}
    for d in first:
        logql[d] = sum(math.log((postings[t].get(d, 0) + mu * pc[t]) / (dlen[d] + mu)) for t in qt)
    m = max(logql.values())
    wq = {d: math.exp(v - m) for d, v in logql.items()}
    z = sum(wq.values())
    rel = collections.defaultdict(float)
    for d in first:
        dt = collections.Counter(docs[d])
        for t, c in dt.items():
            rel[t] += (c + mu * pc[t]) / (dlen[d] + mu) * wq[d] / z
    top = sorted(rel.items(), key=lambda x: (-x[1], x[0]))[:fb_terms]
    s = sum(v for _, v in top)
    model = collections.defaultdict(float)
    for t, v in top:
        model[t] += (1 - orig_weight) * v / s
    for t in qt:
        model[t] += orig_weight / len(qt)
    sc = collections.defaultdict(float)
    for t, p in model.items():
        for d, tf in postings[t].items():
            sc[d] += p * math.log(1 + tf / (mu * pc[t]))
    for d in sc:
        sc[d] += math.log(mu / (dlen[d] + mu))
    ranking = [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]
    if return_model:
        return ranking, dict(model), top
    return ranking


def run(model):
    return {q: ap(model(queries[q])[:1000], qrels[q]) for q in qids}


def compare(name, base, new):
    A_ = [base[q] for q in qids]; B_ = [new[q] for q in qids]
    imp = sum(1 for x, y in zip(A_, B_) if y > x + 1e-12); har = sum(1 for x, y in zip(A_, B_) if y < x - 1e-12)
    p = randtest(A_, B_)
    print(f"  {name:48s} MAP {mean(B_):.3f} (base {mean(A_):.3f}) improved {imp} harmed {har} p {p:.4f}")
    return {"name": name, "map": round(mean(B_), 5), "improved": imp, "harmed": har, "p": p}


if __name__ == "__main__":
    out = {}
    print("thesaurus: nearest neighbors by cosine over documents (df >= 2)")
    nn = {}
    for t in ["flutter", "panel", "experiment", "studi", "wing", "heat", "model", "plate", "nozzl", "satellit"]:
        nn[t] = [(u, round(s, 3)) for u, s in neighbors(t, 8)]
        print(f"  {t:10s} df {df[t]:4d}:", ", ".join(f"{u} {s:.3f}" for u, s in nn[t]))
    out["neighbors"] = nn
    # how often a neighbor occurs in the same documents: the redundancy the textbook warns of
    for t in ["flutter", "panel"]:
        u = nn[t][0][0]
        both = len(set(postings[t]) & set(postings[u]))
        print(f"  {t} and {u}: df {df[t]} and {df[u]}, both in {both}")

    base = run(bm25)
    print("BM25 MAP", round(mean(list(base.values())), 3))
    q = queries["185"]
    print("query 185 terms", q)
    ct = concept_terms(q, 10)
    print("  concept expansion terms:", [(u, round(s, 3)) for u, s in ct])
    cti = concept_terms(q, 10, use_idf=True)
    print("  concept x idf expansion terms:", [(u, round(s, 3)) for u, s in cti])
    r2 = bm25_weighted(expanded_query(q, cti, 0.5))
    print("  q185 AP with concept x idf (10 terms, w 0.5):", round(ap(r2, qrels["185"]), 3))
    pt = per_term_terms(q, 3)
    print("  per-term expansion terms (3 each):", [(u, round(s, 3)) for u, s in pt])
    rel185 = {d for d, g in qrels["185"].items() if g > 0}
    for u, _ in ct:
        print(f"   {u:10s} df {df[u]:4d} in relevant {sum(1 for d in rel185 if d in postings[u])} of 9")
    r0 = bm25(q); r1 = bm25_weighted(expanded_query(q, ct, 0.5))
    print("  q185 AP BM25", round(ap(r0, qrels["185"]), 3), "-> concept expansion (10 terms, w 0.5)",
          round(ap(r1, qrels["185"]), 3))
    print("  relevant ranks before/after:", [(d, r0.index(d) + 1, r1.index(d) + 1) for d in sorted(rel185, key=int)])

    print("global expansion over all queries (BM25, expansion weight w):")
    rows = []
    for meth, fn in (("concept", lambda qq, n: concept_terms(qq, n)),
                     ("concept x idf", lambda qq, n: concept_terms(qq, n, use_idf=True)),
                     ("per-term", lambda qq, n: per_term_terms(qq, max(1, n // 5)))):
        for n in (5, 10, 20):
            for w in (0.25, 0.5):
                res = run(lambda qq: bm25_weighted(expanded_query(qq, fn(qq, n), w)))
                rows.append(compare(f"{meth} n={n} w={w}", base, res))
    out["global"] = rows

    print("RM3 on Dirichlet query likelihood (mu = 200):")
    ql = run(lambda qq: ql_dirichlet(qq, 200))
    print("  query likelihood MAP", round(mean(list(ql.values())), 3))
    rmrows = []
    for k, m, ow in ((10, 10, 0.5), (10, 20, 0.5), (5, 10, 0.5), (10, 10, 0.7), (10, 10, 0.3)):
        res = run(lambda qq: rm3(qq, 200, k, m, ow))
        r = compare(f"RM3 docs={k} terms={m} original weight={ow}", ql, res)
        r2 = compare("   same, against BM25", base, res)
        rmrows.append({**r, "vs_bm25_p": r2["p"], "vs_bm25_improved": r2["improved"], "vs_bm25_harmed": r2["harmed"]})
    out["rm3"] = rmrows
    for qq in ("185", "180"):
        ranking, model, top = rm3(queries[qq], 200, 10, 10, 0.5, return_model=True)
        print(f"  query {qq} relevance model (top 10 terms, before mixing):",
              [(t, round(v, 4)) for t, v in top])
        print(f"  query {qq} mixed model:", sorted(((t, round(v, 3)) for t, v in model.items()), key=lambda x: -x[1]))
        print(f"  query {qq} AP: QL {ap(ql_dirichlet(queries[qq], 200), qrels[qq]):.3f} -> RM3 {ap(ranking, qrels[qq]):.3f};"
              f" BM25 {ap(bm25(queries[qq]), qrels[qq]):.3f}")
        out[f"rm3_q{qq}"] = [(t, round(v, 4)) for t, v in top]

    # term-based pseudo-relevance feedback of the pseudo-relevance-feedback article, for reference
    pr = run(lambda qq: prf(qq, 10, 10, 0.5)[0])
    out["prf"] = compare("term-based PRF k=10 n=10 w=0.5 (reference)", base, pr)

    # fair choice on the development half of cranexp.py's split, reported on the test half
    import random
    rng = random.Random(7); sh = qids[:]; rng.shuffle(sh)
    dev, test = sorted(sh[:112], key=int), sorted(sh[112:], key=int)
    def m(res, qs): return mean([res[x] for x in qs])
    cands = {}
    for n in (5, 10, 20):
        for w in (0.25, 0.5):
            cands[("global", n, w)] = run(lambda qq: bm25_weighted(expanded_query(qq, concept_terms(qq, n, use_idf=True), w)))
    for k, mm, ow in ((10, 10, 0.5), (10, 20, 0.5), (5, 10, 0.5), (10, 10, 0.7), (10, 10, 0.3)):
        cands[("rm3", k, mm, ow)] = run(lambda qq: rm3(qq, 200, k, mm, ow))
    for fam, ref in (("global", base), ("rm3", ql)):
        best = max((c for c in cands if c[0] == fam), key=lambda c: m(cands[c], dev))
        res = cands[best]
        A_ = [ref[x] for x in test]; B_ = [res[x] for x in test]
        Bb = [base[x] for x in test]
        print(f"  {fam}: chosen on dev {best[1:]} dev {m(res, dev):.3f} (ref {m(ref, dev):.3f}); test {m(res, test):.3f}"
              f" (ref {m(ref, test):.3f}, p {randtest(A_, B_):.4f}; BM25 test {mean(Bb):.3f}, p vs BM25 {randtest(Bb, B_):.4f})")
        out[f"devtest_{fam}"] = {"setting": list(best[1:]), "dev": round(m(res, dev), 5), "test": round(m(res, test), 5),
                                 "ref_dev": round(m(ref, dev), 5), "ref_test": round(m(ref, test), 5)}

    # per-query changes for the figure: best global setting and RM3 default
    g = run(lambda qq: bm25_weighted(expanded_query(qq, concept_terms(qq, 10, use_idf=True), 0.25)))
    r = run(lambda qq: rm3(qq, 200, 10, 10, 0.5))
    out["per_query"] = {"qids": qids, "bm25": [round(base[x], 6) for x in qids],
                        "global": [round(g[x], 6) for x in qids],
                        "ql": [round(ql[x], 6) for x in qids], "rm3": [round(r[x], 6) for x in qids],
                        "prf": [round(pr[x], 6) for x in qids]}
    d = Path(__file__).resolve().parent / "data"
    d.mkdir(exist_ok=True)
    (d / "qe.json").write_text(json.dumps(out, indent=0), encoding="utf-8")
