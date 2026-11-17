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


def reference_pass():
    """Checks for the reference pass; runs on its own with
    python -c "import lm_example; lm_example.reference_pass()"."""
    print('\n== Reference pass (Nov 2026)')
    q = queries["185"]
    n = len(q)
    assert q == ['experiment', 'studi', 'panel', 'flutter'] and T == 156309

    print('General rank-equivalent form (Zhai and Lafferty): Dirichlet and Jelinek-Mercer, all documents of query 185')
    cand = sorted({d for t in q for d in postings[t]}, key=int)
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

    print('Worked problems')
    # Exercise 12.6
    text = "the martian has landed on the latin pop sensation ricky martin".split()
    assert len(text) == 11 and F(text.count('the'), len(text)) == F(2, 11) and F(text.count('martian'), len(text)) == F(1, 11)
    big = collections.Counter(zip(text, text[1:]))
    assert F(big[('pop', 'sensation')], text.count('pop')) == 1 and F(big[('the', 'pop')], text.count('the')) == 0
    # Exercise 12.7
    D = {1: "click go the shears boys click click click".split(), 2: "click click".split(),
         3: "metal here".split(), 4: "metal shears click here".split()}
    coll = [w for d in D.values() for w in d]
    assert len(coll) == 16 and coll.count('click') == 7 and coll.count('shears') == 2
    def pm(t, d): return F(1, 2) * F(D[d].count(t), len(D[d])) + F(1, 2) * F(coll.count(t), len(coll))
    click = {d: pm('click', d) for d in D}; shears = {d: pm('shears', d) for d in D}
    both = {d: click[d] * shears[d] for d in D}
    print('   12.7 click', click, '\n        shears', shears, '\n        click shears', both, {d: round(float(v), 4) for d, v in both.items()})
    assert click == {1: F(15, 32), 2: F(23, 32), 3: F(7, 32), 4: F(11, 32)}
    assert shears == {1: F(1, 8), 2: F(1, 16), 3: F(1, 16), 4: F(3, 16)}
    assert both == {1: F(15, 256), 2: F(23, 512), 3: F(7, 512), 4: F(33, 512)}
    assert sorted(D, key=lambda d: -both[d]) == [4, 1, 2, 3] and sorted(D, key=lambda d: -click[d]) == [2, 1, 4, 3]
    assert [round(float(both[d]), 4) for d in (1, 2, 3, 4)] == [0.0586, 0.0449, 0.0137, 0.0645]
    # Exercise 12.9: one occurrence in a four-token document, same collection model
    m_click, u_click = F(1, 2) * F(1, 4) + F(7, 32), F(7, 32)
    m_sh, u_sh = F(1, 2) * F(1, 4) + F(1, 16), F(1, 16)
    assert (m_click / u_click, m_sh / u_sh) == (F(11, 7), 3)
    A, B = m_click * u_sh, u_click * m_sh
    assert (A, B) == (F(11, 512), F(21, 512)) and [round(float(x), 4) for x in (A, B)] == [0.0215, 0.0410]
    print('   all asserts passed')


if __name__ == "__main__":
    reference_pass()
