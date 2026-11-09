"""Cranfield numbers for the Retrieval Evaluation measure articles.

Checks that the runs reproduce comparing-ranking-models (MAP, P@10, nDCG@10 of BIM, TF-IDF and
BM25), then computes: per-query AP of BM25 (distribution, median, extremes), GMAP, 11-point
averaged precision-recall curves, a precision/recall/F1 sweep and ROC for one query, nDCG with
graded vs binary gain, and the effect of tie-breaking conventions on MAP.

Writes cranfield_measures.json next to this file for the figure scripts.

    python cranfield_measures.py
"""
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cranruns import Cranfield  # noqa: E402
from measures import average_precision, precision_at, interpolated  # noqa: E402

LEVELS = [i / 10 for i in range(11)]


def gain(g):          # Cranfield grade 1 (complete answer) .. 4 (minimum interest); 5 - grade
    return 5 - g if g > 0 else 0


def ndcg10(rank, judged, binary=False):
    gf = (lambda g: 1 if g > 0 else 0) if binary else gain
    d = sum(gf(judged.get(x, 0)) / math.log2(i + 1) for i, x in enumerate(rank[:10], 1))
    ideal = sorted((gf(g) for g in judged.values()), reverse=True)[:10]
    i = sum(g / math.log2(k + 1) for k, g in enumerate(ideal, 1))
    return d / i if i else 0


def main():
    c = Cranfield()
    qids = c.qids()
    out = {}
    print("docs", c.N, "queries", len(qids))
    runs = {m: {q: c.ranking(m, q) for q in qids} for m in ('BIM', 'TF-IDF', 'BM25')}
    expected = {'BIM': (0.220, 0.172, 0.268), 'TF-IDF': (0.294, 0.228, 0.356), 'BM25': (0.307, 0.234, 0.368)}
    for m, r in runs.items():
        aps = [average_precision(r[q], c.qrels[q]) for q in qids]
        p10 = statistics.mean(precision_at(r[q], c.qrels[q], 10) for q in qids)
        nd = statistics.mean(ndcg10(r[q], c.qrels[q]) for q in qids)
        mp = statistics.mean(aps)
        gm = math.exp(statistics.mean(math.log(max(a, 1e-5)) for a in aps))
        print(f"{m:7s} MAP {mp:.3f} P@10 {p10:.3f} nDCG@10 {nd:.3f}  GMAP {gm:.3f}  median AP {statistics.median(aps):.3f}")
        assert tuple(round(x, 3) for x in (mp, p10, nd)) == expected[m], "does not reproduce comparing-ranking-models"
        out[m] = {'ap': dict(zip(qids, aps)), 'map': mp, 'gmap': gm}
        # 11-point averaged interpolated precision
        curves = []
        for q in qids:
            R = sum(1 for g in c.qrels[q].values() if g > 0)
            rels = [1 if c.qrels[q].get(d, 0) > 0 else 0 for d in r[q]]
            curves.append(interpolated(rels, R, LEVELS))
        avg = [statistics.mean(cv[i] for cv in curves) for i in range(11)]
        out[m]['pr11'] = avg
        print("   11-pt:", ' '.join(f"{x:.3f}" for x in avg), " mean", f"{statistics.mean(avg):.3f}")

    for k in ('map', 'gmap'):
        print(f"BM25 over TF-IDF, {k}: {100 * (out['BM25'][k] / out['TF-IDF'][k] - 1):.1f} percent")
    aps = sorted(out['BM25']['ap'].values())
    nrel = {q: sum(1 for g in c.qrels[q].values() if g > 0) for q in qids}
    print("BM25 per-query AP: min", f"{aps[0]:.3f}", "max", f"{aps[-1]:.3f}",
          "quartiles", [f"{x:.3f}" for x in statistics.quantiles(aps, n=4)],
          "AP=1:", sum(1 for a in aps if a > 0.9999), "AP<0.1:", sum(1 for a in aps if a < 0.1),
          "AP>=0.5:", sum(1 for a in aps if a >= 0.5), "AP=0:", sum(1 for a in aps if a == 0))
    # share of MAP from the top quarter of queries
    top = sorted(aps, reverse=True)[:len(aps) // 4]
    print("share of the AP total contributed by the best 25% of queries:", f"{sum(top) / sum(aps):.3f}")
    # relevant-count vs AP correlation
    xs = [nrel[q] for q in qids]; ys = [out['BM25']['ap'][q] for q in qids]
    print("relevant docs per query: min", min(xs), "median", statistics.median(xs), "max", max(xs))
    print("Spearman-free check, Pearson r(R, AP):", f"{statistics.correlation(xs, ys):.3f}")
    out['nrel'] = nrel
    below = [q for q in qids if nrel[q] < 10]
    print("queries with fewer than 10 relevant:", len(below), " mean best possible P@10:",
          f"{statistics.mean(min(nrel[q], 10) / 10 for q in qids):.3f}",
          " BM25 P@10 as share of that ceiling:",
          f"{statistics.mean(precision_at(runs['BM25'][q], c.qrels[q], 10) for q in qids) / statistics.mean(min(nrel[q], 10) / 10 for q in qids):.3f}")
    # reciprocal rank and R-precision for BM25
    rrs = []; rps = []
    for q in qids:
        rk = next((i for i, d in enumerate(runs['BM25'][q], 1) if c.qrels[q].get(d, 0) > 0), None)
        rrs.append(1 / rk if rk else 0)
        rps.append(sum(1 for d in runs['BM25'][q][:nrel[q]] if c.qrels[q].get(d, 0) > 0) / nrel[q])
    print(f"BM25 MRR {statistics.mean(rrs):.3f}, first result relevant for {sum(1 for x in rrs if x == 1)} queries,"
          f" mean R-precision {statistics.mean(rps):.3f}")

    # graded vs binary nDCG@10 for BM25: how often do they order TF-IDF vs BM25 differently per query
    flips = 0; diffs = []
    for q in qids:
        a = ndcg10(runs['BM25'][q], c.qrels[q]) - ndcg10(runs['TF-IDF'][q], c.qrels[q])
        b = ndcg10(runs['BM25'][q], c.qrels[q], True) - ndcg10(runs['TF-IDF'][q], c.qrels[q], True)
        if a * b < 0: flips += 1
    print("queries where graded and binary nDCG@10 disagree on BM25 vs TF-IDF:", flips)
    for m in ('BIM', 'TF-IDF', 'BM25'):
        print(f"  {m} binary nDCG@10 {statistics.mean(ndcg10(runs[m][q], c.qrels[q], True) for q in qids):.3f}")

    # one query for the P/R/F sweep and ROC: BM25, R >= 20, AP close to the median
    cands = sorted((q for q in qids if nrel[q] >= 20), key=lambda q: abs(out['BM25']['ap'][q] - statistics.median(aps)))
    q = cands[0]
    full = c.ranking('BM25', q, depth=c.N)
    # documents BM25 does not score are appended in docno order so the ROC reaches (1, 1)
    rest = sorted((d for d in c.docs if d not in set(full)), key=int)
    full = full + rest
    R = nrel[q]
    rels = [1 if c.qrels[q].get(d, 0) > 0 else 0 for d in full]
    print(f"sweep query {q}: R={R}, AP={out['BM25']['ap'][q]:.3f}, text: {c.qtext[q][:90]}")
    hits = 0; sweep = []
    for k, r in enumerate(rels, 1):
        hits += r
        P, Rc = hits / k, hits / R
        F = 2 * P * Rc / (P + Rc) if hits else 0
        sweep.append((k, hits, P, Rc, F))
    best = max(sweep, key=lambda x: x[4])
    print(f"  best F1 {best[4]:.3f} at k={best[0]} (P={best[2]:.3f}, R={best[3]:.3f})")
    for k in (9, 10, 20, 50, 100, 173, 200, 783, 1400):
        s = sweep[k - 1]
        print(f"  k={k}: hits {s[1]} P {s[2]:.3f} R {s[3]:.3f} F1 {s[4]:.3f} FPR {(k - s[1]) / (c.N - R):.4f}")
    # ROC area
    auc = 0; tp = 0; fp = 0
    for r in rels:
        if r: tp += 1
        else: auc += tp; fp += 1
    auc /= (R * (c.N - R))
    print(f"  ROC AUC {auc:.3f}")
    out['sweep'] = {'qid': q, 'R': R, 'N': c.N, 'rels': rels, 'text': c.qtext[q]}

    # tie-breaking conventions
    print("tie-breaking conventions (MAP over 225 queries, depth 1000):")
    for m in ('BIM', 'TF-IDF', 'BM25'):
        res = {}
        for tb in ('numeric', 'asc', 'desc'):
            res[tb] = statistics.mean(average_precision(c.ranking(m, q, tiebreak=tb), c.qrels[q]) for q in qids)
        # how many queries have a tie in the top 10 / any tie touching a relevant document
        tied_top10 = 0
        for q in qids:
            sc = c.scores(m, q); top = c.ranking(m, q)[:10]
            vals = [sc[d] for d in top]
            # a tie in the top 10, including one with a document just below
            nxt = c.ranking(m, q)[10] if len(c.ranking(m, q)) > 10 else None
            if len(set(vals)) < len(vals) or (nxt and sc[nxt] == vals[-1]):
                tied_top10 += 1
        span = []; per = {}
        for q in qids:
            a = [average_precision(c.ranking(m, q, tiebreak=tb), c.qrels[q]) for tb in ('numeric', 'asc', 'desc')]
            span.append(max(a) - min(a)); per[q] = a
        print(f"  {m:7s} numeric-asc {res['numeric']:.4f}  string-asc {res['asc']:.4f}  string-desc (trec_eval) {res['desc']:.4f}"
              f"  queries with a tie in the top 10: {tied_top10}  queries whose AP changes (any convention): {sum(1 for s in span if s > 1e-12)}"
              f"  (numeric-asc vs trec_eval): {sum(1 for a in per.values() if abs(a[0] - a[2]) > 1e-12)}"
              f"  largest per-query change {max(span):.3f}")
        out[m]['ties'] = res
        out[m]['ties_per_query'] = per

    (HERE / 'cranfield_measures.json').write_text(json.dumps(out, indent=1, sort_keys=True))
    print("wrote cranfield_measures.json")


if __name__ == "__main__":
    main()
