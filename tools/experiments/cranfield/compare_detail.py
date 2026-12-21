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
    # the t distribution's two-sided tail by Simpson's rule (no scipy needed), so the script prints the page's value
    def _tpdf(x, nu=n - 1):
        return math.exp(math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2)) / math.sqrt(nu * math.pi) * (1 + x * x / nu) ** (-(nu + 1) / 2)
    _a, _b, _m = abs(t), abs(t) + 60.0, 6000
    _h = (_b - _a) / _m
    pt = 2 * _h / 3 * (_tpdf(_a) + _tpdf(_b) + sum((4 if i % 2 else 2) * _tpdf(_a + i * _h) for i in range(1, _m)))
assert round(pt, 3) == 0.073, pt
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
# the page: 1,495 of 20,000 sign assignments reach the observed difference, p = (1,495 + 1)/(20,000 + 1) = 0.075
# (randtest counts the observed assignment as a sample); both comparisons with the BIM stay below 0.001 after Holm
assert ps[2][0] == (1495 + 1) / (20000 + 1) and round(ps[2][0], 3) == 0.075, ps[2]
assert 3 * max(ps[0][0], ps[1][0]) < 0.001, ps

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

# query 185 (panel flutter) under each model, and where it falls among the 225 queries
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

print('\n== Worked-problem checks')
print('Worked problems')
# 1. sign test on wins and losses, BM25 against TF-IDF (ties dropped)
w = sum(1 for x in d if x > 0); l = sum(1 for x in d if x < 0); ties = len(d) - w - l
m = w + l
p_sign = min(1.0, 2 * sum(math.comb(m, k) for k in range(max(w, l), m + 1)) / 2 ** m)
z = (w - m / 2) / math.sqrt(m / 4)
print(f'   1. wins {w}, losses {l}, ties {ties}; expected {m / 2}, sd {math.sqrt(m / 4):.3f}, z {z:.2f}; exact two-sided sign test p = {p_sign:.4f}')
assert (w, l, ties) == (129, 84, 12)
# 2. the t interval from the summary numbers
se = sd / math.sqrt(n)
t = mean(d) / se          # t was reused as a loop variable above
print(f'   2. mean {mean(d):.4f}, sd {sd:.4f}, se {se:.5f}, t {t:.3f}; 95% t interval [{mean(d) - 1.9706 * se:.4f}, {mean(d) + 1.9706 * se:.4f}]'
      f'; bootstrap [{boots[249]:.4f}, {boots[9749]:.4f}]')
# 3. average precision of query 17 from the ranks of its two relevant documents
for name in ('TF-IDF', 'BM25'):
    r = runs[name]['17']
    ranks = sorted(r.index(dd) + 1 for dd, g in qrels['17'].items() if g > 0 and dd in r)
    ap_hand = sum((i + 1) / rk for i, rk in enumerate(ranks)) / 2
    print(f'   3. {name}: ranks of the relevant documents {ranks}; AP {ap_hand:.4f}')
    assert abs(ap_hand - ap(r, qrels['17'])) < 1e-12
# 4. one cell of the query-17 table by hand: revolut in document 106 under BM25
idf_r = math.log(1 + (N - df['revolut'] + 0.5) / (df['revolut'] + 0.5))
K106 = 1.2 * (0.25 + 0.75 * dlen['106'] / avgdl)
cell = idf_r * 3 * 2.2 / (3 + K106)
print(f"   4. revolut: df {df['revolut']}, idf {idf_r:.4f}; doc 106 length {dlen['106']}, K {K106:.4f}; tf part {3 * 2.2 / (3 + K106):.4f}; contribution {cell:.3f}")
assert (df['revolut'], dlen['106'], postings['revolut']['106']) == (77, 44, 3) and round(cell, 2) == 5.23
assert round(p_sign, 4) == 0.0025 and round(z, 2) == 3.08 and round(math.sqrt(m / 4), 2) == 7.30
assert round(mean(d), 4) == 0.0124 and round(sd, 4) == 0.1032 and round(se, 5) == 0.00688 and round(t, 2) == 1.80
assert [round(mean(d) - 1.9706 * se, 4), round(mean(d) + 1.9706 * se, 4)] == [-0.0012, 0.0260]
assert [round(boots[249], 4), round(boots[9749], 4)] == [-0.0012, 0.0256]
_r17 = {name: sorted(runs[name]['17'].index(dd) + 1 for dd, g in qrels['17'].items() if g > 0) for name in ('TF-IDF', 'BM25')}
assert _r17 == {'TF-IDF': [1, 69], 'BM25': [6, 112]}
assert round(ap(runs['TF-IDF']['17'], qrels['17']), 3) == 0.514 and round(ap(runs['BM25']['17'], qrels['17']), 3) == 0.092
assert round((1 / _r17['TF-IDF'][0] - 1 / _r17['BM25'][0]) / 2, 3) == 0.417
assert round(dq['17'], 3) == -0.422 and min(d) == dq['17']
assert round(idf_r, 4) == 2.8947 and round(K106, 4) == 0.6547 and round(3 * 2.2 / (3 + K106), 4) == 1.8059
# the worked problems' intermediate values, as the article prints them
assert round(avgdl, 2) == 111.65 and f"{1 + (N - 77 + 0.5) / (77 + 0.5):.2f}" == "18.08"
assert f"{2 / 69:.4f}" == "0.0290" and f"{1 / 6:.4f}" == "0.1667" and f"{2 / 112:.4f}" == "0.0179"
assert f"{1.9706 * se:.4f}" == "0.0136" and n - 1 == 224 and f"{1.9706:.2f}" == "1.97"

print('\nFurther checks of the article')
# main table at four decimals and interpolated precision at recall 0, 0.5 and 1
assert [f"{mean(apq[nm]):.4f}" for nm, _ in MODELS] == ["0.0102", "0.2204", "0.2942", "0.3066"]
assert {nm: [f"{pr[nm][i]:.3f}" for i in (0, 5, 10)] for nm in ("BIM", "TF-IDF", "BM25")} == {
    "BIM": ["0.455", "0.238", "0.083"], "TF-IDF": ["0.563", "0.326", "0.113"], "BM25": ["0.580", "0.342", "0.114"]}
gap = [pr["BM25"][i] - pr["TF-IDF"][i] for i in range(11)]
bim_below = [min(pr["BM25"][i], pr["TF-IDF"][i]) - pr["BIM"][i] for i in range(11)]
print(f"BM25 - TF-IDF interpolated precision by recall level: {[f'{x:.4f}' for x in gap]}")
print(f"BIM below the lower of the two, recall 0 to 0.3: {[f'{x:.4f}' for x in bim_below[:4]]}")
assert all(x > 0 for x in gap[:7]) and f"{max(gap):.2f}" == "0.02" and gap.index(max(gap)) <= 5   # ahead at low and middle recall
assert all(round(abs(x), 3) <= 0.004 for x in gap[7:])                                     # 0.004 or less from recall 0.7
assert all(x >= 0.1 for x in bim_below[:4])                                                # 0.1 or more below at recall 0-0.3
assert max(pr["Boolean AND"]) < 0.03
# Holm's adjustment: BM25 against TF-IDF stays at 0.075, the two BIM comparisons below 0.001
holm, running = {}, 0
for i, (p, lab) in enumerate(ps_sorted):
    running = min(1.0, max(running, (len(ps) - i) * p)); holm[lab] = running
assert round(holm["BM25 vs TF-IDF"], 3) == 0.075 and holm["TF-IDF vs BIM"] < 0.001 and holm["BM25 vs BIM"] < 0.001
# per-query differences: sizes in both directions, the close queries and their shared top ten
close_q = [q for q in qids if abs(dq[q]) < 0.05]
overlap = mean([len(set(runs["BM25"][q][:10]) & set(runs["TF-IDF"][q][:10])) for q in close_q])
big_up, big_down = sum(1 for x in d if x > 0.3), sum(1 for x in d if x < -0.3)
print(f"queries with |BM25 - TF-IDF| < 0.05: {len(close_q)}, their top-10 lists share {overlap:.2f} documents on average; "
      f"differences above 0.3: {big_up} for BM25, {big_down} for TF-IDF")
assert len(close_q) == 136 and f"{overlap:.1f}" == "7.7" and (big_up, big_down) == (5, 2)
assert f"{dq['173']:+.3f}" == "+0.417" and max(d) == dq["173"]
assert sum(1 for x in d if x > 0) == 129 and sum(1 for x in d if x < 0) == 84
# query 185 under each model, and 23 queries with a larger difference
r185 = {nm: f"{ap(runs[nm]['185'], qrels['185']):.3f}" for nm, _ in MODELS}
assert len([g for g in qrels["185"].values() if g > 0]) == 9 and len(queries["185"]) == 4
assert r185 == {"Boolean AND": "0.222", "BIM": "0.659", "TF-IDF": "0.624", "BM25": "0.784"}
assert runs["Boolean AND"]["185"] == sorted(runs["Boolean AND"]["185"], key=int) and len(runs["Boolean AND"]["185"]) == 2
assert all(qrels["185"].get(dd, 0) > 0 for dd in runs["Boolean AND"]["185"])
assert f"{dq['185']:.3f}" == "0.160" and sum(1 for x in d if abs(x) > abs(dq["185"])) == 23
bim_over_tf = [q for q, x, y in zip(qids, apq["BIM"], apq["TF-IDF"]) if x > y]
assert len(bim_over_tf) == 51 and "185" in bim_over_tf
# Boolean AND: nine queries answered, 4 to 7 terms, 20 documents in all; queries 172 and 70
bool_rows = {q: (len(queries[q]), len(runs["Boolean AND"][q]), ap(runs["Boolean AND"][q], qrels[q])) for q in nonempty}
assert len(nonempty) == 9 and {r[0] for r in bool_rows.values()} <= set(range(4, 8)) and min(r[0] for r in bool_rows.values()) == 4
assert max(r[0] for r in bool_rows.values()) == 7 and sum(r[1] for r in bool_rows.values()) == 20
assert bool_rows["172"][1:] == (5, 1.0) and bool_rows["70"][1:] == (1, 0.0) and "185" in nonempty
assert ap(runs["BIM"]["172"], qrels["172"]) == 1.0
assert [f"{ap(runs[nm]['172'], qrels['172']):.3f}" for nm in ("TF-IDF", "BM25")] == ["0.887", "0.887"]
assert (f"{mean(ql):.1f}", min(ql), max(ql)) == ("11.6", 3, 29)
# query 17 term by term (the table), with the lengths and ranks the article gives
q17 = queries["17"]
assert len(q17) == 14 and (q17.count("dimension"), q17.count("problem")) == (2, 2)
assert sorted(dd for dd, g in qrels["17"].items() if g > 0) == ["106", "196"] and runs["BM25"]["17"][0] == "1108"
assert runs["TF-IDF"]["17"].index("1108") + 1 == 3 and qrels["17"].get("1108", 0) <= 0
rows17 = {}
for dd in ("106", "1108"):
    for t in qtf:
        c = postings[t].get(dd, 0)
        if c:
            a = (1 + math.log10(c)) / lnc_len[dd] * wq[t] / nq
            b = qtf[t] * math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5)) * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * dlen[dd] / avgdl))
            rows17[(t, dd)] = (df[t], c, a, b)
tot = {dd: (sum(v[2] for k, v in rows17.items() if k[1] == dd), sum(v[3] for k, v in rows17.items() if k[1] == dd)) for dd in ("106", "1108")}
assert [f"{tot['106'][0]:.3f}", f"{tot['1108'][0]:.3f}", f"{tot['106'][1]:.2f}", f"{tot['1108'][1]:.2f}"] == ["0.347", "0.260", "20.28", "25.03"]
assert (dlen["106"], dlen["1108"], f"{lnc_len['1108']:.1f}", f"{lnc_len['106']:.1f}") == (44, 170, "11.5", "6.2")
assert (sum(1 for k in rows17 if k[1] == "106"), sum(1 for k in rows17 if k[1] == "1108")) == (5, 8)
order106 = lambda i: sorted((k[0] for k in rows17 if k[1] == "106"), key=lambda t: -rows17[(t, "106")][i])
assert order106(2) == order106(3)                                       # both models order document 106's terms alike
col1108 = sorted((k[0] for k in rows17 if k[1] == "1108"), key=lambda t: -rows17[(t, "1108")][2])
assert col1108[2:4] == ["problem", "dimension"]                          # third and fourth in TF-IDF's column
assert sorted((k[0] for k in rows17 if k[1] == "1108"), key=lambda t: -rows17[(t, "1108")][3])[:2] == ["problem", "dimension"]
assert f"{1 + math.log10(2):.1f}" == "1.3"
# query 173: TF-IDF puts the 46-token, nonrelevant 532 first and the two relevant second and third
assert runs["TF-IDF"]["173"][:3] == ["532", "451", "367"] and qrels["173"].get("532", 0) <= 0 and dlen["532"] == 46
assert sorted(dd for dd, g in qrels["173"].items() if g > 0) == ["367", "451"] and runs["BM25"]["173"][:2] == ["367", "451"]
assert f"{ap(runs['TF-IDF']['173'], qrels['173']):.3f}" == "0.583" and ap(runs["BM25"]["173"], qrels["173"]) == 1.0
# every cell of the query 17 table, as the article prints it (TF-IDF to 3 decimals, BM25 to 2). Last, so that a
# failure here leaves the checks above already run.
shown17 = {k: (v[0], v[1], f"{v[2]:.3f}", f"{v[3]:.2f}") for k, v in rows17.items()}
page17 = {
    ("transvers", "106"): (61, 2, "0.085", "5.18"), ("potenti", "106"): (58, 3, "0.099", "5.74"),
    ("revolut", "106"): (77, 3, "0.090", "5.23"), ("bodi", "106"): (293, 4, "0.053", "2.96"),
    ("flow", "106"): (730, 3, "0.020", "1.18"), ("revolut", "1108"): (77, 2, "0.043", "3.47"),
    ("bodi", "1108"): (293, 5, "0.030", "2.58"), ("flow", "1108"): (730, 6, "0.013", "1.12"),
    ("can", "1108"): (289, 4, "0.029", "2.45"), ("three", "1108"): (140, 2, "0.034", "2.76"),
    ("dimension", "1108"): (237, 2, "0.034", "4.26"), ("problem", "1108"): (323, 6, "0.038", "5.04"),
    ("reduc", "1108"): (130, 3, "0.040", "3.35")}
assert shown17 == page17, {k: (page17.get(k), v) for k, v in shown17.items() if page17.get(k) != v}
print('   all asserts passed')
