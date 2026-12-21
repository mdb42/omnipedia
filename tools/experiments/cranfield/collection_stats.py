"""Numbers for the test-collections article.

1. The structure of the Cranfield collection as ir_datasets distributes it: documents, queries,
   judgments, relevant documents per query, grades, query and document lengths.
2. Tuning on the test topics: BM25's k1 and b chosen on one half of the queries and evaluated on
   the other half, over 30 random splits (seeds 0-29), reported as median and IQR.

Writes data/collection_stats.json for tools/figures/test-collections.py.
Run from this directory with a Python that has ir_datasets and nltk.
"""
import collections
import json
import random
import re
import statistics
from pathlib import Path

from evalruns import (ds, RAW_DOCS, RAW_QUERIES, QIDS, QRELS, REL, index, bm25, ap, mean, analyzer)

out = {}

# ---- 1. structure ----------------------------------------------------------------------
nrel = [len(REL[q]) for q in QIDS]
grades = collections.Counter(g for q in QIDS for g in QRELS[q].values())
neg = [(q, d) for q in QIDS for d, g in QRELS[q].items() if g == -1]
neg_docs = collections.Counter(d for _, d in neg)
raw_words = [len(re.findall(r"[a-z0-9]+", RAW_QUERIES[q].lower())) for q in QIDS]
an = analyzer()
qterms = [len(an(RAW_QUERIES[q])) for q in QIDS]
dlen = [len(analyzer(stem=False, stop=False)(t)) for t in RAW_DOCS.values()]
empty_docs = sum(1 for t in RAW_DOCS.values() if len(t.split()) < 3)

def quart(xs):
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return q[0], statistics.median(xs), q[2]

out["structure"] = {
    "docs": len(RAW_DOCS), "queries": len(QIDS),
    "judged_pairs_listed": sum(len(QRELS[q]) for q in QIDS),
    "relevant_pairs": sum(nrel),
    "rel_per_query_mean": mean(nrel), "rel_per_query_quartiles": quart(nrel),
    "rel_per_query_min": min(nrel), "rel_per_query_max": max(nrel),
    "rel_hist": sorted(collections.Counter(nrel).items()),
    "queries_with_le3_rel": sum(1 for n in nrel if n <= 3),
    "queries_with_ge20_rel": sum(1 for n in nrel if n >= 20),
    "grades": sorted(grades.items()),
    "neg_entries": len(neg), "neg_queries": len({q for q, _ in neg}), "neg_docs": neg_docs.most_common(5),
    "query_words_mean": mean(raw_words), "query_words_quartiles": quart(raw_words),
    "query_terms_after_analysis_mean": mean(qterms),
    "doc_words_mean": mean(dlen), "doc_words_quartiles": quart(dlen),
    "near_empty_docs": empty_docs,
    "pairs_total": len(RAW_DOCS) * len(QIDS),
}
# grade mix per query: fraction of relevant documents at grades 1-2
out["structure"]["share_grade_1_2"] = sum(grades[g] for g in (1, 2)) / sum(nrel)

# an example query with its judgments (query 1 in ir_datasets numbering)
ex = "1"
out["example"] = {
    "qid": ex, "text": RAW_QUERIES[ex].strip(),
    "judged": sorted(((d, g) for d, g in QRELS[ex].items()), key=lambda x: (x[1] if x[1] > 0 else 9, int(x[0]))),
    "titles": {d.doc_id: " ".join(d.title.split()) for d in ds.docs_iter() if d.doc_id in QRELS[ex]},
}

# where BM25 ranks each query's single -1 document
_ix = index()
_neg = {q: [d for d, g in QRELS[q].items() if g == -1][0] for q in QIDS}
_r = {q: bm25(_ix, _ix.q(q)) for q in QIDS}
out["structure"]["neg_doc_rank1"] = sum(1 for q in QIDS if _r[q][0] == _neg[q])
out["structure"]["neg_doc_top10"] = sum(1 for q in QIDS if _neg[q] in _r[q][:10])

# ---- 2. tuning on the test topics ------------------------------------------------------
ix = index()
K1 = [0.3, 0.6, 0.9, 1.2, 1.5, 2.0, 3.0]
B = [0.0, 0.25, 0.5, 0.75, 1.0]
apq = {}
for k1 in K1:
    for b in B:
        apq[(k1, b)] = {q: ap(bm25(ix, ix.q(q), k1, b), REL[q]) for q in QIDS}
default = (1.2, 0.75)
splits = []
for seed in range(30):
    rng = random.Random(seed)
    sh = QIDS[:]
    rng.shuffle(sh)
    dev, test = sh[:112], sh[112:]
    best = max(apq, key=lambda c: (mean(apq[c][q] for q in dev), -c[0], -c[1]))
    rec = {
        "seed": seed, "best": best,
        "dev_default": mean(apq[default][q] for q in dev), "dev_best": mean(apq[best][q] for q in dev),
        "test_default": mean(apq[default][q] for q in test), "test_best": mean(apq[best][q] for q in test),
    }
    rec["dev_gain"] = rec["dev_best"] - rec["dev_default"]
    rec["test_gain"] = rec["test_best"] - rec["test_default"]
    rec["optimism"] = rec["dev_best"] - rec["test_best"]
    splits.append(rec)

def mq(key):
    xs = [s[key] for s in splits]
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return {"median": statistics.median(xs), "q1": q[0], "q3": q[2]}

best_all = max(apq, key=lambda c: mean(apq[c].values()))
out["tuning"] = {
    "grid": {"k1": K1, "b": B},
    "map_grid_all": {f"{k1},{b}": mean(apq[(k1, b)].values()) for k1 in K1 for b in B},
    "best_on_all": best_all, "map_best_on_all": mean(apq[best_all].values()),
    "map_default_all": mean(apq[default].values()),
    "splits": splits,
    "dev_gain": mq("dev_gain"), "test_gain": mq("test_gain"), "optimism": mq("optimism"),
    "test_gain_negative": sum(1 for s in splits if s["test_gain"] < 0),
    "chosen": collections.Counter(f"{s['best'][0]},{s['best'][1]}" for s in splits).most_common(),
}

# ---- 3. checks: every number the test-collections page takes from this script ---------
import nltk  # noqa: E402

s, t = out["structure"], out["tuning"]
g = dict(s["grades"])
neg_distinct = len(neg_docs)
by_dev = sorted(t["splits"], key=lambda r: r["dev_gain"])
top10_test = mean(r["test_gain"] for r in by_dev[-10:])
bottom10_test = mean(r["test_gain"] for r in by_dev[:10])
ex_grades = collections.Counter(gr for _, gr in out["example"]["judged"])
assert s["docs"] == 1400 and s["queries"] == 225 and s["pairs_total"] == 315000
assert s["judged_pairs_listed"] == 1837 and s["relevant_pairs"] == 1612
assert round(s["rel_per_query_mean"], 1) == 7.2
assert tuple(s["rel_per_query_quartiles"]) == (4, 6, 9)
assert s["rel_per_query_min"] == 1 and s["rel_per_query_max"] == 39
assert s["queries_with_le3_rel"] == 54
assert (g[1], g[2], g[3], g[4], g[-1]) == (128, 387, 734, 363, 225)
assert s["neg_entries"] == 225 and s["neg_queries"] == 225 and neg_distinct == 128
assert s["query_words_quartiles"][1] == 17
assert round(s["query_terms_after_analysis_mean"], 1) == 12.0
assert s["doc_words_quartiles"][1] == 153.5          # "median about 150 words"
assert s["near_empty_docs"] == 2
assert s["neg_doc_rank1"] == 91 and s["neg_doc_top10"] == 162
assert sum(1 for _, gr in out["example"]["judged"] if gr > 0) == 28
assert (ex_grades[1], ex_grades[2], ex_grades[3], ex_grades[4]) == (0, 7, 14, 7)
assert [d for d, gr in out["example"]["judged"] if gr == -1] == ["486"]
assert tuple(t["best_on_all"]) == (3.0, 0.5)
assert round(t["map_best_on_all"], 3) == 0.312 and round(t["map_default_all"], 3) == 0.307
assert [round(t["dev_gain"][k], 4) for k in ("median", "q1", "q3")] == [0.0071, 0.0059, 0.0106]
assert [round(t["test_gain"][k], 4) for k in ("median", "q1", "q3")] == [0.0020, -0.0004, 0.0043]
assert t["test_gain_negative"] == 8
assert round(top10_test, 4) == -0.0019 and round(bottom10_test, 4) == 0.0045

Path("data").mkdir(exist_ok=True)
Path("data/collection_stats.json").write_text(json.dumps(out, indent=1))
s = out["structure"]
print(json.dumps({k: v for k, v in s.items() if k != "rel_hist"}, indent=0))
print("rel_hist", s["rel_hist"])
print("example", out["example"]["text"], out["example"]["judged"])
t = out["tuning"]
print("best on all", t["best_on_all"], round(t["map_best_on_all"], 4), "default", round(t["map_default_all"], 4))
for k in ("dev_gain", "test_gain", "optimism"):
    print(k, {a: round(b, 4) for a, b in t[k].items()})
print("test gain negative in", t["test_gain_negative"], "of 30; chosen", t["chosen"])
print("-1 document at BM25 rank 1:", out["structure"]["neg_doc_rank1"], "in top 10:", out["structure"]["neg_doc_top10"])
print("distinct -1 documents:", neg_distinct)
print("held-out gain, mean of the 10 splits with the largest tuning gains:", round(top10_test, 4),
      "and of the 10 with the smallest:", round(bottom10_test, 4))
print("nltk", nltk.__version__, "(Porter stemmer, original algorithm); all checks passed")
