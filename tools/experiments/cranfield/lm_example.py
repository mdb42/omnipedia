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
    assert T == 156309 and len(docs) == 1400 and len(qids) == 225
    assert [cf[t] for t in q] == [515, 373, 231, 282] and [len(postings[t]) for t in q] == [339, 240, 45, 56]
    assert [f"{pc[t]:.6f}" for t in q] == ['0.003295', '0.002386', '0.001478', '0.001804']
    assert f"{full:.3f}" == '-21.870' and f"{part:.3f}" == '2.718' and f"{const:.3f}" == '-24.588'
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
    assert [(r["doc"], r["rel"], r["len"], r["tf"], round(sum(r["contrib"]), 3), r["length_term"], r["score"], r["bm25_rank"]) for r in trace] == [
        ('856', True, 172, [4, 5, 16, 11], 4.447, -0.330, 4.118, 1), ('857', True, 175, [3, 2, 16, 7], 3.661, -0.336, 3.326, 2),
        ('766', True, 192, [4, 0, 14, 10], 3.548, -0.367, 3.182, 3), ('859', True, 195, [0, 0, 16, 9], 3.109, -0.372, 2.737, 9),
        ('858', True, 149, [3, 0, 11, 7], 3.005, -0.287, 2.718, 5), ('658', False, 166, [1, 0, 13, 6], 2.806, -0.319, 2.488, 7),
        ('948', False, 142, [0, 0, 11, 7], 2.630, -0.274, 2.356, 11), ('390', False, 90, [0, 2, 5, 5], 2.210, -0.176, 2.034, 4),
        ('391', False, 91, [0, 0, 6, 7], 2.187, -0.178, 2.009, 10), ('1008', True, 58, [1, 0, 6, 4], 1.996, -0.114, 1.882, 6)]
    assert trace[0]["contrib"] == [0.474, 0.717, 1.858, 1.398] and len(rel) == 9
    assert round(ap(r_d, qrels["185"]), 3) == 0.785 and round(ap(r_b, qrels["185"]), 3) == 0.784
    assert [round(math.log(1 + 1 / (mu * pc[t])), 3) for t in ("flutter", "experiment")] == [0.245, 0.141]
    assert [round(math.log(1 + tf / (mu * pc['panel'])), 3) for tf in (5, 16)] == [0.990, 1.858]
    assert [round(tf * 2.2 / (tf + 1.2), 3) for tf in (5, 16)] == [1.774, 2.047]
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
    assert len(m) == 2 and round(ap(m, qrels["185"]), 3) == 0.222 and sum(1 for x in m if x in rel) == 2
    assert round(mean(list(mle_ap.values())), 3) == 0.010 and empty == 216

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

    # MAP, P@10 and nDCG@10 as the page's table prints them (BM25's row is asserted by the shared cranexp checks)
    di = {u: (round(a_, 3), round(p_, 3), round(n_, 3)) for u, a_, p_, n_ in di_rows}
    jm = {l_: (round(a_, 3), round(p_, 3), round(n_, 3)) for l_, a_, p_, n_ in jm_rows}
    assert di[300] == (0.284, 0.220, 0.351) and di[2000] == (0.266, 0.200, 0.320) and di[200][0] == 0.284
    assert jm[0.3] == (0.284, 0.215, 0.347) and jm[0.5] == (0.281, 0.218, 0.347) and jm[0.2][0] == 0.284
    assert di[10000][0] == 0.235 and max(v[0] for v in di.values()) == 0.284 and max(v[0] for v in jm.values()) == 0.284
    assert sorted(u for u, v in di.items() if v[0] == 0.284) == [200, 300] and sorted(l_ for l_, v in jm.items() if v[0] == 0.284) == [0.2, 0.3]
    assert min(v[0] for v in list(di.values()) + list(jm.values())) == 0.235
    for name, model in (("Dirichlet mu=2000", lambda qq: ql_dirichlet(qq, 2000)),
                        ("JM lambda=0.5", lambda qq: ql_jm(qq, 0.5))):
        a, _, _ = evaluate(model, qids)
        A = [base_ap[qq] for qq in qids]; B = [a[qq] for qq in qids]
        print(f"{name} vs BM25: MAP {mean(B):.3f} vs {mean(A):.3f}, p {randtest(A, B)}, "
              f"better {sum(1 for x, y in zip(A, B) if y > x + 1e-12)} worse {sum(1 for x, y in zip(A, B) if y < x - 1e-12)}")
        if name == "Dirichlet mu=2000":
            assert sum(1 for x, y in zip(A, B) if y > x + 1e-12) == 59 and sum(1 for x, y in zip(A, B) if y < x - 1e-12) == 159
            assert randtest(A, B) < 0.001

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
    assert len(dev) == 112 and len(test) == 113 and best_mu == 200 and best_lam == 0.2
    assert round(res["BM25 default"][1], 3) == 0.297 and round(res["Dirichlet mu=200"][1], 3) == 0.284 and round(res["JM lambda=0.2"][1], 3) == 0.284
    assert round(randtest([ta[x] for x in test], [tb[x] for x in test]), 3) == 0.045

    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    (out / "lm.json").write_text(json.dumps({
        "bm25_map": round(bm, 5),
        "jm": [[l_, round(m_, 5)] for l_, m_, _, _ in jm_rows],
        "dirichlet": [[u, round(m_, 5)] for u, m_, _, _ in di_rows],
        "q185": trace}, indent=0), encoding="utf-8")


def reference_pass():
    """Checks for the reference pass; runs on its own with
    python -c "import lm_example; lm_example.reference_pass()"."""
    print('\n== Reference pass (Nov 2026)')
    q = queries["185"]
    n = len(q)
    assert q == ['experiment', 'studi', 'panel', 'flutter'] and T == 156309

    print('General rank-equivalent form (Zhai and Lafferty): Dirichlet and Jelinek-Mercer, all documents of query 185')
    cand = sorted({d for t in q for d in postings[t]}, key=int)
    assert len(cand) == 542
    const = sum(math.log(pc[t]) for t in q)
    mu, lam = 2000.0, 0.5
    for d in cand:
        tfs = [postings[t].get(d, 0) for t in q]
        full_d = sum(math.log((tf + mu * pc[t]) / (dlen[d] + mu)) for tf, t in zip(tfs, q))
        re_d = sum(math.log(1 + tf / (mu * pc[t])) for tf, t in zip(tfs, q) if tf) + n * math.log(mu / (dlen[d] + mu))
        assert abs(full_d - (re_d + const)) < 1e-9
        full_j = sum(math.log(lam * tf / dlen[d] + (1 - lam) * pc[t]) for tf, t in zip(tfs, q))
        re_j = sum(math.log(1 + lam * tf / ((1 - lam) * dlen[d] * pc[t])) for tf, t in zip(tfs, q) if tf)
        assert abs(full_j - (re_j + n * math.log(1 - lam) + const)) < 1e-9

    print('Jelinek-Mercer by hand, abstract 856, lambda = 0.5')
    d = '856'
    tfs = [postings[t].get(d, 0) for t in q]
    ratios = [tf / (dlen[d] * pc[t]) for tf, t in zip(tfs, q)]
    contrib = [math.log(1 + r) for r in ratios]
    print('   tf', tfs, 'L', dlen[d], 'tf/(L p)', [round(r, 3) for r in ratios], 'contributions', [round(c, 3) for c in contrib],
          'sum', round(sum(contrib), 3))
    r_j = ql_jm(q, 0.5)
    rel = {x for x, g in qrels["185"].items() if g > 0}
    print('   JM 0.5 top 5:', r_j[:5], 'rank of 856:', r_j.index('856') + 1, 'AP', round(ap(r_j, qrels['185']), 3))

    assert [round(r, 3) for r in ratios] == [7.058, 12.182, 62.945, 35.449]
    assert [round(c, 3) for c in contrib] == [2.087, 2.579, 4.158, 3.596] and round(sum(contrib), 3) == 12.419
    assert r_j[0] == '856' and round(ap(r_j, qrels['185']), 3) == 0.739
    kl858 = sum(0.25 * math.log(0.25 / ((postings[t].get('858', 0) + mu * pc[t]) / (dlen['858'] + mu))) for t in q)
    assert round(kl858, 3) == 4.081 and round(math.log(4), 3) == 1.386 and f'{kl858 + math.log(4):.3f}' == '5.467'

    print('KL divergence with a maximum likelihood query model: -KL = (1/n) log P(q|d) + H(query model)')
    Hq = math.log(n)                      # four distinct terms, each with probability 1/4
    for d in ('858', '856', '390'):
        logp = sum(math.log((postings[t].get(d, 0) + mu * pc[t]) / (dlen[d] + mu)) for t in q)
        kl = sum((1 / n) * math.log((1 / n) / ((postings[t].get(d, 0) + mu * pc[t]) / (dlen[d] + mu))) for t in q)
        assert abs(-kl - (logp / n + Hq)) < 1e-12
        if d == '856':
            assert f'{kl:.3f}' == '3.731'
        print(f'   doc {d}: log P(q|d) {logp:.3f}; KL {kl:.3f} = {-logp / n:.3f} - {Hq:.3f}')
    order_ql = sorted(cand, key=lambda d: (-sum(math.log((postings[t].get(d, 0) + mu * pc[t]) / (dlen[d] + mu)) for t in q), int(d)))
    order_kl = sorted(cand, key=lambda d: (sum((1 / n) * math.log((1 / n) / ((postings[t].get(d, 0) + mu * pc[t]) / (dlen[d] + mu))) for t in q), int(d)))
    assert order_ql[:50] == order_kl[:50] == ql_dirichlet(q, 2000)[:50]

    print('Dirichlet estimate = posterior mean: probabilities sum to 1 over the vocabulary')
    for d in ('856', '1008'):
        tfd = collections.Counter(docs[d])
        s = sum((tfd.get(t, 0) + mu * pc[t]) / (dlen[d] + mu) for t in pc)
        assert abs(s - 1) < 1e-9

    print('Absolute discounting (Zhai and Lafferty 2004), delta = 0.7: sums to 1; unseen-term factor alpha_d = delta |d|_u / |d|')
    for d in ('856', '1008'):
        tfd = collections.Counter(docs[d]); u = len(tfd); delta = 0.7
        s = sum(max(tfd.get(t, 0) - delta, 0) / dlen[d] + delta * u / dlen[d] * pc[t] for t in pc)
        assert abs(s - 1) < 1e-9

    print('Unsmoothed query likelihood against Boolean AND: same retrieved sets, different order within them')
    from cranexp import boolean_and
    m_ap = [ap(ql_mle(queries[x]), qrels[x]) for x in qids]
    b_ap = [ap(boolean_and(queries[x]), qrels[x]) for x in qids]
    assert all(set(ql_mle(queries[x])) == set(boolean_and(queries[x])) for x in qids)
    assert sum(1 for x in qids if not ql_mle(queries[x])) == 216
    print(f'   MAP unsmoothed {mean(m_ap):.4f}, Boolean AND {mean(b_ap):.4f}; queries that differ:',
          [(x, round(a, 3), round(b, 3)) for x, a, b in zip(qids, m_ap, b_ap) if abs(a - b) > 1e-12])
    assert round(mean(m_ap), 4) == 0.0098 and round(mean(b_ap), 4) == 0.0102
    assert [x for x, a, b in zip(qids, m_ap, b_ap) if abs(a - b) > 1e-12] == ['71', '172']

    print('Worked problems (new texts and counts; adapted from Exercises 12.6, 12.7 and 12.9)')
    # Problem 1 (adapted from Exercise 12.6)
    text = "a flat panel can flutter when the flow over the panel is fast and the panel is thin".split()
    assert len(text) == 18 and F(text.count('the'), len(text)) == F(1, 6) and F(text.count('flutter'), len(text)) == F(1, 18)
    big = collections.Counter(zip(text, text[1:]))
    assert F(big[('panel', 'is')], text.count('panel')) == F(2, 3) and F(big[('the', 'flutter')], text.count('the')) == 0
    assert [round(float(x), 4) for x in (F(1, 6), F(1, 18))] == [0.1667, 0.0556]
    # Problem 2 (adapted from Exercise 12.7)
    D = {1: "panel flutter flutter flutter wing tests".split(), 2: "flutter flutter wing panel".split(),
         3: "wing tests".split(), 4: "panel panel flutter tests".split()}
    coll = [w for d in D.values() for w in d]
    assert [len(D[d]) for d in D] == [6, 4, 2, 4] and len(coll) == 16 and coll.count('flutter') == 6 and coll.count('panel') == 4
    def pm(t, d): return F(1, 2) * F(D[d].count(t), len(D[d])) + F(1, 2) * F(coll.count(t), len(coll))
    fl = {d: pm('flutter', d) for d in D}; pa = {d: pm('panel', d) for d in D}
    both = {d: fl[d] * pa[d] for d in D}
    print('   P2 flutter', fl, '\n      panel', pa, '\n      flutter panel', both)
    assert fl == {1: F(7, 16), 2: F(7, 16), 3: F(3, 16), 4: F(5, 16)}
    assert pa == {1: F(5, 24), 2: F(1, 4), 3: F(1, 8), 4: F(3, 8)}
    assert both == {1: F(35, 384), 2: F(7, 64), 3: F(3, 128), 4: F(15, 128)}
    assert [round(float(fl[d]), 4) for d in D] == [0.4375, 0.4375, 0.1875, 0.3125]
    assert [round(float(pa[d]), 4) for d in D] == [0.2083, 0.25, 0.125, 0.375]
    assert [round(float(both[d]), 4) for d in D] == [0.0911, 0.1094, 0.0234, 0.1172]
    assert sorted(D, key=lambda d: (-pa[d], d)) == [4, 2, 1, 3] and sorted(D, key=lambda d: (-both[d], d)) == [4, 2, 1, 3]
    assert fl[1] == fl[2] > fl[4] > fl[3]
    # Problem 3 (adapted from Exercise 12.9): one occurrence in a four-token document, Problem 2's collection model
    u_fl, u_pa = F(1, 2) * F(6, 16), F(1, 2) * F(4, 16)
    m_fl, m_pa = u_fl + F(1, 2) * F(1, 4), u_pa + F(1, 2) * F(1, 4)
    assert (u_fl, u_pa, m_fl, m_pa) == (F(3, 16), F(1, 8), F(5, 16), F(1, 4))
    assert (m_fl / u_fl, m_pa / u_pa) == (F(5, 3), 2) and round(float(F(5, 3)), 3) == 1.667
    A, B = m_fl * u_pa, u_fl * m_pa
    assert (A, B) == (F(5, 128), F(3, 64)) and [round(float(x), 4) for x in (A, B)] == [0.0391, 0.0469] and B / A == F(6, 5)
    print('   all asserts passed')


if __name__ == "__main__":
    reference_pass()
