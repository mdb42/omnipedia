"""Cranfield numbers for the Retrieval Evaluation measure articles.

Checks that the runs reproduce comparing-ranking-models (MAP, P@10, nDCG@10 of BIM, TF-IDF and
BM25), then computes: per-query AP of BM25 (distribution, median, extremes), GMAP, 11-point
averaged precision-recall curves, a precision/recall/F1 sweep and ROC for one query, nDCG with
graded vs binary gain, and the effect of tie-breaking conventions on MAP.

Asserts every number the pages take from it (half a unit of the printed digit) before it
writes cranfield_measures.json next to this file for the figure scripts; a mismatch exits
nonzero without writing.

    python cranfield_measures.py
"""
import json
import math
import statistics
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cranruns import Cranfield  # noqa: E402
from measures import average_precision, precision_at, interpolated  # noqa: E402

LEVELS = [i / 10 for i in range(11)]


def check(name, got, want, tol=5e-4):
    """The value a page prints, at half a unit of its last digit."""
    ok = abs(got - want) <= tol
    print(f"  {'ok ' if ok else 'BAD'} {name}: {got:.4f} (page {want})")
    if not ok:
        raise SystemExit(f"mismatch in {name}; cranfield_measures.json not written")


def f32(x):
    """x as trec_eval 9.0.8 reads it: a C float."""
    return struct.unpack('f', struct.pack('f', x))[0]


# ranked-retrieval-evaluation: averaged 11-point interpolated precision at recall 0.0 .. 1.0
PR11 = {'BM25': [0.580, 0.556, 0.503, 0.427, 0.379, 0.342, 0.248, 0.197, 0.159, 0.122, 0.114],
        'TF-IDF': [0.563, 0.541, 0.487, 0.406, 0.359, 0.326, 0.232, 0.193, 0.157, 0.121, 0.113],
        'BIM': [0.455, 0.428, 0.379, 0.298, 0.265, 0.238, 0.171, 0.128, 0.105, 0.088, 0.083]}
# implementing-evaluation-measures: MAP with ties broken by ascending number, ascending string, trec_eval's rule
TIE_MAPS = {'BIM': (0.2204, 0.2184, 0.2182), 'TF-IDF': (0.2942, 0.2942, 0.2942), 'BM25': (0.3066, 0.3066, 0.3065)}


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
        for lev, got, want in zip(LEVELS, avg, PR11[m]):
            check(f"{m} interpolated precision at recall {lev:.1f}", got, want)
        assert 0.495 <= gm / mp < 0.575, "GMAP is no longer between 50 and 57 percent of MAP"
    check("BM25 11-point mean", statistics.mean(out['BM25']['pr11']), 0.330)
    check("TF-IDF 11-point mean", statistics.mean(out['TF-IDF']['pr11']), 0.318)
    check("BIM 11-point mean", statistics.mean(out['BIM']['pr11']), 0.240)
    check("BIM GMAP", out['BIM']['gmap'], 0.110)
    check("TF-IDF GMAP", out['TF-IDF']['gmap'], 0.166)
    check("BM25 GMAP", out['BM25']['gmap'], 0.171)

    for k, want in (('map', 4.2), ('gmap', 3.1)):
        print(f"BM25 over TF-IDF, {k}: {100 * (out['BM25'][k] / out['TF-IDF'][k] - 1):.1f} percent")
        check(f"BM25 over TF-IDF in {k}, percent", 100 * (out['BM25'][k] / out['TF-IDF'][k] - 1), want, 0.05)
    check("BM25 - TF-IDF in MAP", out['BM25']['map'] - out['TF-IDF']['map'], 0.012)
    aps = sorted(out['BM25']['ap'].values())
    nrel = {q: sum(1 for g in c.qrels[q].values() if g > 0) for q in qids}
    print("BM25 per-query AP: min", f"{aps[0]:.3f}", "max", f"{aps[-1]:.3f}",
          "quartiles", [f"{x:.3f}" for x in statistics.quantiles(aps, n=4)],
          "AP=1:", sum(1 for a in aps if a > 0.9999), "AP<0.1:", sum(1 for a in aps if a < 0.1),
          "AP>=0.5:", sum(1 for a in aps if a >= 0.5), "AP=0:", sum(1 for a in aps if a == 0))
    # share of MAP from the top quarter of queries
    top = sorted(aps, reverse=True)[:len(aps) // 4]
    print("share of the AP total contributed by the best 25% of queries:", f"{sum(top) / sum(aps):.3f}")
    quart = statistics.quantiles(aps, n=4)
    check("BM25 median AP", statistics.median(aps), 0.250)
    check("BM25 lower quartile", quart[0], 0.111); check("BM25 upper quartile", quart[2], 0.483)
    check("BM25 middle half spans", quart[2] - quart[0], 0.37, 5e-3)
    assert (sum(1 for a in aps if a > 0.9999), sum(1 for a in aps if a == 0), sum(1 for a in aps if a < 0.1)) == (3, 4, 53)
    check("share of the AP total from the best quarter", sum(top) / sum(aps), 0.527)
    # relevant-count vs AP correlation
    xs = [nrel[q] for q in qids]; ys = [out['BM25']['ap'][q] for q in qids]
    print("relevant docs per query: min", min(xs), "median", statistics.median(xs), "max", max(xs))
    print("Spearman-free check, Pearson r(R, AP):", f"{statistics.correlation(xs, ys):.3f}")
    assert (min(xs), statistics.median(xs), max(xs)) == (1, 6, 39)
    check("Pearson r between relevant count and BM25 AP", statistics.correlation(xs, ys), -0.10, 5e-3)
    out['nrel'] = nrel
    below = [q for q in qids if nrel[q] < 10]
    print("queries with fewer than 10 relevant:", len(below), " mean best possible P@10:",
          f"{statistics.mean(min(nrel[q], 10) / 10 for q in qids):.3f}",
          " BM25 P@10 as share of that ceiling:",
          f"{statistics.mean(precision_at(runs['BM25'][q], c.qrels[q], 10) for q in qids) / statistics.mean(min(nrel[q], 10) / 10 for q in qids):.3f}")
    assert len(below) == 173
    check("mean best possible P@10", statistics.mean(min(nrel[q], 10) / 10 for q in qids), 0.605)
    # reciprocal rank and R-precision for BM25
    rrs = []; rps = []
    for q in qids:
        rk = next((i for i, d in enumerate(runs['BM25'][q], 1) if c.qrels[q].get(d, 0) > 0), None)
        rrs.append(1 / rk if rk else 0)
        rps.append(sum(1 for d in runs['BM25'][q][:nrel[q]] if c.qrels[q].get(d, 0) > 0) / nrel[q])
    print(f"BM25 MRR {statistics.mean(rrs):.3f}, first result relevant for {sum(1 for x in rrs if x == 1)} queries,"
          f" mean R-precision {statistics.mean(rps):.3f}")
    check("BM25 MRR", statistics.mean(rrs), 0.534); check("BM25 mean R-precision", statistics.mean(rps), 0.309)
    assert sum(1 for x in rrs if x == 1) == 73

    # graded vs binary nDCG@10 for BM25: how often do they order TF-IDF vs BM25 differently per query
    flips = 0; diffs = []
    for q in qids:
        a = ndcg10(runs['BM25'][q], c.qrels[q]) - ndcg10(runs['TF-IDF'][q], c.qrels[q])
        b = ndcg10(runs['BM25'][q], c.qrels[q], True) - ndcg10(runs['TF-IDF'][q], c.qrels[q], True)
        if a * b < 0: flips += 1
    print("queries where graded and binary nDCG@10 disagree on BM25 vs TF-IDF:", flips)
    assert flips == 6
    binary = {}
    for m in ('BIM', 'TF-IDF', 'BM25'):
        binary[m] = statistics.mean(ndcg10(runs[m][q], c.qrels[q], True) for q in qids)
        print(f"  {m} binary nDCG@10 {binary[m]:.3f}")
    check("BIM binary nDCG@10", binary['BIM'], 0.282)
    check("TF-IDF binary nDCG@10", binary['TF-IDF'], 0.371)
    check("BM25 binary nDCG@10", binary['BM25'], 0.385)
    check("BM25 graded nDCG@10", statistics.mean(ndcg10(runs['BM25'][q], c.qrels[q]) for q in qids), 0.368)

    # one query for the P/R/F sweep and ROC: BM25, R >= 20, AP close to the median
    cands = sorted((q for q in qids if nrel[q] >= 20), key=lambda q: abs(out['BM25']['ap'][q] - statistics.median(aps)))
    q = cands[0]
    full = c.ranking('BM25', q, depth=c.N)
    n_scored = len(full)
    # documents BM25 does not score are appended in docno order so the ROC reaches (1, 1)
    rest = sorted((d for d in c.docs if d not in set(full)), key=int)
    full = full + rest
    R = nrel[q]
    rels = [1 if c.qrels[q].get(d, 0) > 0 else 0 for d in full]
    assert q == '2' and R == 24 and len(full) == c.N == 1400
    assert n_scored == 783 and len(rest) == 617 and sum(rels[n_scored:]) == 3
    assert [k for k, r in enumerate(rels, 1) if r and k > n_scored] == [1071, 1154, 1162]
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
    # precision-and-recall: the sweep table, the trade-off and the F1 peak
    for k, hits, P, Rc, F in ((9, 5, 0.556, 0.208, 0.303), (10, 5, 0.500, 0.208, 0.294), (50, 8, 0.160, 0.333, 0.216),
                              (200, 12, 0.060, 0.500, 0.107), (1400, 24, 0.017, 1.000, 0.034)):
        s = sweep[k - 1]
        assert s[1] == hits, (k, s[1])
        check(f"sweep k={k}: precision", s[2], P); check(f"sweep k={k}: recall", s[3], Rc); check(f"sweep k={k}: F1", s[4], F)
    assert rels[:3] == [1, 1, 1]
    assert next(k for k, h, P, Rc, F in sweep if Rc >= 0.5) == 173 and sweep[172][1] == 12 and rels[172] == 1
    check("precision at rank 173", sweep[172][2], 0.069)
    assert best[0] == 9 and all(s[4] < best[4] for s in sweep[9:]), "F1 is not lower at every depth after 9"
    check("best F1", best[4], 0.303)
    for (k, h, P, Rc, F), prev, r in zip(sweep[1:], sweep, rels[1:]):   # F1 = 2h/(k+R): up at a relevant document,
        assert abs(F - 2 * h / (k + R)) < 1e-12                           # down at a nonrelevant one after the first
        assert (F > prev[4]) if r else (F < prev[4] or h == 0)
    assert rels[::-1][0] == 0                                    # reversed, the first document is nonrelevant: precision 0
    # ranked-retrieval-evaluation: the ROC compression
    s100 = sweep[99]
    assert s100[1] == 8 and 100 - s100[1] == 92 and c.N - R == 1376
    check("false positive rate at k=100", (100 - s100[1]) / (c.N - R), 0.067)
    check("precision at rank 1", sweep[0][2], 1.0, 1e-12); check("precision at rank 100", s100[2], 0.08, 5e-3)
    # ROC area
    auc = 0; tp = 0; fp = 0
    for r in rels:
        if r: tp += 1
        else: auc += tp; fp += 1
    auc /= (R * (c.N - R))
    print(f"  ROC AUC {auc:.3f}")
    check("ROC AUC, query 2", auc, 0.748)
    out['sweep'] = {'qid': q, 'R': R, 'N': c.N, 'rels': rels, 'text': c.qtext[q]}

    # tie-breaking conventions
    print("tie-breaking conventions (MAP over 225 queries, depth 1000):")
    counts = {}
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
        for tb, want in zip(('numeric', 'asc', 'desc'), TIE_MAPS[m]):
            check(f"{m} MAP, ties {tb}", res[tb], want, 5e-5)
        changed = [q for q, a in per.items() if abs(a[0] - a[2]) > 1e-12]
        counts[m] = (tied_top10, len(changed))
        up = sum(1 for q in changed if per[q][2] > per[q][0]); down = len(changed) - up
        print(f"    numeric ascending -> trec_eval: {up} queries up, {down} down")
        if m == 'BIM':
            worst = max(changed, key=lambda q: abs(per[q][0] - per[q][2]))
            assert worst == '172' and per['172'][0] == 1.0, worst
            check("BIM largest per-query change (any convention)", max(span), 0.321)
            check("BIM largest change, numeric ascending to trec_eval", per['172'][0] - per['172'][2], 0.321)
            check("query 172 under trec_eval's tie-break", per['172'][2], 0.68, 5e-3)
            check("BIM MAP, numeric ascending - trec_eval", res['numeric'] - res['desc'], 0.002)
            assert (up, down) == (93, 86), (up, down)               # changes on both sides of the diagonal
        if m == 'BM25':
            assert max(span) < 0.01 and all(abs(a[0] - a[2]) < 0.01 for a in per.values())
        # trec_eval 9.0.8 reads scores as C floats: casting changes no query's AP under its tie-break
        for q in qids:
            items = [(d, f32(s)) for d, s in c.scores(m, q).items()]
            items.sort(key=lambda x: x[0], reverse=True)
            items.sort(key=lambda x: -x[1])
            assert average_precision([d for d, _ in items[:1000]], c.qrels[q]) == per[q][2], (m, q)
    print("  ok  single-precision scores change no query's AP under trec_eval's tie-break")
    # queries with a tie in the top ten, and queries whose AP differs between ascending number and trec_eval's rule
    assert counts['BIM'] == (121, 179), counts
    assert counts['TF-IDF'] == (0, 0), counts
    assert counts['BM25'] == (1, 8), counts

    (HERE / 'cranfield_measures.json').write_text(json.dumps(out, indent=1, sort_keys=True))
    print("wrote cranfield_measures.json")


if __name__ == "__main__":
    main()
