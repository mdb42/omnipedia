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


RESULTS = {}


def compare(name, a, b):
    w = sum(1 for x, y in zip(a, b) if y > x + 1e-12)
    l = sum(1 for x, y in zip(a, b) if y < x - 1e-12)
    p = randtest(a, b)
    print(f"{name:44s} residual MAP {mean(a):.3f} -> {mean(b):.3f}  improved {w} harmed {l}  p {p:.4f}")
    RESULTS[name] = (round(mean(a), 3), round(mean(b), 3), w, l, p)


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

    # the page's two Cranfield tables (residual MAP before, after, improved, harmed; p)
    expected = {
        "TF-IDF -> Rocchio beta 0.75 gamma 0.15": (0.114, 0.258, 151, 45),
        "TF-IDF -> Rocchio beta 0.75 gamma 0 (positive only)": (0.114, 0.258, 144, 22),
        "TF-IDF -> Rocchio beta 0.5 gamma 0.5": (0.114, 0.236, 152, 44),
        "TF-IDF -> Ide regular": (0.114, 0.158, 84, 112),
        "TF-IDF -> Ide dec-hi": (0.114, 0.247, 131, 66),
        "BM25 -> RSJ reweighting": (0.115, 0.157, 133, 59),
        "BM25 -> RSJ reweighting + 10 offer-weight terms": (0.115, 0.204, 128, 67),
        "BM25 -> RSJ reweighting + 20 offer-weight terms": (0.115, 0.216, 124, 72),
    }
    for name, exp in expected.items():
        assert RESULTS[name][:4] == exp, (name, RESULTS[name])
        assert RESULTS[name][4] < 0.01
    for name in ("TF-IDF -> Rocchio beta 0.75 gamma 0.15", "BM25 -> RSJ reweighting"):
        assert RESULTS[name][4] == 1 / 20001      # the smallest p the 20,000-assignment test can give
    assert RESULTS["  (expansion over reweighting alone, 10 terms)"][:2] == (0.157, 0.204)
    assert round(RESULTS["  (expansion over reweighting alone, 10 terms)"][4], 3) == 0.001
    # gamma = 0: queries neither improved nor harmed
    assert len(qids) - 144 - 22 == 59
    # TF-IDF top 10: queries with no relevant document, and precision at 10
    zero = sum(1 for q in qids if not any(qrels[q].get(d, 0) > 0 for d in tfidf(queries[q])[:K]))
    nrel = mean([sum(1 for d in tfidf(queries[q])[:K] if qrels[q].get(d, 0) > 0) for q in qids])
    print(f"TF-IDF top 10: {zero} queries with no relevant document; mean relevant {nrel:.2f}, "
          f"nonrelevant {K - nrel:.2f}; precision at 10 {nrel / K:.3f}")
    assert zero == 34 and round(nrel / K, 3) == 0.228 and round(nrel, 1) == 2.3 and round(K - nrel, 1) == 7.7
    print("table asserts: ok")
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
        if "reference" not in sys.argv:
            experiments()

    print('\n== Reference pass (Nov 2026)')
    close = lambda a, b, tol=5e-4: abs(a - b) < tol
    q = "180"
    r0 = bim(queries[q])
    rel = [d for d in r0[:K] if qrels[q].get(d, 0) > 0]
    seen = set(r0[:K])
    S = len(rel)
    assert sorted(rel) == ["616", "617", "622"] and N == 1400

    # the RSJ weight is the log odds ratio of the smoothed estimates p_t and u_t
    print("RSJ weight from p_t = (s + 1/2)/(S + 1) and u_t = (df - s + 1/2)/(N - S + 1):")
    for t in sorted(set(queries[q])):
        s = sum(1 for d in rel if d in postings[t])
        p = (s + 0.5) / (S + 1)
        u = (df[t] - s + 0.5) / (N - S + 1)
        w = math.log(p / (1 - p)) + math.log((1 - u) / u)
        print(f"   {t:10s} s {s} df {df[t]:4d}  p {p:.3f}  u {u:.4f}  log odds ratio {w:.3f}  formula {rsj(s, S, df[t]):.3f}")
        assert abs(w - rsj(s, S, df[t])) < 1e-12
    assert close(rsj(3, 3, 34), 5.716) and close(rsj(2, 3, 144), 2.687) and close(rsj(0, 3, 31), 1.824)
    assert close(math.exp(rsj(2, 3, df["vari"])), 14.684, 5e-3) and df["vari"] == 144
    assert close(math.log((S + .5) / .5), 1.946) and S == 3
    # the part of the change that does not depend on df, and the part that does
    for t, s in (("height", 3), ("how", 0)):
        before, after = rsj(0, 0, df[t]), rsj(s, S, df[t])
        first = math.log((s + .5) / (S - s + .5))
        second = (after - first) - before
        print(f"   {t}: change {after - before:+.3f} = {first:+.3f} (relevant half) {second:+.3f} (nonrelevant half)")
    assert close(rsj(3, 3, 34) - rsj(0, 0, 34), 2.037) and close(rsj(0, 3, 31) - rsj(0, 0, 31), -1.948)

    # offer weight s * c_t against Robertson's selection value c_t (p_t - u_t), p_t = s/S, u_t = (df - s)/(N - S)
    cands = offer_candidates(q, rel)
    sel = sorted(((w * (s / S - (n - s) / (N - S)), t) for _, t, s, n, w in cands), key=lambda x: (-x[0], x[1]))
    top_offer = [c[1] for c in cands[:10]]
    top_sel = [t for _, t in sel[:10]]
    print("top 10 by offer weight:   ", top_offer)
    print("top 10 by c_t (p_t - u_t):", top_sel)
    print("   offer weight / S and selection value for the offer-weight top 10:")
    for o, t, s, n, w in cands[:10]:
        print(f"     {t:10s} s c_t / S = {o / S:.3f}   c_t (p_t - u_t) = {w * (s / S - (n - s) / (N - S)):.3f}")
    assert top_offer == ["km", "perige", "orbit", "satellit", "upper", "densiti", "chang", "200", "air", "determin"]
    # the offer-weight table: offer weight and c_t, rounded as the page prints them
    assert [(round(o, 3), round(w, 3), s_, n) for o, t, s_, n, w in cands[:10]] == [
        (21.505, 7.168, 3, 10), (21.505, 7.168, 3, 10), (19.512, 6.504, 3, 17), (17.349, 5.783, 3, 32),
        (16.53, 5.51, 3, 41), (14.031, 4.677, 3, 88), (12.948, 4.316, 3, 122), (12.09, 6.045, 2, 7),
        (11.545, 3.848, 3, 184), (9.775, 3.258, 3, 299)]
    selv = {t: v for v, t in sel}
    print(f"   selection value of h: {selv['h']:.3f}")
    assert [round(selv[t], 3) for t in ("km", "200", "chang", "determin", "h")] == [7.133, 4.008, 3.948, 2.568, 3.115]
    print("   same ten terms:", set(top_offer) == set(top_sel), " same order:", top_offer == top_sel)

    print("\nWorked problems")
    # residual average precision of query 180 from the ranks of its four unseen relevant documents
    w0 = {t: rsj(0, 0, df[t]) for t in set(queries[q]) if t in postings}
    w1 = rsj_weights(set(queries[q]), rel)
    b, a = residual(score_binary(w0), seen), residual(score_binary(w1), seen)
    jq = rq(q, seen)
    rb = sorted(b.index(d) + 1 for d, g in jq.items() if g > 0)
    ra = sorted(a.index(d) + 1 for d, g in jq.items() if g > 0)
    apb = sum((i + 1) / r for i, r in enumerate(rb)) / len(rb)
    apa = sum((i + 1) / r for i, r in enumerate(ra)) / len(ra)
    print(f"residual ranks before {rb} AP {apb:.4f}; after {ra} AP {apa:.4f}; residual collection {N - len(seen)}")
    assert rb == [10, 19, 25, 200] and ra == [1, 23, 29, 119] and N - len(seen) == 1390
    assert close(apb, 0.0863, 5e-5) and close(apa, 0.3060, 5e-5)
    assert close(apb, ap(b, jq), 1e-12) and close(apa, ap(a, jq), 1e-12)
    # a document's score before and after: 621, the one that rises to rank 1
    for d in ("621", "620"):
        tb = sorted(t for t in w0 if d in postings[t])
        print(f"   document {d} contains {tb}: score before {sum(w0[t] for t in tb):.3f}, after {sum(w1[t] for t in tb):.3f}")
    # the nine unseen documents above 621 before feedback, and what feedback does to them
    above = b[:b.index("621")]
    sc0 = lambda d: sum(w0[t] for t in w0 if d in postings[t])
    sc1 = lambda d: sum(w1[t] for t in w1 if d in postings[t])
    hd = [d for d in above if d in postings["how"] or d in postings["doe"]]
    rest = [d for d in above if d not in hd]
    print(f"   above 621 before: {len(above)}; with how or doe: {len(hd)}, best after {max(sc1(d) for d in hd):.3f}; "
          f"others {[(d, round(sc0(d), 3), round(sc1(d), 3)) for d in rest]}")
    assert len(above) == 9 and len(hd) == 7 and close(max(sc1(d) for d in hd), 9.382)
    assert all(close(sc0(d), 8.395) and close(sc1(d), 10.414) for d in rest)
    assert all(sorted(t for t in w0 if d in postings[t]) == ["altitud", "atmospher", "vari"] for d in rest)
    assert a[:3] == ["621", "799", "1166"] and all(close(sc1(d), 10.988) for d in a[:3])
    assert all(qrels[q].get(d, 0) <= 0 for d in ("799", "1166"))
    # a hypothetical: one more judged relevant document that contains altitud and not vari
    for t, s2 in (("altitud", 2), ("vari", 2)):
        print(f"   {t}: S = 4, s = {s2}: weight {rsj(s2, 4, df[t]):.3f}")
    assert close(rsj(2, 4, 45), 3.438) and close(rsj(2, 4, 144), 2.175)
    assert close(math.exp(rsj(2, 4, df["altitud"])), 31.115, 5e-3) and close(math.exp(rsj(2, 4, df["vari"])), 8.804, 5e-3)
    # the three-way tie at the top of the residual ranking after feedback, and what the tie-break is worth
    tied = [d for d in a if abs(sc1(d) - sc1("621")) < 1e-9]
    others = sorted(r for r in ra if r != 1)
    ap_at = lambda pos: (1 / pos + sum((i + 2) / r for i, r in enumerate(others))) / len(ra)
    print(f"   tied at the top after feedback: {tied}; AP with 621 first {ap_at(1):.3f}, second {ap_at(2):.3f}, "
          f"third {ap_at(3):.3f}; mean over the three orders {(ap_at(1) + ap_at(2) + ap_at(3)) / 3:.3f}")
    assert tied == ["621", "799", "1166"] and close(ap_at(1), apa, 1e-12)
    assert close(ap_at(3), 0.139) and close((ap_at(1) + ap_at(2) + ap_at(3)) / 3, 0.209)
    assert top_sel == ["km", "perige", "orbit", "satellit", "upper", "densiti", "200", "chang", "air", "h"]
    assert close(sum(w0[t] for t in ("height", "scale")), 6.945) and close(sum(w1[t] for t in ("height", "scale")), 10.988)

    # query 185: reweighting leaves the three unseen relevant abstracts where they were
    q = "185"
    r0 = bim(queries[q])
    rel = [d for d in r0[:K] if qrels[q].get(d, 0) > 0]
    seen = set(r0[:K])
    w0 = {t: rsj(0, 0, df[t]) for t in set(queries[q]) if t in postings}
    w1 = rsj_weights(set(queries[q]), rel)
    b, a = residual(score_binary(w0), seen), residual(score_binary(w1), seen)
    jq = rq(q, seen)
    rb = sorted(b.index(d) + 1 for d, g in jq.items() if g > 0)
    ra = sorted(a.index(d) + 1 for d, g in jq.items() if g > 0)
    svals = {t: sum(1 for d in rel if d in postings[t]) for t in w1}
    print(f"query 185: S {len(rel)}, s {svals}; residual ranks {rb} -> {ra}; AP {ap(b, jq):.3f} -> {ap(a, jq):.3f}")
    assert len(rel) == 6 and sum(1 for g in qrels[q].values() if g > 0) == 9
    assert svals == {"panel": 6, "flutter": 6, "experiment": 5, "studi": 2}
    assert rb == ra == [1, 6, 8] and round(ap(b, jq), 3) == round(ap(a, jq), 3) == 0.569
    print("reference asserts: ok")
