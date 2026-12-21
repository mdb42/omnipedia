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


if __name__ == "__main__" and "reference" not in __import__("sys").argv:   # `reference`: only the last block
    out = {}
    print("thesaurus: nearest neighbors by cosine over documents (df >= 2)")
    nn = {}
    for t in ["flutter", "panel", "experiment", "studi", "wing", "heat", "model", "plate", "nozzl", "satellit"]:
        nn[t] = [(u, round(s, 3)) for u, s in neighbors(t, 8)]
        print(f"  {t:10s} df {df[t]:4d}:", ", ".join(f"{u} {s:.3f}" for u, s in nn[t]))
    out["neighbors"] = nn
    # the article's neighbor table: document frequencies and the first six neighbors as printed
    assert {t: df[t] for t in ("satellit", "nozzl", "heat", "flutter", "model", "studi")} == \
        {"satellit": 32, "nozzl": 80, "heat": 306, "flutter": 56, "model": 177, "studi": 240}
    assert [f"{u} {s:.3f}" for u, s in nn["satellit"][:6]] == \
        ["orbit 0.622", "perige 0.509", "atmospher 0.440", "km 0.428", "densiti 0.395", "eccentr 0.363"]
    assert [f"{u} {s:.3f}" for u, s in nn["nozzl"][:6]] == \
        ["exit 0.466", "jet 0.368", "exhaust 0.365", "diverg 0.324", "throat 0.303", "mach 0.270"]
    assert [f"{u} {s:.3f}" for u, s in nn["heat"][:6]] == \
        ["transfer 0.786", "temperatur 0.589", "rate 0.436", "laminar 0.430", "layer 0.409", "boundari 0.407"]
    assert [f"{u} {s:.3f}" for u, s in nn["flutter"][:6]] == \
        ["panel 0.446", "piston 0.326", "midplan 0.314", "aerodynam 0.274", "bai 0.267", "trend 0.265"]
    assert [f"{u} {s:.3f}" for u, s in nn["model"][:6]] == \
        ["test 0.404", "tunnel 0.352", "number 0.344", "were 0.340", "from 0.339", "mach 0.332"]
    assert [f"{u} {s:.3f}" for u, s in nn["studi"][:6]] == \
        ["flow 0.362", "made 0.359", "effect 0.317", "which 0.307", "from 0.301", "experiment 0.301"]
    assert nn["panel"][0][0] == "flutter" and len(set(postings["flutter"]) & set(postings["panel"])) == 20
    # how often a neighbor occurs in the same documents: the redundancy the textbook warns of
    for t in ["flutter", "panel"]:
        u = nn[t][0][0]
        both = len(set(postings[t]) & set(postings[u]))
        print(f"  {t} and {u}: df {df[t]} and {df[u]}, both in {both}")

    base = run(bm25)
    print("BM25 MAP", round(mean(list(base.values())), 3))
    assert f"{mean(list(base.values())):.3f}" == "0.307" and len(qids) == 225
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
    assert [u for u, _ in ct] == "result effect number investig mach made from pressur were theori".split()
    assert [u for u, _ in cti] == "midplan suscept bai psf prone unstress aluminium trend transtabl piston".split()
    assert (f"{ap(r0, qrels['185']):.3f}", f"{ap(r1, qrels['185']):.3f}", f"{ap(r2, qrels['185']):.3f}") == \
        ("0.784", "0.818", "0.721")
    inrel = {u: sum(1 for d in rel185 if d in postings[u]) for u, _ in ct}
    assert len(rel185) == 9 and inrel["pressur"] == 9 and inrel["number"] == 8 and inrel["mach"] == 8
    assert max(abs(r0.index(d) - r1.index(d)) for d in rel185) == 3
    # the abstracts that contain any word of the specific (IDF-weighted) list, and how many are relevant
    spec_docs = set().union(*(set(postings[u]) for u, _ in cti))
    print(f"  abstracts containing a specific-list word: {len(spec_docs)}, relevant {len(spec_docs & rel185)}")
    assert (len(spec_docs), len(spec_docs & rel185)) == (44, 6)
    # query 180: whole-query thesaurus terms (similarity x IDF, 10 terms) and AP at the figure's setting (w 0.25)
    q180 = queries["180"]
    ct180 = concept_terms(q180, 10, use_idf=True)
    print("  query 180 concept x idf expansion terms:", [u for u, _ in ct180])
    assert "satellit" not in q180 and {"perige", "orbit", "satellit"} <= {u for u, _ in ct180}
    a180 = (ap(bm25(q180), qrels["180"]), ap(bm25_weighted(expanded_query(q180, ct180, 0.25)), qrels["180"]))
    print(f"  query 180 AP BM25 {a180[0]:.3f} -> global expansion (10 terms, w 0.25) {a180[1]:.3f}")
    assert (f"{a180[0]:.3f}", f"{a180[1]:.3f}") == ("0.392", "0.500")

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
    gm = {r["name"]: r for r in rows}
    def row(name): r = gm[name]; return (f"{r['map']:.3f}", r["improved"], r["harmed"], r["p"])
    for name, (m_, imp, har, p_) in {"concept n=10 w=0.25": ("0.309", 104, 102, "0.50"),
                                     "concept n=20 w=0.5": ("0.287", 83, 129, "0.001"),
                                     "concept x idf n=5 w=0.25": ("0.317", 108, 101, "0.032"),
                                     "concept x idf n=10 w=0.25": ("0.320", 121, 92, "0.006"),
                                     "concept x idf n=10 w=0.5": ("0.317", 113, 102, "0.14"),
                                     "concept x idf n=20 w=0.5": ("0.307", 107, 112, "1.00")}.items():
        r = row(name)
        assert r[:3] == (m_, imp, har) and f"{r[3]:.{len(p_.split('.')[1])}f}" == p_, (name, r)
    assert len(rows) == 18 and max(rows, key=lambda r: r["map"])["name"] == "concept x idf n=10 w=0.25"
    # no plain-similarity setting is significant except n=20 w=0.5, which harms
    assert [r["name"] for r in rows if r["name"].startswith("concept n") and r["p"] < 0.05] == ["concept n=20 w=0.5"]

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
    assert f"{mean(list(ql.values())):.3f}" == "0.284"
    expect_rm3 = [("0.330", 152, 61, "< 0.001"), ("0.333", 165, 50, "< 0.001"), ("0.331", 155, 60, "< 0.001"),
                  ("0.321", 163, 49, "0.019"), ("0.323", 139, 77, "0.054")]
    for r, (m_, imp, har, pb) in zip(rmrows, expect_rm3):
        assert (f"{r['map']:.3f}", r["improved"], r["harmed"]) == (m_, imp, har), r
        assert (r["vs_bm25_p"] < 0.001) if pb == "< 0.001" else f"{r['vs_bm25_p']:.3f}" == pb, r
        assert r["p"] < 0.001 and r["map"] - mean(list(ql.values())) > 0.035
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
    assert f"{out['prf']['map']:.3f}" == "0.324"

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
        assert (len(dev), len(test)) == (112, 113)
        if fam == "global":
            assert best[1:] == (20, 0.25) and (f"{m(ref, dev):.3f}", f"{m(res, dev):.3f}") == ("0.316", "0.341")
            assert f"{m(res, test):.3f}" == f"{mean(Bb):.3f}" == "0.297" and f"{randtest(Bb, B_):.2f}" == "0.93"
        else:
            assert best[1:] == (10, 20, 0.5) and (f"{m(res, test):.3f}", f"{m(ref, test):.3f}", f"{mean(Bb):.3f}") == \
                ("0.328", "0.284", "0.297")
            assert randtest(A_, B_) < 0.001 and randtest(Bb, B_) < 0.001

    # per-query changes for the figure: best global setting and RM3 default
    g = run(lambda qq: bm25_weighted(expanded_query(qq, concept_terms(qq, 10, use_idf=True), 0.25)))
    r = run(lambda qq: rm3(qq, 200, 10, 10, 0.5))
    out["per_query"] = {"qids": qids, "bm25": [round(base[x], 6) for x in qids],
                        "global": [round(g[x], 6) for x in qids],
                        "ql": [round(ql[x], 6) for x in qids], "rm3": [round(r[x], 6) for x in qids],
                        "prf": [round(pr[x], 6) for x in qids]}
    # the figure's counts, and the worst loss under the default RM3 setting
    dg = [g[x] - base[x] for x in qids]; dr = [r[x] - ql[x] for x in qids]
    assert (sum(v > 1e-12 for v in dg), sum(v < -1e-12 for v in dg)) == (121, 92)
    assert (sum(v > 1e-12 for v in dr), sum(v < -1e-12 for v in dr)) == (152, 61)
    worst = min(zip(dr, qids))
    print(f"  worst RM3 loss against query likelihood: {worst[0]:.4f} (query {worst[1]})")
    assert worst[0] < -0.2 and f"{worst[0]:.4f}" == "-0.2397" and worst[1] == "36"
    assert sorted(dr)[1] > -0.2   # one query loses more than 0.2
    # query 180 under RM3 (the article: 0.387 -> 0.455) and query 185 (0.774 -> 0.834)
    assert (f"{ql['180']:.3f}", f"{r['180']:.3f}", f"{ql['185']:.3f}", f"{r['185']:.3f}") == \
        ("0.387", "0.455", "0.774", "0.834")
    assert [t for t, _ in out["rm3_q180"]][:6] == ["h", "height", "equat", "constant", "orbit", "perige"]
    d = Path(__file__).resolve().parent / "data"
    d.mkdir(exist_ok=True)
    (d / "qe.json").write_text(json.dumps(out, indent=0), encoding="utf-8")


if __name__ == "__main__":
    print('\n== Reference pass (Nov 2026)')
    from fractions import Fraction as Fr
    close = lambda a, b, tol=5e-4: abs(a - b) < tol
    base = run(bm25)

    # --- term-by-term expansion, the six rows now tabulated in the article ---
    print("term-by-term expansion (each query term's own nearest neighbors):")
    expect = {(5, 0.25): ("0.305", 100, 113), (5, 0.5): ("0.305", 96, 120), (10, 0.25): ("0.311", 107, 103),
              (10, 0.5): ("0.301", 94, 123), (20, 0.25): ("0.308", 106, 109), (20, 0.5): ("0.283", 85, 134)}
    for (n, w), (m_, imp, har) in expect.items():
        res = run(lambda qq: bm25_weighted(expanded_query(qq, per_term_terms(qq, max(1, n // 5)), w)))
        r = compare(f"per-term n={n} ({max(1, n // 5)} per query term) w={w}", base, res)
        assert f"{r['map']:.3f}" == m_ and (r["improved"], r["harmed"]) == (imp, har)

    # --- RM3: the mixed query model of query 185, and the reduction to query likelihood ---
    ranking, model, top = rm3(queries["185"], 200, 10, 10, 0.5, return_model=True)
    tot = sum(v for _, v in top)
    print(f"query 185: sum of the ten relevance-model probabilities {tot:.4f}")
    for t in ("panel", "flutter", "studi", "experiment", "buckl"):
        rmv = dict(top).get(t, 0.0)
        print(f"   {t:10s} relevance model {rmv:.4f}  share {rmv / tot:.4f}  mixed {model[t]:.4f}")
        assert close(model[t], 0.5 * (0.25 if t in queries["185"] else 0.0) + 0.5 * rmv / tot, 1e-12)
    assert f"{tot:.3f}" == "0.176" and close(model["panel"], 0.245) and close(model["flutter"], 0.204)
    assert close(model["studi"], 0.158) and close(model["experiment"], 0.157) and close(model["buckl"], 0.041)
    assert f"{tot:.4f}" == "0.1757"
    # the divisions as the article displays them, with the four-decimal probabilities and the sum 0.1757
    assert [f"{x / 0.1757:.3f}" for x in (round(dict(top)[t], 4) for t in ("panel", "flutter", "experiment", "buckl"))] == \
        ["0.240", "0.158", "0.065", "0.083"]
    assert close(sum(model.values()), 1.0, 1e-12)
    # (rm3 also gives a score to documents that contain only a zero-weight relevance-model term, which
    #  ql_dirichlet never considers; that candidate-set difference, not the model, is why a few queries differ)
    same = sum(rm3(queries[x], 200, 10, 10, 1.0)[:100] == ql_dirichlet(queries[x], 200)[:100] for x in qids)
    print(f"RM3 with original weight 1 gives the query-likelihood top 100 for {same} of {len(qids)} queries")
    assert rm3(queries["185"], 200, 10, 10, 1.0)[:100] == ql_dirichlet(queries["185"], 200)[:100]
    has_q = lambda x, d_: any(d_ in postings[t] for t in queries[x] if t in postings)
    same_f = sum([d_ for d_ in rm3(queries[x], 200, 10, 10, 1.0) if has_q(x, d_)][:100] == ql_dirichlet(queries[x], 200)[:100]
                 for x in qids)
    print(f"   restricted to documents that contain a query term: {same_f} of {len(qids)}")
    assert same_f == len(qids)

    print("\nWorked problems")
    # 1. Exercise 9.7: C = A A^T for a Boolean term-document matrix (the four Arctic sentences)
    occ = {"arctic": {1, 2, 4}, "climat": {1, 2, 3}, "seabird": {2, 4}, "warm": {1, 2}}
    names = sorted(occ)
    Ab = np.array([[1 if d in occ[t] else 0 for d in (1, 2, 3, 4)] for t in names])
    Cb = Ab @ Ab.T
    print("1. A =", Ab.tolist(), " C = A A^T =", Cb.tolist())
    assert Cb.tolist() == [[3, 2, 2, 2], [2, 3, 1, 2], [2, 1, 2, 1], [2, 2, 1, 2]]
    for i, t in enumerate(names):
        for j, v in enumerate(names):
            assert Cb[i, j] == len(occ[t] & occ[v])
    # with rows normalized to length 1 the same product gives cosines
    An = Ab / np.linalg.norm(Ab, axis=1, keepdims=True)
    Cn = An @ An.T
    print("   normalized: arctic-climat", round(float(Cn[0, 1]), 4), " arctic-warm", round(float(Cn[0, 3]), 4),
          " climat-seabird", round(float(Cn[1, 2]), 4))
    assert close(Cn[0, 1], 2 / 3, 1e-12) and close(Cn[0, 3], 2 / math.sqrt(6), 1e-12) and close(Cn[1, 2], 1 / math.sqrt(6), 1e-12)
    assert close(float(Cn[0, 3]), 0.8165, 5e-5) and close(float(Cn[1, 2]), 0.4082, 5e-5) and close(float(Cn[0, 1]), 0.6667, 5e-5)

    # 2. a relevance model by hand: two documents, query "revenue down", Jelinek-Mercer with document weight 3/4
    #    (adapted from Manning, Raghavan and Schutze (2008), Example 12.3, which uses 1/2)
    d1 = "xyzzy reports a profit but revenue is down".split()
    d2 = "quorus narrows quarter loss but revenue decreases further".split()
    coll = d1 + d2
    def pj(w, d):
        return Fr(3, 4) * Fr(d.count(w), len(d)) + Fr(1, 4) * Fr(coll.count(w), len(coll))
    qd = ["revenue", "down"]
    like = {1: pj("revenue", d1) * pj("down", d1), 2: pj("revenue", d2) * pj("down", d2)}
    wts = {k: v / sum(like.values()) for k, v in like.items()}
    rm = {w: wts[1] * pj(w, d1) + wts[2] * pj(w, d2) for w in sorted(set(coll))}
    print("2. P(q|d1), P(q|d2):", like[1], like[2], " weights", wts[1], wts[2])
    print("   relevance model:", {w: str(v) for w, v in sorted(rm.items(), key=lambda x: (-x[1], x[0]))})
    assert like == {1: Fr(7, 512), 2: Fr(1, 512)} and wts == {1: Fr(7, 8), 2: Fr(1, 8)}
    assert rm["revenue"] == Fr(1, 8) and rm["but"] == Fr(1, 8) and rm["down"] == Fr(25, 256) and rm["profit"] == Fr(25, 256)
    assert rm["loss"] == Fr(7, 256) and sum(rm.values()) == 1
    assert pj("down", d1) == Fr(7, 64) and pj("down", d2) == Fr(1, 64) and pj("revenue", d1) == Fr(1, 8)
    assert pj("revenue", d2) == Fr(1, 8) and pj("loss", d1) == Fr(1, 64) and pj("loss", d2) == Fr(7, 64)
    assert 2 * Fr(32, 256) + 6 * Fr(25, 256) + 6 * Fr(7, 256) == 1
    # RM3 with alpha = 1/2 and the model truncated to its 2 most probable words (no tie at the cut)
    top2 = sorted(rm.items(), key=lambda x: (-x[1], x[0]))[:2]
    s2 = sum(v for _, v in top2)
    mix = {w: Fr(1, 2) * Fr(qd.count(w), len(qd)) for w in qd}
    for w, v in top2:
        mix[w] = mix.get(w, 0) + Fr(1, 2) * v / s2
    print("   top 2:", [(w, str(v)) for w, v in top2], " sum", s2, " RM3 model:", {w: str(v) for w, v in mix.items()})
    assert [w for w, _ in top2] == ["but", "revenue"] and s2 == Fr(1, 4)
    assert mix == {"revenue": Fr(1, 2), "down": Fr(1, 4), "but": Fr(1, 4)} and sum(mix.values()) == 1
    assert sorted(rm.values(), reverse=True)[2] == Fr(25, 256) and list(rm.values()).count(Fr(25, 256)) == 6
