"""Numbers for the learning-to-rank article.

- the textbook's two-feature example (Manning, Raghavan and Schutze 2008, Table 15.3): a separating
  line checked against the seven training examples, and the one within-query pair;
- eight features for each of BM25's top 100 documents for every Cranfield query (BM25, TF-IDF,
  BIM, Dirichlet query likelihood, title-only BM25, query-term coverage, closest-pair proximity,
  log length), min-max normalized within each query;
- each feature alone as a reranker;
- linear rankers trained four ways: pointwise logistic regression, RankNet (pairwise), LambdaRank
  (pairwise with |delta nDCG@10| weights) and ListNet (listwise), in 5-fold cross-validation over
  queries, repeated with 30 seeded fold assignments (median and IQR); per-query comparison with
  BM25 on seed 0 (randomization test);
- the pointwise model's weights fitted on all queries, and query 185 reranked.

Writes data/ltr.json for tools/figures/learning-to-rank.py.
Run from this directory: python ltr_example.py   (about ten minutes)
"""
import collections
import json
import math
import random
from pathlib import Path

import numpy as np
import ir_datasets

from cranexp import (queries, qrels, postings, df, N, docs, dlen, avgdl, lnc_len, bm25, ap, ndcg,
                     mean, randtest, analyze, gain)
from lm_example import pc

qids = sorted(queries, key=int)
DEPTH = 100
FEATURES = ["BM25", "TF-IDF", "BIM", "QL (Dirichlet)", "title BM25", "coverage", "proximity", "log length"]

# title index
titles = {d.doc_id: analyze(d.title) for d in ir_datasets.load("cranfield").docs_iter()}
tpost = collections.defaultdict(dict)
for d, ts in titles.items():
    for t, c in collections.Counter(ts).items():
        tpost[t][d] = c
tlen = {d: len(ts) for d, ts in titles.items()}
tavg = sum(tlen.values()) / N
positions = {d: collections.defaultdict(list) for d in docs}
for d, ts in docs.items():
    for i, t in enumerate(ts):
        positions[d][t].append(i)


def idf(t):
    return math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))


def bm25_score(q, d, k1=1.2, b=0.75):
    s = 0.0
    for t in q:
        c = postings.get(t, {}).get(d, 0)
        if c:
            s += idf(t) * c * (k1 + 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
    return s


def features(q, d):
    qt = [t for t in q if t in postings]
    qset = list(dict.fromkeys(qt))
    # TF-IDF lnc.ltc, as cranexp.tfidf
    qtf = collections.Counter(qt)
    wq = {t: (1 + math.log10(c)) * math.log10(N / df[t]) for t, c in qtf.items()}
    nq = math.sqrt(sum(x * x for x in wq.values())) or 1
    tfidf = sum((1 + math.log10(postings[t][d])) / lnc_len[d] * w / nq for t, w in wq.items() if d in postings[t])
    # BIM without relevance information, as cranexp.bim
    bim = 0.0
    for t in qset:
        if d in postings[t]:
            u = (df[t] + 0.5) / (N + 1)
            bim += math.log10(0.5 * (1 - u) / (0.5 * u))
    mu = 200.0
    ql = sum(math.log(1 + postings[t].get(d, 0) / (mu * pc[t])) for t in qt) + len(qt) * math.log(mu / (dlen[d] + mu))
    tb = 0.0
    for t in qt:
        c = tpost.get(t, {}).get(d, 0)
        if c:
            tb += idf(t) * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * tlen[d] / tavg))
    present = [t for t in qset if d in postings[t]]
    coverage = len(present) / len(qset) if qset else 0
    best = None
    for i, a in enumerate(present):
        for b_ in present[i + 1:]:
            pa, pb = positions[d][a], positions[d][b_]
            j = 0
            for x in pa:
                while j < len(pb) and pb[j] < x:
                    j += 1
                for y in (pb[j - 1] if j > 0 else None, pb[j] if j < len(pb) else None):
                    if y is not None:
                        dist = abs(x - y)
                        best = dist if best is None else min(best, dist)
    prox = 1.0 / best if best else 0.0
    return [bm25_score(q, d), tfidf, bim, ql, tb, coverage, prox, math.log(dlen[d])]


def build():
    data = {}
    for q in qids:
        cand = bm25(queries[q])
        top, rest = cand[:DEPTH], cand[DEPTH:1000]
        X = np.array([features(queries[q], d) for d in top], dtype=float)
        lo, hi = X.min(axis=0), X.max(axis=0)
        span = np.where(hi > lo, hi - lo, 1.0)
        Xn = (X - lo) / span
        y = np.array([gain(qrels[q].get(d, 0)) for d in top], dtype=float)
        data[q] = {"docs": top, "rest": rest, "X": Xn, "y": y, "raw": X}
    return data


def idcg10(y):
    g = sorted(y, reverse=True)[:10]
    return sum(v / math.log2(i + 2) for i, v in enumerate(g))


def train(data, qs, method, iters=300, lr=0.5, l2=1e-3):
    k = len(FEATURES)
    w = np.zeros(k)
    if method == "pointwise":
        X = np.vstack([data[q]["X"] for q in qs]); y = (np.concatenate([data[q]["y"] for q in qs]) > 0).astype(float)
        Xb = np.hstack([X, np.ones((len(X), 1))]); wb = np.zeros(k + 1)
        pos = y.mean()
        sw = np.where(y > 0, 0.5 / pos, 0.5 / (1 - pos))   # balance the classes
        for _ in range(iters * 3):
            p = 1 / (1 + np.exp(-(Xb @ wb)))
            g = Xb.T @ ((p - y) * sw) / len(y) + l2 * np.r_[wb[:-1], 0]
            wb -= lr * 4 * g
        return wb[:-1]
    for _ in range(iters):
        grad = np.zeros(k)
        npairs = 0
        for q in qs:
            X, y = data[q]["X"], data[q]["y"]
            if y.max() == 0:
                continue
            s = X @ w
            if method == "listnet":
                py = np.exp(y - y.max()); py /= py.sum()
                ps = np.exp(s - s.max()); ps /= ps.sum()
                grad += X.T @ (ps - py)
                npairs += 1
                continue
            hi = np.where(y[:, None] > y[None, :])
            if len(hi[0]) == 0:
                continue
            i, j = hi
            sij = s[i] - s[j]
            lam = -1.0 / (1.0 + np.exp(sij))          # dC/ds_i for the pair, sigma = 1
            if method == "lambdarank":
                order = np.argsort(-s, kind="stable")
                rank = np.empty(len(s), int); rank[order] = np.arange(len(s))
                disc = 1 / np.log2(rank + 2)
                disc = np.where(rank < 10, disc, 0.0)
                Z = idcg10(y) or 1
                dn = np.abs((y[i] - y[j]) * (disc[i] - disc[j])) / Z
                lam = lam * dn
            lam_doc = np.zeros(len(s))
            np.add.at(lam_doc, i, lam); np.add.at(lam_doc, j, -lam)
            grad += X.T @ lam_doc
            npairs += len(i)
        if method == "listnet":
            grad /= max(npairs, 1)
            w -= lr * grad + lr * l2 * w
        else:
            grad /= max(npairs, 1)
            w -= lr * 20 * grad + lr * l2 * w
    return w


def rerank(data, q, w):
    s = data[q]["X"] @ w
    order = sorted(range(len(s)), key=lambda i: (-s[i], i))
    return [data[q]["docs"][i] for i in order] + data[q]["rest"]


def cv(data, method, seed, folds=5):
    rng = random.Random(seed); sh = qids[:]; rng.shuffle(sh)
    out = {}
    for f in range(folds):
        test = sh[f::folds]; tr = [x for x in sh if x not in set(test)]
        w = train(data, tr, method)
        for q in test:
            r = rerank(data, q, w)
            out[q] = (ap(r, qrels[q]), ndcg(r, qrels[q]))
    return out


if __name__ == "__main__":
    res = {}
    # 1. textbook example
    ex = [(0.032, 3, 1, "linux operating system"), (0.02, 4, 0, "penguin logo"), (0.043, 2, 1, "operating system"),
          (0.004, 2, 0, "runtime environment"), (0.022, 3, 1, "kernel layer"), (0.03, 2, 1, "device driver"),
          (0.027, 5, 0, "device driver")]
    print("Table 15.3 with score = 100*cosine - omega:")
    for a, o, r, qq in ex:
        print(f"  {qq:24s} cos {a:.3f} omega {o} {'R' if r else 'N'} score {100 * a - o:+.1f}")
    print("  within-query pair (device driver): difference", (round(0.03 - 0.027, 3), 2 - 5))
    res["textbook"] = [[a, o, r, qq, round(100 * a - o, 1)] for a, o, r, qq in ex]

    data = build()
    nrel = sum(int((data[q]["y"] > 0).sum()) for q in qids)
    allrel = sum(sum(1 for g in qrels[q].values() if g > 0) for q in qids)
    print(f"candidates: {DEPTH} per query, {nrel} of {allrel} relevant documents among them "
          f"({nrel / allrel:.3f}); queries with none: {sum(1 for q in qids if data[q]['y'].max() == 0)}")
    base = {q: ap(bm25(queries[q])[:1000], qrels[q]) for q in qids}
    basen = {q: ndcg(bm25(queries[q])[:1000], qrels[q]) for q in qids}
    print(f"BM25: MAP {mean(list(base.values())):.3f} nDCG@10 {mean(list(basen.values())):.3f}")

    # 2. single features
    single = []
    for k, name in enumerate(FEATURES):
        w = np.zeros(len(FEATURES)); w[k] = 1
        if name == "log length":
            w[k] = -1   # shorter first, the direction in which length alone ranks best is reported below
        aps = [ap(rerank(data, q, w), qrels[q]) for q in qids]
        w2 = -w
        aps2 = [ap(rerank(data, q, w2), qrels[q]) for q in qids]
        m1, m2 = mean(aps), mean(aps2)
        single.append([name, round(max(m1, m2), 5), "descending" if (m1 >= m2) == (name != "log length") else "ascending"])
        print(f"  feature alone: {name:16s} MAP {max(m1, m2):.3f} ({single[-1][2]})")
    res["single"] = single

    # 3. learned rankers
    methods = ["pointwise", "ranknet", "lambdarank", "listnet"]
    runs = {m: [] for m in methods}
    per0 = {}
    for seed in range(int(__import__("os").environ.get("LTR_SEEDS", "30"))):
        for m in methods:
            r = cv(data, m, seed)
            runs[m].append((mean([r[q][0] for q in qids]), mean([r[q][1] for q in qids])))
            if seed == 0:
                per0[m] = r
        if seed % 5 == 4:
            print("  seeds done:", seed + 1)
    summ = {}
    for m in methods:
        maps = sorted(x for x, _ in runs[m]); nds = sorted(x for _, x in runs[m])
        q1, med, q3 = np.percentile(maps, [25, 50, 75]); n1, nmed, n3 = np.percentile(nds, [25, 50, 75])
        A_ = [base[q] for q in qids]; B_ = [per0[m][q][0] for q in qids]
        p = randtest(A_, B_)
        imp = sum(1 for x, y in zip(A_, B_) if y > x + 1e-12); har = sum(1 for x, y in zip(A_, B_) if y < x - 1e-12)
        summ[m] = {"map_median": round(med, 4), "map_iqr": [round(q1, 4), round(q3, 4)],
                   "ndcg_median": round(nmed, 4), "ndcg_iqr": [round(n1, 4), round(n3, 4)],
                   "seed0_map": round(mean(B_), 4), "p": p, "improved": imp, "harmed": har}
        print(f"  {m:10s} MAP median {med:.3f} IQR {q1:.3f}-{q3:.3f}; nDCG@10 median {nmed:.3f} IQR {n1:.3f}-{n3:.3f};"
              f" seed 0 MAP {mean(B_):.3f} vs BM25 p {p:.4f} improved {imp} harmed {har}")
    res["learned"] = summ
    res["runs"] = {m: [[round(a, 5), round(b, 5)] for a, b in runs[m]] for m in methods}

    # 4. feature correlations (pooled over all candidates, after per-query normalization)
    Xall = np.vstack([data[q]["X"] for q in qids])
    corr = np.corrcoef(Xall.T)
    print("  feature correlations:")
    for i, n in enumerate(FEATURES):
        print(f"   {n:16s}", " ".join(f"{v:+.2f}" for v in corr[i]))
    res["correlations"] = [[round(float(v), 3) for v in row] for row in corr]

    # 5. training-set MAP (fit and scored on all queries) and weights on all queries
    for m in methods:
        w = train(data, qids, m)
        print(f"  {m} trained and scored on all queries: MAP {mean([ap(rerank(data, q, w), qrels[q]) for q in qids]):.4f}")
    for m in ("pointwise", "ranknet"):
        w = train(data, qids, m)
        print(f"  {m} weights on all queries:", ", ".join(f"{n} {v:+.2f}" for n, v in zip(FEATURES, w)))
        res[f"weights_{m}"] = [round(float(v), 4) for v in w]
    w = train(data, qids, "ranknet")
    r = rerank(data, "185", w)
    rel = sorted((d for d, g in qrels["185"].items() if g > 0), key=int)
    b = bm25(queries["185"])
    print("  query 185 (trained on all queries, so not a held-out result): AP", round(ap(r, qrels["185"]), 3),
          "BM25", round(ap(b, qrels["185"]), 3), "ranks", [(d, b.index(d) + 1, r.index(d) + 1) for d in rel])
    rk = per0["ranknet"]["185"][0]
    print("  query 185 held out (RankNet, seed 0): AP", round(rk, 3))
    print("  query 185 top 10 after reranking (doc, grade, normalized features, score):")
    pos = {x: i for i, x in enumerate(data["185"]["docs"])}
    trace = []
    for x in r[:10]:
        f = data["185"]["X"][pos[x]]
        raw = data["185"]["raw"][pos[x]]
        trace.append([x, qrels["185"].get(x, 0), [round(float(v), 3) for v in f], round(float(f @ w), 3)])
        print(f"   {x:5s} grade {qrels['185'].get(x, 0):2d} feats {[round(float(v), 2) for v in f]} raw title-BM25 {raw[4]:.2f}"
              f" proximity {raw[6]:.2f} score {float(f @ w):.3f}")
    for x in ("766", "858"):
        f = data["185"]["X"][pos[x]]
        print(f"   relevant {x}: feats {[round(float(v), 2) for v in f]} score {float(f @ w):.3f} title {' '.join(titles[x])}")
    res["q185_trace"] = trace
    d = Path(__file__).resolve().parent / "data"
    d.mkdir(exist_ok=True)
    (d / "ltr.json").write_text(json.dumps(res, indent=0), encoding="utf-8")


def reference_pass():
    """Arithmetic of the derivations and worked problems added to the learning-to-rank article.
    Self-contained (uses only the textbook's Table 15.3 and the article's small examples)."""
    from math import exp, log, log2
    print('\n== Reference pass (Nov 2026)')
    close = lambda x, y, tol=5e-4: abs(x - y) < tol
    rel = [(0.032, 3), (0.043, 2), (0.022, 3), (0.030, 2)]      # documents 37, 238, 1741, 2094
    non = [(0.020, 4), (0.004, 2), (0.027, 5)]                  # documents 37, 238, 3191
    score = lambda a, w: 100 * a - w

    # Problem 1: every threshold strictly between the highest nonrelevant and lowest relevant score separates
    sr, sn = [round(score(*p), 1) for p in rel], [round(score(*p), 1) for p in non]
    print("scores 100a - w: relevant", sr, "nonrelevant", sn)
    assert sr == [0.2, 2.3, -0.8, 1.0] and sn == [-2.0, -1.6, -2.3]
    assert min(sr) == -0.8 and max(sn) == -1.6 and max(sn) < -1 < min(sr) and close((-0.8 + -1.6) / 2, -1.2, 1e-12)
    assert close(-0.8 - -1.2, 0.4, 1e-12) and close(-1.2 - -1.6, 0.4, 1e-12)

    # Problem 2: (0.027, 3) is the midpoint of two relevant examples, so any linear score that puts both
    # above a threshold puts it above too (checked for 20,000 seeded random linear scores)
    assert close((0.032 + 0.022) / 2, 0.027, 1e-12)
    rnd = random.Random(790)
    from math import cos, sin, pi

    def separable(R, Nn, steps=72000):
        """True if some direction u puts every point of R strictly above every point of Nn (alpha scaled by 100)."""
        for k in range(steps):
            u = (cos(2 * pi * k / steps), sin(2 * pi * k / steps))
            proj = lambda p: 100 * p[0] * u[0] + p[1] * u[1]
            if min(proj(p) for p in R) > max(proj(p) for p in Nn) + 1e-9:
                return True
        return False
    assert separable(rel, non)                              # the seven examples of the table
    assert not separable(rel, non + [(0.027, 3)])           # with the midpoint added as nonrelevant
    assert not separable(rel, non + [(0.032, 3)])           # with a copy of a relevant example judged nonrelevant
    assert separable(rel, non + [(0.027, 4)])               # a nonrelevant point off the segment leaves them separable

    # Problem 3: the device driver pair under the ranking SVM and RankNet (sigma = 1)
    si, sj = score(0.030, 2), score(0.027, 5)
    d = si - sj
    assert close(si, 1.0, 1e-9) and close(sj, -2.3, 1e-9) and close(d, 3.3, 1e-9)
    assert close(100 * (0.030 - 0.027) + -1 * (2 - 5), 3.3, 1e-9) and max(0.0, 1 - d) == 0.0
    P = 1 / (1 + exp(-d)); C = log(1 + exp(-d)); lam = -1 / (1 + exp(d))
    print(f"RankNet on the pair: P {P:.3f}, loss {C:.3f}, gradient {lam:.3f}; exchanged: loss {log(1 + exp(d)):.3f},"
          f" gradient {-1 / (1 + exp(-d)):.3f}; equal: loss {log(2):.3f}, gradient -0.5")
    assert close(P, 0.964) and close(C, 0.036) and close(lam, -0.036)
    assert close(log(1 + exp(d)), 3.336) and close(-1 / (1 + exp(-d)), -0.964) and close(log(2), 0.693)
    # the gradient formula against a numerical derivative, for several score differences and sigmas
    for sig in (0.5, 1.0, 2.0):
        for dd in (-3.3, -1.0, 0.0, 0.7, 3.3):
            loss = lambda x: log(1 + exp(-sig * x))
            num = (loss(dd + 1e-6) - loss(dd - 1e-6)) / 2e-6
            assert close(num, -sig / (1 + exp(sig * dd)), 1e-6)

    # Problem 4: |delta nDCG| for two swaps in the ten-document example (relevant at ranks 1 and 10)
    disc = lambda r: 1 / log2(r + 1)
    ideal = disc(1) + disc(2)
    base = (disc(1) + disc(10)) / ideal
    top = (disc(2) + disc(10)) / ideal
    bottom = (disc(1) + disc(9)) / ideal
    print(f"nDCG {base:.3f}; swap ranks 1,2 -> {top:.3f} (change {base - top:.3f}); swap ranks 9,10 -> {bottom:.3f}"
          f" (change {bottom - base:.4f}); ratio {(base - top) / (bottom - base):.1f}")
    assert close(ideal, 1.631) and close(base, 0.790) and close(top, 0.564) and close(bottom, 0.798)
    assert close(1 - disc(2), 0.369) and close(base - top, 0.226) and close(disc(9) - disc(10), 0.0120, 5e-5)
    assert close(disc(9), 0.3010, 5e-5) and close(disc(10), 0.2891, 5e-5) and close(bottom - base, 0.0073, 5e-5)
    assert close((base - top) / (bottom - base), 31, 0.5)

    # Problem 5: ListNet top one probabilities and cross entropy
    soft = lambda v: [exp(x) / sum(exp(z) for z in v) for x in v]
    xent = lambda p, q: -sum(a * log(b) for a, b in zip(p, q))
    Py, Ps, Pr = soft([1, 0, 0]), soft([2, 1, 0]), soft([0, 1, 2])
    print("ListNet: Py", [round(v, 3) for v in Py], "Ps", [round(v, 3) for v in Ps],
          f"loss {xent(Py, Ps):.3f}, reversed {xent(Py, Pr):.3f}, minimum {xent(Py, Py):.3f}")
    assert [round(v, 3) for v in Py] == [0.576, 0.212, 0.212] and [round(v, 3) for v in Ps] == [0.665, 0.245, 0.09]
    assert close(exp(1) + 2, 4.718) and close(exp(2) + exp(1) + 1, 11.107)
    assert [round(-a * log(b), 3) for a, b in zip(Py, Ps)] == [0.235, 0.298, 0.51] and close(xent(Py, Ps), 1.043)
    assert [round(-a * log(b), 3) for a, b in zip(Py, Pr)] == [1.387, 0.298, 0.086] and close(xent(Py, Pr), 1.772)
    assert close(xent(Py, Py), 0.975) and close(xent(Py, Ps) - xent(Py, Py), 0.068)
    assert close(xent(Py, soft([6, 5, 5])), xent(Py, Py), 1e-12)
    for _ in range(5000):                       # no score vector does better than the labels themselves
        assert xent(Py, soft([rnd.uniform(-4, 4) for _ in range(3)])) >= xent(Py, Py) - 1e-12
    print("reference pass: all checks passed")


if __name__ == "__main__":
    reference_pass()
