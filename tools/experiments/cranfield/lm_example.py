"""Numbers for the language-models-for-retrieval article.

- the textbook's two-document example (Manning, Raghavan and Schutze 2008, Example 12.3), in
  exact fractions;
- the rank-equivalent form of Dirichlet-smoothed query likelihood, checked against the full
  log probability on one document;
- query 185 ("experimental studies on panel flutter") scored by hand: collection probabilities,
  smoothed document probabilities and each term's contribution for the top documents;
- the unsmoothed model's conjunctive behavior on query 185 and on all queries;
- MAP, P@10 and nDCG@10 on all 225 queries for Jelinek-Mercer and Dirichlet smoothing over a
  grid of parameters, compared with BM25 (randomization test), and the parameter chosen on the
  development half of cranexp.py's split reported on the test half.

Writes data/lm.json for tools/figures/language-models-for-retrieval.py.
Run from this directory: python lm_example.py
"""
import collections
import json
import math
import random
from fractions import Fraction as F
from pathlib import Path

from cranexp import queries, qrels, postings, docs, dlen, N, bm25, ap, p_at, ndcg, mean, randtest

qids = sorted(queries, key=int)
T = sum(dlen.values())                       # tokens in the collection
cf = {t: sum(p.values()) for t, p in postings.items()}
pc = {t: cf[t] / T for t in cf}              # collection language model


def rank(sc):
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


def ql_dirichlet(q, mu=2000.0):
    """Rank-equivalent log P(q|d) with Dirichlet smoothing, over documents sharing a query term."""
    qtf = collections.Counter(t for t in q if t in postings)
    n = sum(qtf.values())
    sc = collections.defaultdict(float)
    for t, c in qtf.items():
        for d, tf in postings[t].items():
            sc[d] += c * math.log(1 + tf / (mu * pc[t]))
    for d in sc:
        sc[d] += n * math.log(mu / (dlen[d] + mu))
    return rank(sc)


def ql_jm(q, lam=0.5):
    """Rank-equivalent log P(q|d) with Jelinek-Mercer smoothing; lam is the document's weight,
    as in the textbook's equation 12.10."""
    qtf = collections.Counter(t for t in q if t in postings)
    sc = collections.defaultdict(float)
    for t, c in qtf.items():
        for d, tf in postings[t].items():
            sc[d] += c * math.log(1 + lam * tf / dlen[d] / ((1 - lam) * pc[t]))
    return rank(sc)


def ql_mle(q):
    """Unsmoothed query likelihood: only documents containing every query term score above zero."""
    qtf = collections.Counter(t for t in q if t in postings)
    sc = {}
    cand = set.intersection(*(set(postings[t]) for t in qtf)) if qtf else set()
    for d in cand:
        sc[d] = sum(c * math.log(postings[t][d] / dlen[d]) for t, c in qtf.items())
    return rank(sc)


def evaluate(model, qs):
    r = {q: model(queries[q])[:1000] for q in qs}
    return ({q: ap(r[q], qrels[q]) for q in qs}, {q: p_at(r[q], qrels[q]) for q in qs},
            {q: ndcg(r[q], qrels[q]) for q in qs})


if __name__ == "__main__":
    # 1. Textbook example 12.3
    d1 = "xyzzy reports a profit but revenue is down".split()
    d2 = "quorus narrows quarter loss but revenue decreases further".split()
    coll = d1 + d2
    def p(t, d, lam=F(1, 2)):
        return lam * F(d.count(t), len(d)) + (1 - lam) * F(coll.count(t), len(coll))
    for name, d in (("d1", d1), ("d2", d2)):
        a, b = p("revenue", d), p("down", d)
        print(f"Example 12.3 {name}: P(revenue)={a} P(down)={b} P(q)={a * b}")
    # the same example with Dirichlet smoothing, mu = 8 (one document length)
    for mu in (8, 2):
        vals = []
        for d in (d1, d2):
            pr = 1
            for t in ("revenue", "down"):
                pr *= F(d.count(t) + mu * F(coll.count(t), len(coll)), len(d) + mu)
            vals.append(pr)
        print(f"Example 12.3 with Dirichlet mu={mu}: d1 {vals[0]} d2 {vals[1]}")

    print("collection tokens", T, "vocabulary", len(postings))

    # 2. rank-equivalence check on one document
    q = queries["185"]
    print("query 185 analyzed:", q)
    mu = 2000.0
    d = "858"
    full = sum(math.log((postings[t].get(d, 0) + mu * pc[t]) / (dlen[d] + mu)) for t in q)
    const = sum(math.log(pc[t]) for t in q)
    part = sum(math.log(1 + postings[t].get(d, 0) / (mu * pc[t])) for t in q) + len(q) * math.log(mu / (dlen[d] + mu))
    print(f"doc {d}: full log P(q|d) {full:.6f} = matched part {part:.6f} + sum log p(t|C) {const:.6f}"
          f" -> {part + const:.6f}")

    # 3. query 185 by hand
    print("collection model for query 185 (term, cf, p(t|C), df):")
    for t in q:
        print(f"  {t:10s} {cf[t]:5d} {pc[t]:.6f} {len(postings[t])}")
    r_d = ql_dirichlet(q, 2000)
    r_b = bm25(q)
    rel = {x for x, g in qrels["185"].items() if g > 0}
    print("relevant:", sorted(rel, key=int))
    print("Dirichlet mu=2000 top 10 (doc, rel, length, tf per term, contributions, length term, score, BM25 rank):")
    trace = []
    for i, x in enumerate(r_d[:10], 1):
        tfs = [postings[t].get(x, 0) for t in q]
        contrib = [math.log(1 + tf / (mu * pc[t])) for tf, t in zip(tfs, q)]
        lt = len(q) * math.log(mu / (dlen[x] + mu))
        trace.append({"rank": i, "doc": x, "rel": x in rel, "len": dlen[x], "tf": tfs,
                      "contrib": [round(c, 3) for c in contrib], "length_term": round(lt, 3),
                      "score": round(sum(contrib) + lt, 3), "bm25_rank": r_b.index(x) + 1})
        print(f"  {i:2d} {x:5s} {'R' if x in rel else '-'} L={dlen[x]:3d} tf={tfs} "
              f"c={[round(c, 3) for c in contrib]} len={lt:.3f} score={sum(contrib) + lt:.3f} bm25 rank {r_b.index(x) + 1}")
    print("AP q185: Dirichlet 2000", round(ap(r_d, qrels["185"]), 3), "BM25", round(ap(r_b, qrels["185"]), 3),
          "JM 0.5", round(ap(ql_jm(q, 0.5), qrels["185"]), 3))
    print("relevant ranks (doc, Dirichlet, BM25):",
          [(x, r_d.index(x) + 1 if x in r_d else None, r_b.index(x) + 1 if x in r_b else None) for x in sorted(rel, key=int)])
    # one matched term's contribution as tf grows, for the IDF-like effect
    for t in ("flutter", "experiment"):
        print(f"  contribution of one occurrence of {t} at mu=2000: {math.log(1 + 1 / (mu * pc[t])):.3f}")
    # repetition: query likelihood against BM25's saturating tf factor (average length document)
    for tf in (1, 5, 16):
        print(f"  panel tf={tf}: QL contribution {math.log(1 + tf / (mu * pc['panel'])):.3f}, "
              f"BM25 tf factor {tf * 2.2 / (tf + 1.2):.3f}")
    r300 = ql_dirichlet(q, 300)
    print("q185 at mu=300: AP", round(ap(r300, qrels["185"]), 3), "top 10",
          [(x, x in rel) for x in r300[:10]])

    # 4. unsmoothed
    m = ql_mle(q)
    print("unsmoothed q185: documents with all terms", len(m), "AP", round(ap(m, qrels["185"]), 3),
          "relevant among them", sum(1 for x in m if x in rel))
    mle_ap, mle_p, mle_n = evaluate(ql_mle, qids)
    empty = sum(1 for qq in qids if not ql_mle(queries[qq]))
    print("unsmoothed all queries: MAP", round(mean(list(mle_ap.values())), 3), "empty", empty)

    # 5. grids
    base_ap, base_p, base_n = evaluate(bm25, qids)
    bm = mean(list(base_ap.values()))
    print("BM25 MAP", round(bm, 3), "P@10", round(mean(list(base_p.values())), 3), "nDCG@10", round(mean(list(base_n.values())), 3))
    lams = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
    mus = [50, 100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000, 10000]
    jm_rows, di_rows = [], []
    for lam in lams:
        a, pp, nn = evaluate(lambda qq: ql_jm(qq, lam), qids)
        jm_rows.append((lam, mean(list(a.values())), mean(list(pp.values())), mean(list(nn.values()))))
        print(f"JM lambda(doc)={lam}: MAP {jm_rows[-1][1]:.3f} P@10 {jm_rows[-1][2]:.3f} nDCG@10 {jm_rows[-1][3]:.3f}")
    for mu_ in mus:
        a, pp, nn = evaluate(lambda qq: ql_dirichlet(qq, mu_), qids)
        di_rows.append((mu_, mean(list(a.values())), mean(list(pp.values())), mean(list(nn.values()))))
        print(f"Dirichlet mu={mu_}: MAP {di_rows[-1][1]:.3f} P@10 {di_rows[-1][2]:.3f} nDCG@10 {di_rows[-1][3]:.3f}")

    for name, model in (("Dirichlet mu=2000", lambda qq: ql_dirichlet(qq, 2000)),
                        ("JM lambda=0.5", lambda qq: ql_jm(qq, 0.5))):
        a, _, _ = evaluate(model, qids)
        A = [base_ap[qq] for qq in qids]; B = [a[qq] for qq in qids]
        print(f"{name} vs BM25: MAP {mean(B):.3f} vs {mean(A):.3f}, p {randtest(A, B)}, "
              f"better {sum(1 for x, y in zip(A, B) if y > x + 1e-12)} worse {sum(1 for x, y in zip(A, B) if y < x - 1e-12)}")

    # 6. dev/test, the split of cranexp.py
    rng = random.Random(7); sh = qids[:]; rng.shuffle(sh)
    dev, test = sorted(sh[:112], key=int), sorted(sh[112:], key=int)
    best_mu = max(mus, key=lambda m_: mean(list(evaluate(lambda qq: ql_dirichlet(qq, m_), dev)[0].values())))
    best_lam = max(lams, key=lambda l_: mean(list(evaluate(lambda qq: ql_jm(qq, l_), dev)[0].values())))
    res = {}
    for name, model in (("BM25 default", bm25), (f"Dirichlet mu={best_mu}", lambda qq: ql_dirichlet(qq, best_mu)),
                        (f"JM lambda={best_lam}", lambda qq: ql_jm(qq, best_lam)),
                        ("Dirichlet mu=2000", lambda qq: ql_dirichlet(qq, 2000))):
        res[name] = (mean(list(evaluate(model, dev)[0].values())), mean(list(evaluate(model, test)[0].values())))
        print(f"{name:22s} dev MAP {res[name][0]:.3f} test MAP {res[name][1]:.3f}")
    ta = evaluate(bm25, test)[0]; tb = evaluate(lambda qq: ql_dirichlet(qq, best_mu), test)[0]
    print("test: tuned Dirichlet vs default BM25 p", randtest([ta[x] for x in test], [tb[x] for x in test]))

    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "lm.json").write_text(json.dumps({
        "bm25_map": round(bm, 5),
        "jm": [[l_, round(m_, 5)] for l_, m_, _, _ in jm_rows],
        "dirichlet": [[u, round(m_, 5)] for u, m_, _, _ in di_rows],
        "q185": trace}, indent=0), encoding="utf-8")
