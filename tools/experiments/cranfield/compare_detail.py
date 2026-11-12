"""Further numbers for the comparing-ranking-models article (cranexp.py has the main table).

- per-query average precision of each model, and interpolated precision at 11 recall levels;
- a bootstrap confidence interval for the BM25 minus TF-IDF difference in MAP (seeded);
- Holm's adjustment of the three pairwise p values;
- a paired t test for comparison with the randomization test;
- the top five documents of each model for one query, with their relevance grades;
- the queries for which Boolean AND returns anything.
Writes data/compare.json for tools/figures/comparing-ranking-models.py.

Run from this directory: python compare_detail.py
"""
import json
import math
import random
from pathlib import Path

from cranexp import (queries, qrels, boolean_and, tfidf, bim, bm25, ap, mean, randtest, docs)

qids = sorted(queries, key=int)
MODELS = [("Boolean AND", boolean_and), ("BIM", bim), ("TF-IDF", tfidf), ("BM25", bm25)]
LEVELS = [i / 10 for i in range(11)]


def interp_pr(rank, judged):
    rel = {d for d, g in judged.items() if g > 0}
    R = len(rel)
    pts, h = [], 0
    for k, d in enumerate(rank, 1):
        if d in rel:
            h += 1
            pts.append((h / R, h / k))
    return [max([p for r, p in pts if r >= lv - 1e-12], default=0.0) for lv in LEVELS]


runs = {name: {q: m(queries[q])[:1000] for q in qids} for name, m in MODELS}
apq = {name: [ap(runs[name][q], qrels[q]) for q in qids] for name, _ in MODELS}
pr = {name: [mean([interp_pr(runs[name][q], qrels[q])[i] for q in qids]) for i in range(11)]
      for name, _ in MODELS}
for name, _ in MODELS:
    print(f"{name:12s} MAP {mean(apq[name]):.4f}  interpolated P at R=0,.5,1: "
          f"{pr[name][0]:.3f} {pr[name][5]:.3f} {pr[name][10]:.3f}")

# bootstrap CI for the mean difference BM25 - TF-IDF (resample queries)
d = [y - x for x, y in zip(apq["TF-IDF"], apq["BM25"])]
rng = random.Random(11)
boots = sorted(mean([d[rng.randrange(len(d))] for _ in d]) for _ in range(10000))
print(f"BM25 - TF-IDF: mean {mean(d):.4f}, 95% bootstrap CI [{boots[249]:.4f}, {boots[9749]:.4f}]")

# paired t test
n = len(d)
sd = math.sqrt(sum((x - mean(d)) ** 2 for x in d) / (n - 1))
t = mean(d) / (sd / math.sqrt(n))
try:
    from scipy import stats
    pt = 2 * stats.t.sf(abs(t), n - 1)
except ImportError:
    pt = math.erfc(abs(t) / math.sqrt(2))  # normal approximation, n = 225
print(f"paired t = {t:.3f}, two-sided p = {pt:.4f}")

# Holm over the three pairwise tests (randomization p values, 20000 trials, seed 1 as cranexp)
pairs = [("TF-IDF", "BIM"), ("BM25", "BIM"), ("BM25", "TF-IDF")]
ps = [(randtest(apq[b], apq[a]), f"{a} vs {b}") for a, b in pairs]
ps_sorted = sorted(ps)
running = 0
for i, (p, lab) in enumerate(ps_sorted):
    adj = min(1.0, max(running, (len(ps) - i) * p))
    running = adj
    print(f"Holm: {lab}: raw p {p:.4f} adjusted {adj:.4f}")

# a query where BM25 and TF-IDF differ most, both directions
diffs = sorted(zip(d, qids))
for delta, q in (diffs[0], diffs[-1]):
    print(f"\nquery {q} (BM25 - TF-IDF AP {delta:+.3f}): {' '.join(queries[q])}")
    for name, _ in MODELS[1:]:
        top = runs[name][q][:5]
        print(f"  {name:7s} AP {ap(runs[name][q], qrels[q]):.3f} top5:",
              [(dd, qrels[q].get(dd, 0), len(docs[dd])) for dd in top])
    print("  relevant:", sorted(((g, dd) for dd, g in qrels[q].items() if g > 0)))

# per-term contributions for query 17's relevant document 106 and BM25's top document 1108
import collections
from cranexp import postings, df, N, lnc_len, dlen, avgdl
q = queries["17"]
qtf = collections.Counter(t for t in q if t in postings)
wq = {t: (1 + math.log10(c)) * math.log10(N / df[t]) for t, c in qtf.items()}
nq = math.sqrt(sum(x * x for x in wq.values()))
print("\nquery 17 per-term contributions")
for dd in ["106", "1108"]:
    print(f" doc {dd} length {dlen[dd]} lnc length {lnc_len[dd]:.3f} rank BM25 {runs['BM25']['17'].index(dd) + 1}"
          f" rank TF-IDF {runs['TF-IDF']['17'].index(dd) + 1}")
    s1 = s2 = 0
    for t in qtf:
        c = postings[t].get(dd, 0)
        if not c:
            continue
        a = (1 + math.log10(c)) / lnc_len[dd] * wq[t] / nq
        idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
        b = qtf[t] * idf * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * dlen[dd] / avgdl))
        s1 += a
        s2 += b
        print(f"   {t:10s} tf {c} df {df[t]:4d} qtf {qtf[t]}  TF-IDF {a:.4f}  BM25 {b:.3f}")
    print(f"   total TF-IDF {s1:.4f}  BM25 {s2:.3f}")

nonempty = [q for q in qids if runs["Boolean AND"][q]]
print("\nBoolean AND nonempty:", [(q, len(queries[q]), len(runs['Boolean AND'][q]),
                                   round(ap(runs['Boolean AND'][q], qrels[q]), 3)) for q in nonempty])
ql = [len(set(queries[q])) for q in qids]
print("distinct query terms: mean", round(mean(ql), 2), "min", min(ql), "max", max(ql))

# the unit's running query 185 under each model, and where it falls among the 225 queries
q = "185"
rel = {dd for dd, g in qrels[q].items() if g > 0}
print(f"\nquery 185: {' '.join(queries[q])}; {len(rel)} relevant")
for name, _ in MODELS:
    r = runs[name][q]
    print(f"  {name:12s} AP {ap(r, qrels[q]):.3f}  returned {len(r)}  relevant ranks",
          sorted(r.index(dd) + 1 for dd in rel if dd in r))
dq = dict(zip(qids, d))
print(f"  BM25 - TF-IDF on query 185: {dq[q]:+.4f}; queries with a larger |difference|:",
      sum(1 for x in d if abs(x) > abs(dq[q])))

out = Path(__file__).resolve().parent / "data"
out.mkdir(exist_ok=True)
(out / "compare.json").write_text(json.dumps({
    "qids": qids,
    "ap": {k: [round(x, 5) for x in v] for k, v in apq.items()},
    "pr": {k: [round(x, 5) for x in v] for k, v in pr.items()},
    "levels": LEVELS}, indent=0), encoding="utf-8")
