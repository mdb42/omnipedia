"""Numbers for the term-dependence-models article: the sequential dependence model of Metzler and
Croft (2005) on Cranfield, against the unigram query likelihood ranking of lm_example.py.

- a positional index over the analyzed abstracts of cranexp.py (stop words are removed before
  positions are assigned, so "flutter of panels" counts as two adjacent terms);
- the three feature functions of the paper's Table 1, each a Dirichlet-smoothed log probability:
  single terms, ordered windows #1 (the exact pair, adjacent and in query order) and unordered
  windows #uwN (both terms inside a window of N tokens, in either order);
- a two-document constructed example with the same term counts and different proximity, scored
  with Cranfield's collection statistics;
- query 185 ("experimental studies on panel flutter") feature by feature;
- all 225 queries: MAP, nDCG@10 and P@10 for full independence and for sequential dependence with
  the paper's weights (0.85, 0.10, 0.05) and N = 8, per-query differences and a paired
  randomization test; other window sizes; weights chosen on the development half of cranexp.py's
  split and reported on the test half.

The ranker is deterministic, so there are no seeds to vary; the randomization test uses
cranexp.randtest (seed 1, 20,000 trials) and the development/test split uses seed 7, as in
comparing-ranking-models. Writes data/term_dependence.json.

Run from this directory: python term_dependence.py
"""
import collections
import json
import math
import random
from pathlib import Path

from cranexp import queries, qrels, docs, dlen, postings, bm25, ap, ndcg, p_at, mean, randtest
from lm_example import ql_dirichlet, pc, T

qids = sorted(queries, key=int)
MU = 200.0                       # the Dirichlet parameter chosen in language-models-for-retrieval
PAPER = (0.85, 0.10, 0.05)       # Metzler and Croft (2005), Table 6, sequential dependence
WINDOW = 8                       # their sentence-sized unordered window
UNLIMITED = 10 ** 9

# ---------------------------------------------------------------- positional index
positions = collections.defaultdict(dict)        # term -> {doc: [positions]}
for d, toks in docs.items():
    for i, t in enumerate(toks):
        positions[t].setdefault(d, []).append(i)


def ordered_count(pa, pb):
    """#1(a b): occurrences of a immediately followed by b."""
    sb = set(pb)
    return sum(1 for p in pa if p + 1 in sb)


def unordered_count(pa, pb, n):
    """#uwN(a b): occurrences of a and b inside a window of n tokens, in either order. Counted by
    a left-to-right scan in which each position is used at most once: the earliest unused a and
    the earliest unused b are matched when they are fewer than n positions apart; otherwise the
    earlier of the two is passed over."""
    i = j = c = 0
    while i < len(pa) and j < len(pb):
        if abs(pa[i] - pb[j]) < n:
            c += 1
            i += 1
            j += 1
        elif pa[i] < pb[j]:
            i += 1
        else:
            j += 1
    return c


_pair_cache = {}


def indri_candidates(pa, pb, n):
    """The candidate windows of #uwN(a b) in the Indri search engine (UnorderedWindowNode::prepare in
    Indri's source): every occurrence of either term is a possible window start, and it yields a window
    when the next occurrence of the other term lies fewer than n positions after it. Returned as
    (first position, last position) pairs in order of their start; candidates may overlap."""
    merged = sorted([(p, 0) for p in pa] + [(p, 1) for p in pb])
    out = []
    for i, (p, which) in enumerate(merged):
        for q, other in merged[i + 1:]:
            if other != which:
                if q - p < n:
                    out.append((p, q))
                break
    return out


def indri_count(pa, pb, n):
    """#uwN(a b) as Indri counts it when it scores (ListBeliefNode::_contextOccurrences, "look for all
    occurrences within bounds and that don't overlap"): the candidates are taken in order of their
    start, and one is counted only if it starts after the last counted window ends. "a b a b" has 3
    candidates and 2 counted windows, as the scan above finds; "a a b b" has 1 counted window where the
    scan pairs off 2."""
    c, last = 0, -1
    for p, q in indri_candidates(pa, pb, n):
        if p > last:
            c += 1
            last = q
    return c


def t_sf(t, df):
    """Upper tail probability of Student's t distribution, P(T > t) for t >= 0, from the regularized
    incomplete beta function I_x(df/2, 1/2) with x = df / (df + t^2), evaluated by its continued
    fraction (Lentz's method). Exact to the precision printed; no scipy needed."""
    a, b, x = df / 2.0, 0.5, df / (df + t * t)
    if x > (a + 1) / (a + b + 2):                    # use the symmetry so that the fraction converges fast
        return 0.5 * (1 - _ibeta(b, a, 1 - x))
    return 0.5 * _ibeta(a, b, x)


def _ibeta(a, b, x):
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)) / a
    tiny = 1e-300
    c, d = 1.0, 1 - (a + b) * x / (a + 1)
    d = 1 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 500):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                    -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1 + num * d
            d = 1 / (d if abs(d) > tiny else tiny)
            c = 1 + num / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1) < 1e-15:
            break
    return front * h


def pair_stats(a, b, n, counter=None):
    """({doc: #1 count}, collection count), ({doc: #uwN count}, collection count) for the pair (a, b).
    counter: the function that counts unordered windows (default: the scan, unordered_count)."""
    counter = counter or unordered_count
    key = (a, b, n, counter.__name__)
    if key not in _pair_cache:
        both = set(positions[a]) & set(positions[b])
        o = {d: ordered_count(positions[a][d], positions[b][d]) for d in both}
        u = {d: counter(positions[a][d], positions[b][d], n) for d in both}
        o = {d: c for d, c in o.items() if c}
        u = {d: c for d, c in u.items() if c}
        _pair_cache[key] = (o, sum(o.values()), u, sum(u.values()))
    return _pair_cache[key]


def query_terms(q):
    return [t for t in q if t in postings]


def query_pairs(q):
    """Adjacent pairs of the analyzed query (terms outside the vocabulary dropped first)."""
    qt = query_terms(q)
    return [(a, b) for a, b in zip(qt, qt[1:]) if a != b]


def smoothed(tf, cf, length):
    """Dirichlet-smoothed log probability of a feature that occurs tf times in a document of the
    given length and cf times in the collection."""
    return math.log((tf + MU * cf / T) / (length + MU))


def feature_sums(q, n=WINDOW, counter=None):
    """For every document that contains at least one query term: the three sums of the ranking
    function, (sum of f_T, sum of f_O, sum of f_U). Pairs that never occur in the collection as
    an ordered (unordered) window are left out of that sum: their feature would be the logarithm
    of zero for every document, and a constant cannot change a ranking."""
    qt = query_terms(q)
    cand = set()
    for t in set(qt):
        cand |= set(postings[t])
    sums = {d: [0.0, 0.0, 0.0] for d in cand}
    for t in qt:
        p = postings[t]
        for d in cand:
            sums[d][0] += smoothed(p.get(d, 0), pc[t] * T, dlen[d])
    for a, b in query_pairs(q):
        o, cfo, u, cfu = pair_stats(a, b, n, counter)
        for d in cand:
            if cfo:
                sums[d][1] += smoothed(o.get(d, 0), cfo, dlen[d])
            if cfu:
                sums[d][2] += smoothed(u.get(d, 0), cfu, dlen[d])
    return sums


def feature_sums_length_only(q, n=WINDOW):
    """feature_sums with every document's window counts set to zero (collection counts kept): what the
    pair weights do through document length alone, with no evidence about position."""
    qt = query_terms(q)
    cand = set()
    for t in set(qt):
        cand |= set(postings[t])
    sums = {d: [0.0, 0.0, 0.0] for d in cand}
    for t in qt:
        p = postings[t]
        for d in cand:
            sums[d][0] += smoothed(p.get(d, 0), pc[t] * T, dlen[d])
    for a, b in query_pairs(q):
        o, cfo, u, cfu = pair_stats(a, b, n)
        for d in cand:
            if cfo:
                sums[d][1] += smoothed(0, cfo, dlen[d])
            if cfu:
                sums[d][2] += smoothed(0, cfu, dlen[d])
    return sums


def rank_from(sums, lam):
    sc = {d: lam[0] * s[0] + lam[1] * s[1] + lam[2] * s[2] for d, s in sums.items()}
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]


def measures(r, q):
    r = r[:1000]
    return ap(r, qrels[q]), ndcg(r, qrels[q]), p_at(r, qrels[q])


def summarize(name, base, new, idx=0):
    A = [base[q][idx] for q in qids]
    B = [new[q][idx] for q in qids]
    imp = sum(1 for x, y in zip(A, B) if y > x + 1e-12)
    har = sum(1 for x, y in zip(A, B) if y < x - 1e-12)
    p = randtest(A, B)
    print(f"  {name:44s} {mean(A):.4f} -> {mean(B):.4f}  improved {imp} harmed {har} same {len(A) - imp - har}  p {p:.4f}")
    return {"name": name, "base": mean(A), "new": mean(B), "improved": imp, "harmed": har, "p": p}


if __name__ == "__main__":
    out = {}
    close = lambda a, b, tol=5e-4: abs(a - b) < tol

    # ------------------------------------------------------------ 1. a constructed pair of documents
    print("1. two constructed documents, query 'panel flutter'")
    filler = ["measur", "wing", "model", "tunnel", "mach", "number", "pressur", "plate", "test", "result"]
    near = ["panel", "flutter"] + filler
    far = ["panel"] + filler + ["flutter"]
    assert sorted(near) == sorted(far) and len(near) == 12
    o, cfo, u, cfu = pair_stats("panel", "flutter", WINDOW)
    cf_panel, cf_flutter = round(pc["panel"] * T), round(pc["flutter"] * T)
    print(f"   collection: {T} tokens; cf panel {cf_panel}, flutter {cf_flutter}; "
          f"#1(panel flutter) {cfo} times in {len(o)} abstracts; #uw8(panel flutter) {cfu} times in {len(u)} abstracts")
    rows = {}
    for name, toks in (("near", near), ("far", far)):
        pa = [i for i, t in enumerate(toks) if t == "panel"]
        pb = [i for i, t in enumerate(toks) if t == "flutter"]
        to, tu = ordered_count(pa, pb), unordered_count(pa, pb, WINDOW)
        fT = sum(smoothed(toks.count(t), pc[t] * T, len(toks)) for t in ("panel", "flutter"))
        fO, fU = smoothed(to, cfo, len(toks)), smoothed(tu, cfu, len(toks))
        sdm = PAPER[0] * fT + PAPER[1] * fO + PAPER[2] * fU
        rows[name] = (to, tu, fT, fO, fU, sdm)
        print(f"   {name:4s}: #1 {to}, #uw8 {tu}; f_T sum {fT:.4f}, f_O {fO:.4f}, f_U {fU:.4f}; "
              f"unigram score {fT:.4f}; SDM score {sdm:.4f}")
    assert rows["near"][2] == rows["far"][2] and rows["near"][:2] == (1, 1) and rows["far"][:2] == (0, 0)
    gap = rows["near"][5] - rows["far"][5]
    print(f"   background: mu cf/T = {MU * cfo / T:.4f} (ordered), {MU * cfu / T:.4f} (unordered); "
          f"SDM gap {gap:.4f} = 0.10 x {rows['near'][3] - rows['far'][3]:.4f} + 0.05 x {rows['near'][4] - rows['far'][4]:.4f}")
    out["constructed"] = {"T": T, "cf_panel": cf_panel, "cf_flutter": cf_flutter, "cf_ordered": cfo, "cf_unordered": cfu,
                          "rows": {k: [round(x, 6) for x in v] for k, v in rows.items()}, "gap": gap}

    # ------------------------------------------------------------ 2. query 185
    q = "185"
    print(f"\n2. query {q}: {' '.join(queries[q])}; pairs {query_pairs(queries[q])}")
    for a, b in query_pairs(queries[q]):
        o, cfo, u, cfu = pair_stats(a, b, WINDOW)
        print(f"   ({a}, {b}): #1 occurs {cfo} times in {len(o)} abstracts; #uw8 {cfu} times in {len(u)} abstracts; "
              f"both terms in {len(set(postings[a]) & set(postings[b]))} abstracts")
    sums = feature_sums(queries[q])
    fi, sd = rank_from(sums, (1, 0, 0)), rank_from(sums, PAPER)
    rel = sorted((d for d, g in qrels[q].items() if g > 0), key=int)
    print("   relevant (doc, rank under full independence, rank under sequential dependence):",
          [(d, fi.index(d) + 1, sd.index(d) + 1) for d in rel])
    print(f"   AP {ap(fi, qrels[q]):.3f} -> {ap(sd, qrels[q]):.3f}; nDCG@10 {ndcg(fi, qrels[q]):.3f} -> {ndcg(sd, qrels[q]):.3f}")
    print("   top 12 under sequential dependence (doc, grade, FI rank, tf panel, tf flutter, #1 and #uw8 of each pair, length):")
    for d in sd[:12]:
        feats = []
        for a, b in query_pairs(queries[q]):
            o, cfo, u, cfu = pair_stats(a, b, WINDOW)
            feats.append((o.get(d, 0), u.get(d, 0)))
        print(f"     {d:5s} grade {qrels[q].get(d, 0)} FI rank {fi.index(d) + 1:3d} panel {postings['panel'].get(d, 0)} "
              f"flutter {postings['flutter'].get(d, 0)} pairs {feats} length {dlen[d]}")
    out["q185"] = {"ap_fi": ap(fi, qrels[q]), "ap_sd": ap(sd, qrels[q]),
                   "ranks": [(d, fi.index(d) + 1, sd.index(d) + 1) for d in rel]}
    # two real abstracts with the same counts of panel and flutter and different adjacency
    print("   abstracts 858 and 948 (same counts of panel and flutter):")
    for d in ("858", "948"):
        s = sums[d]
        tfs = {t: postings[t].get(d, 0) for t in queries[q]}
        feats = {f"{a} {b}": (pair_stats(a, b, WINDOW)[0].get(d, 0), pair_stats(a, b, WINDOW)[2].get(d, 0))
                 for a, b in query_pairs(queries[q])}
        print(f"     {d}: grade {qrels[q].get(d, 0)}, length {dlen[d]}, tf {tfs}, (#1, #uw8) {feats}")
        print(f"          sum f_T {s[0]:.4f}, sum f_O {s[1]:.4f}, sum f_U {s[2]:.4f}; FI score {s[0]:.4f} (rank {fi.index(d) + 1}); "
              f"SD score {PAPER[0] * s[0] + PAPER[1] * s[1] + PAPER[2] * s[2]:.4f} (rank {sd.index(d) + 1})")
        pf = [smoothed(postings[t].get(d, 0), pc[t] * T, dlen[d]) for t in ("panel", "flutter")]
        o_, cfo_, u_, cfu_ = pair_stats("panel", "flutter", WINDOW)
        print(f"          panel and flutter alone: f_T {pf[0]:.4f} + {pf[1]:.4f} = {sum(pf):.4f}; "
              f"f_O(panel flutter) {smoothed(o_.get(d, 0), cfo_, dlen[d]):.4f}; f_U {smoothed(u_.get(d, 0), cfu_, dlen[d]):.4f}")
    # what one more occurrence of a term is worth, for comparison with the constructed gap
    one_more = PAPER[0] * (math.log(2 + MU * pc["flutter"]) - math.log(1 + MU * pc["flutter"]))
    print(f"   a second occurrence of flutter in a document (length unchanged) adds {one_more:.4f} to the SD score")
    out["one_more"] = one_more

    # a query that gains: 83
    q = "83"
    s83 = feature_sums(queries[q])
    fi83, sd83 = rank_from(s83, (1, 0, 0)), rank_from(s83, PAPER)
    rel83 = sorted((d for d, g in qrels[q].items() if g > 0), key=int)
    print(f"\n   query {q}: {' '.join(queries[q])}")
    for a, b in query_pairs(queries[q]):
        o_, cfo_, u_, cfu_ = pair_stats(a, b, WINDOW)
        print(f"     ({a}, {b}): #1 {cfo_} times in {len(o_)} abstracts; #uw8 {cfu_} in {len(u_)}; relevant with #1: "
              f"{[d for d in rel83 if d in o_]}")
    print("     relevant (doc, FI rank, SD rank):", [(d, fi83.index(d) + 1, sd83.index(d) + 1) for d in rel83],
          f"AP {ap(fi83, qrels[q]):.3f} -> {ap(sd83, qrels[q]):.3f}")
    print("     top 5 under FI:", [(d, qrels[q].get(d, 0)) for d in fi83[:5]], " under SD:", [(d, qrels[q].get(d, 0)) for d in sd83[:5]])
    out["q83"] = {"ap_fi": ap(fi83, qrels[q]), "ap_sd": ap(sd83, qrels[q])}

    # ------------------------------------------------------------ 3. all queries
    print("\n3. all 225 queries")
    all_sums = {q: feature_sums(queries[q]) for q in qids}
    FI = {q: measures(rank_from(all_sums[q], (1, 0, 0)), q) for q in qids}
    SD = {q: measures(rank_from(all_sums[q], PAPER), q) for q in qids}
    QL = {q: measures(ql_dirichlet(queries[q], MU), q) for q in qids}
    BM = {q: measures(bm25(queries[q]), q) for q in qids}
    print(f"  full independence reproduces lm_example.ql_dirichlet: MAP {mean([FI[q][0] for q in qids]):.6f} "
          f"against {mean([QL[q][0] for q in qids]):.6f}; largest per-query AP difference "
          f"{max(abs(FI[q][0] - QL[q][0]) for q in qids):.2e}")
    print(f"  BM25 for reference: MAP {mean([BM[q][0] for q in qids]):.4f}, nDCG@10 {mean([BM[q][1] for q in qids]):.4f}")
    npairs = [len(query_pairs(queries[q])) for q in qids]
    print(f"  adjacent pairs per query: mean {mean(npairs):.2f}, min {min(npairs)}, max {max(npairs)}")
    out["main"] = {m: summarize(f"SD (0.85, 0.10, 0.05), N = 8: {m}", FI, SD, i)
                   for i, m in enumerate(("MAP", "nDCG@10", "P@10"))}
    deltas = sorted(((SD[q][0] - FI[q][0], q) for q in qids))
    print("  largest losses:", [(q, round(x, 3)) for x, q in deltas[:3]], " largest gains:", [(q, round(x, 3)) for x, q in deltas[-3:]])
    out["per_query"] = {"qids": qids, "fi_ap": [round(FI[q][0], 6) for q in qids], "sd_ap": [round(SD[q][0], 6) for q in qids],
                        "fi_ndcg": [round(FI[q][1], 6) for q in qids], "sd_ndcg": [round(SD[q][1], 6) for q in qids]}

    # window sizes, as in the paper's Table 4
    print("  unordered window size (weights 0.85, 0.10, 0.05):")
    out["windows"] = {}
    for n, label in ((2, "2"), (8, "8"), (50, "50"), (UNLIMITED, "unlimited")):
        res = {q: measures(rank_from(feature_sums(queries[q], n), PAPER), q) for q in qids}
        out["windows"][label] = summarize(f"N = {label}: MAP", FI, res, 0)

    # which feature does the work
    print("  one dependence feature at a time (N = 8):")
    out["ablation"] = {}
    for lam in ((0.85, 0.15, 0.0), (0.85, 0.0, 0.15), (0.90, 0.10, 0.0), (0.95, 0.0, 0.05)):
        res = {q: measures(rank_from(all_sums[q], lam), q) for q in qids}
        out["ablation"][str(lam)] = summarize(f"weights {lam}: MAP", FI, res, 0)

    # weights chosen on the development queries
    rng = random.Random(7)
    sh = qids[:]
    rng.shuffle(sh)
    dev, test = sorted(sh[:112], key=int), sorted(sh[112:], key=int)
    grid = [(round(1 - lo - lu, 2), lo, lu) for lo in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30)
            for lu in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30)]
    res = {lam: {q: ap(rank_from(all_sums[q], lam)[:1000], qrels[q]) for q in qids} for lam in grid}
    best = max(grid, key=lambda lam: mean([res[lam][q] for q in dev]))
    print("  grid over (lambda_O, lambda_U), MAP on the development queries:")
    for lo in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30):
        print("    lambda_O", lo, " ".join(f"{mean([res[(round(1 - lo - lu, 2), lo, lu)][q] for q in dev]):.4f}"
                                           for lu in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30)))
    A_ = [FI[q][0] for q in test]
    B_ = [res[best][q] for q in test]
    P_ = [SD[q][0] for q in test]
    print(f"  chosen on dev: {best}, dev MAP {mean([res[best][q] for q in dev]):.4f} (FI {mean([FI[q][0] for q in dev]):.4f}); "
          f"test MAP {mean(B_):.4f} (FI {mean(A_):.4f}, p {randtest(A_, B_):.4f}); paper weights on test {mean(P_):.4f} "
          f"(p {randtest(A_, P_):.4f})")
    p_best, p_paper = randtest(A_, B_), randtest(A_, P_)
    out["devtest"] = {"best": best, "dev": mean([res[best][q] for q in dev]), "dev_fi": mean([FI[q][0] for q in dev]),
                      "test": mean(B_), "test_fi": mean(A_), "test_paper": mean(P_), "p_best": p_best, "p_paper": p_paper}

    # the paper's own test: a one-tailed paired t-test on the per-query differences in average precision
    diffs = [SD[q][0] - FI[q][0] for q in qids]
    nq = len(diffs)
    mdiff = mean(diffs)
    sd_ = math.sqrt(sum((x - mdiff) ** 2 for x in diffs) / (nq - 1))
    tstat = mdiff / (sd_ / math.sqrt(nq))
    p_one = t_sf(tstat, nq - 1)                           # Student's t with 224 degrees of freedom, exact
    print(f"  paired t-test on AP, SD against FI: mean difference {mdiff:.4f}, t = {tstat:.2f} ({nq - 1} df), "
          f"one-tailed p {p_one:.3f}, two-tailed {2 * p_one:.3f} (t distribution; the normal approximation "
          f"gives {0.5 * math.erfc(tstat / math.sqrt(2)):.3f} and {math.erfc(tstat / math.sqrt(2)):.3f})")
    out["ttest"] = {"t": tstat, "p_one": p_one, "p_two": 2 * p_one}

    # the unordered window counted as Indri counts it (candidate windows that overlap a counted one are dropped)
    print("  unordered windows counted as Indri counts them (weights 0.85, 0.10, 0.05):")
    out["indri"] = {}
    for n, label in ((2, "2"), (8, "8"), (50, "50"), (UNLIMITED, "unlimited")):
        resi = {q: measures(rank_from(feature_sums(queries[q], n, indri_count), PAPER), q) for q in qids}
        out["indri"][label] = summarize(f"Indri counting, N = {label}: MAP", FI, resi, 0)

    d = Path(__file__).resolve().parent / "data"
    d.mkdir(exist_ok=True)
    (d / "term_dependence.json").write_text(json.dumps(out, indent=0), encoding="utf-8")

    # the length side effect: window features with zero counts still depend on document length
    # (printed and asserted only; not written to the JSON, which keeps its earlier content)
    print("  window counts set to zero (length only), weights (0.85, 0.10, 0.05), N = 8:")
    LO = {q: measures(rank_from(feature_sums_length_only(queries[q]), PAPER), q) for q in qids}
    len_only = summarize("length only against FI: MAP", FI, LO, 0)
    pos_gain = summarize("SD against length only: MAP", LO, SD, 0)

    # ------------------------------------------------------------ 4. worked problems and the article's numbers
    print("\nWorked problems")
    from itertools import combinations
    N_DOCS = len(docs)

    # independence of panel and flutter across abstracts
    dfp, dff = len(postings["panel"]), len(postings["flutter"])
    both = len(set(postings["panel"]) & set(postings["flutter"]))
    print(f"panel in {dfp}, flutter in {dff}, both in {both}; independence predicts {dfp * dff / N_DOCS:.1f}; ratio {both / (dfp * dff / N_DOCS):.1f}")
    assert (N_DOCS, dfp, dff, both) == (1400, 45, 56, 20) and close(dfp * dff / N_DOCS, 1.8, 1e-9)
    assert close(both / 1.8, 11.1, 0.05)

    # 1. cliques that contain the document node, for a query of n terms
    def cliques(n, variant):
        terms = range(n)
        if variant == "FI":
            return [(i,) for i in terms]
        if variant == "SD":
            return [(i,) for i in terms] + [(i, i + 1) for i in range(n - 1)]
        return [c for k in range(1, n + 1) for c in combinations(terms, k)]
    contiguous = lambda c: len(c) > 1 and c[-1] - c[0] == len(c) - 1
    for n in (3, 4, 12):
        fd = cliques(n, "FD")
        multi = [c for c in fd if len(c) > 1]
        print(f"1. n = {n}: FI {len(cliques(n, 'FI'))}; SD {len(cliques(n, 'SD'))} ({n - 1} pairs); FD {len(fd)} "
              f"({len(multi)} with two or more terms: {sum(contiguous(c) for c in multi)} contiguous, "
              f"{sum(not contiguous(c) for c in multi)} not)")
        assert len(fd) == 2 ** n - 1 and len(multi) == 2 ** n - n - 1
        assert sum(contiguous(c) for c in multi) == n * (n - 1) // 2
    multi = lambda n: [c for c in cliques(n, "FD") if len(c) > 1]
    assert len(cliques(4, "SD")) == 7 and len(multi(4)) == 11 and len(multi(12)) == 4083 and len(multi(3)) == 4
    assert sum(contiguous(c) for c in multi(12)) == 66 and len(cliques(12, "SD")) - 12 == 11
    assert sorted(c for c in multi(4) if not contiguous(c)) == [(0, 1, 3), (0, 2), (0, 2, 3), (0, 3), (1, 3)]

    # 2. the features of abstracts 858 and 948 for the two-term query "panel flutter"
    o_, cfo_, u_, cfu_ = pair_stats("panel", "flutter", WINDOW)
    two = {}
    for dd in ("858", "948"):
        ft = sum(smoothed(postings[t][dd], pc[t] * T, dlen[dd]) for t in ("panel", "flutter"))
        fo, fu = smoothed(o_.get(dd, 0), cfo_, dlen[dd]), smoothed(u_.get(dd, 0), cfu_, dlen[dd])
        two[dd] = (ft, fo, fu, PAPER[0] * ft + PAPER[1] * fo + PAPER[2] * fu)
        print(f"2. {dd}: f_T {ft:.4f}, f_O {fo:.4f}, f_U {fu:.4f}, SD {two[dd][3]:.4f}; weighted parts "
              f"{PAPER[0] * ft:.4f} {PAPER[1] * fo:.4f} {PAPER[2] * fu:.4f}")
    print(f"   SD gap {two['948'][3] - two['858'][3]:.4f}; from the ordered feature {PAPER[1] * (two['948'][1] - two['858'][1]):.4f}; "
          f"FI gap {two['948'][0] - two['858'][0]:.4f}")
    assert (postings["panel"]["858"], postings["flutter"]["858"], dlen["858"]) == (11, 7, 149)
    assert (postings["panel"]["948"], postings["flutter"]["948"], dlen["948"]) == (11, 7, 142)
    assert (o_.get("858", 0), u_["858"], o_["948"], u_["948"]) == (0, 7, 4, 6)
    assert (qrels["185"].get("858", 0) > 0, qrels["185"].get("948", 0) > 0) == (True, False)
    assert close(two["858"][0], -7.2896, 5e-5) and close(two["948"][0], -7.2490, 5e-5)
    assert close(two["858"][1], -9.0506, 5e-5) and close(two["948"][1], -4.4383, 5e-5)
    assert close(two["858"][2], -3.8943, 5e-5) and close(two["948"][2], -4.0257, 5e-5)
    assert close(two["858"][3], -7.2959, 5e-5) and close(two["948"][3], -6.8068, 5e-5)
    assert close(two["948"][3] - two["858"][3], 0.4891, 5e-5) and close(two["948"][0] - two["858"][0], 0.0405, 5e-5) and close(0.10 * (two["948"][1] - two["858"][1]), 0.4612, 5e-5)
    bg_o, bg_u = MU * cfo_ / T, MU * cfu_ / T
    assert (cfo_, cfu_) == (32, 82) and close(bg_o, 0.0409, 5e-5) and close(bg_u, 0.1049, 5e-5)
    assert (dlen["858"] + MU, dlen["948"] + MU) == (349, 342)
    # Indri-style counts for the same two abstracts
    i858 = indri_count(positions["panel"]["858"], positions["flutter"]["858"], WINDOW)
    i948 = indri_count(positions["panel"]["948"], positions["flutter"]["948"], WINDOW)
    c858 = len(indri_candidates(positions["panel"]["858"], positions["flutter"]["858"], WINDOW))
    c948 = len(indri_candidates(positions["panel"]["948"], positions["flutter"]["948"], WINDOW))
    print(f"   #uw8(panel flutter) as Indri counts it: 858 {i858}, 948 {i948} (candidate windows before overlaps "
          f"are dropped: {c858}, {c948})")
    assert (i858, i948, c858, c948) == (7, 6, 9, 7)

    # 3. counting windows by the scan
    pa, pb = [3, 10, 30], [5, 6, 40]
    print(f"3. a at {pa}, b at {pb}: #1 {ordered_count(pa, pb)}, #uw8 {unordered_count(pa, pb, 8)}, "
          f"#uw2 {unordered_count(pa, pb, 2)}, #uw50 {unordered_count(pa, pb, 50)}, unlimited {unordered_count(pa, pb, UNLIMITED)}")
    assert (ordered_count(pa, pb), unordered_count(pa, pb, 8), unordered_count(pa, pb, 2),
            unordered_count(pa, pb, 50), unordered_count(pa, pb, UNLIMITED)) == (0, 2, 0, 3, 3)
    ind = [indri_count(pa, pb, n_) for n_ in (2, 8, 50, UNLIMITED)]
    cand = [len(indri_candidates(pa, pb, n_)) for n_ in (2, 8, 50, UNLIMITED)]
    print(f"   as Indri counts them: {ind} (candidate windows {cand}); 'a b a b', N = 8: scan "
          f"{unordered_count([0, 2], [1, 3], 8)}, Indri {indri_count([0, 2], [1, 3], 8)} of "
          f"{len(indri_candidates([0, 2], [1, 3], 8))} candidates; 'a a b b': scan "
          f"{unordered_count([0, 1], [2, 3], 8)}, Indri {indri_count([0, 1], [2, 3], 8)}")
    assert ind == [0, 2, 3, 3] and cand == [0, 3, 5, 5] and indri_candidates(pa, pb, 8) == [(3, 5), (5, 10), (6, 10)]
    assert (unordered_count([0, 2], [1, 3], 8), indri_count([0, 2], [1, 3], 8), len(indri_candidates([0, 2], [1, 3], 8))) == (2, 2, 3)
    assert (unordered_count([0, 1], [2, 3], 8), indri_count([0, 1], [2, 3], 8)) == (2, 1)
    assert close(t_sf(2.0, 10), 0.036694, 1e-6) and close(t_sf(1.0, 224), 0.159195, 1e-6) and close(t_sf(0.5, 3), 0.325724, 1e-6)
    assert ordered_count([3, 10, 30], [4, 6, 31]) == 2 and unordered_count([3, 10, 30], [4, 6, 31], 2) == 2

    # 4. rescaling the weights does not change a ranking
    q = "185"
    sums = feature_sums(queries[q])
    assert rank_from(sums, PAPER) == rank_from(sums, (17, 2, 1))
    print("4. weights (17, 2, 1) rank query 185 as (0.85, 0.10, 0.05) do; constructed documents:",
          {k: round(17 * v[2] + 2 * v[3] + 1 * v[4], 4) for k, v in rows.items()})
    assert close(17 * rows["near"][2] + 2 * rows["near"][3] + rows["near"][4], 20 * rows["near"][5], 1e-9)

    # the numbers the article quotes
    assert (T, cf_panel, cf_flutter) == (156309, 231, 282)
    assert (pair_stats("panel", "flutter", 8)[1], len(pair_stats("panel", "flutter", 8)[0])) == (32, 12)
    assert (pair_stats("panel", "flutter", 8)[3], len(pair_stats("panel", "flutter", 8)[2])) == (82, 19)
    assert [f"{x:.4f}" for x in rows["near"][2:]] == ["-10.1461", "-5.3165", "-5.2568", "-9.4187"]
    assert [f"{x:.4f}" for x in rows["far"][2:]] == ["-10.1461", "-8.5521", "-7.6111", "-9.8600"]
    assert f"{gap:.4f}" == "0.4413" and f"{one_more:.4f}" == "0.4683"
    ftp = smoothed(near.count("panel"), cf_panel, len(near))
    ftf = smoothed(near.count("flutter"), cf_flutter, len(near))
    assert close(ftp, -5.0976, 5e-5) and close(ftf, -5.0485, 5e-5) and len(near) + MU == 212
    assert close(rows["near"][3] - rows["far"][3], 3.2357, 5e-5) and close(rows["near"][4] - rows["far"][4], 2.3543, 5e-5)
    assert close(PAPER[0] * rows["near"][2], -8.6242, 5e-5) and close(one_more / PAPER[0], 0.5509, 5e-5)
    assert close(MU * cf_panel / T, 0.2956, 5e-5) and close(MU * cf_flutter / T, 0.3608, 5e-5)
    assert f"{out['q185']['ap_fi']:.3f}" == "0.774" and f"{out['q185']['ap_sd']:.3f}" == "0.709"
    assert out["q185"]["ranks"] == [("15", 16, 15), ("285", 15, 14), ("766", 3, 4), ("856", 1, 1), ("857", 2, 2),
                                    ("858", 4, 5), ("859", 9, 13), ("894", 18, 18), ("1008", 6, 6)]
    assert f"{out['q83']['ap_fi']:.3f}" == "0.070" and f"{out['q83']['ap_sd']:.3f}" == "0.273"
    m = out["main"]
    assert (f"{m['MAP']['base']:.4f}", f"{m['MAP']['new']:.4f}", m["MAP"]["improved"], m["MAP"]["harmed"]) == ("0.2844", "0.2907", 116, 94)
    assert (f"{m['nDCG@10']['base']:.4f}", f"{m['nDCG@10']['new']:.4f}", m["nDCG@10"]["improved"], m["nDCG@10"]["harmed"]) == ("0.3504", "0.3587", 81, 54)
    assert (f"{m['P@10']['base']:.4f}", f"{m['P@10']['new']:.4f}", m["P@10"]["improved"], m["P@10"]["harmed"]) == ("0.2169", "0.2227", 23, 11)
    assert [f"{m[k]['p']:.3f}" for k in ("MAP", "nDCG@10", "P@10")] == ["0.069", "0.057", "0.046"]
    assert [f"{out['windows'][k]['new']:.4f}" for k in ("2", "8", "50", "unlimited")] == ["0.2910", "0.2907", "0.2887", "0.2893"]
    assert [f"{v['new']:.4f}" for v in out["ablation"].values()] == ["0.2912", "0.2869", "0.2891", "0.2841"]
    dt = out["devtest"]
    assert tuple(dt["best"]) == (0.7, 0.2, 0.1)
    assert [f"{dt[k]:.4f}" for k in ("dev", "dev_fi", "test", "test_fi", "test_paper")] == ["0.2912", "0.2845", "0.2929", "0.2843", "0.2937"]
    assert f"{mean(npairs):.2f}" == "10.86" and (min(npairs), max(npairs)) == (3, 29)
    o_pf = pair_stats("panel", "flutter", 8)[0]
    rel185 = {dd for dd, g in qrels["185"].items() if g > 0}
    assert len(o_pf) == 12 and sorted(set(o_pf) & rel185, key=int) == ["15", "285", "856", "857", "1008"]
    assert (o_pf["390"], postings["panel"]["859"], postings["flutter"]["859"], o_pf.get("859", 0)) == (3, 16, 9, 0)
    fi185, sd185 = rank_from(sums, (1, 0, 0)), rank_from(sums, PAPER)
    assert (fi185.index("390") + 1, sd185.index("390") + 1, qrels["185"].get("390", 0)) == (5, 3, 0)
    for (a_, b_), (c1, n1) in {("experiment", "studi"): (38, 24), ("studi", "panel"): (3, 1), ("boundari", "layer"): (1149, 366),
                               ("quasi", "conic"): (1, 1), ("conic", "flow"): (17, 11)}.items():
        st = pair_stats(a_, b_, 8)
        assert (st[1], len(st[0])) == (c1, n1), (a_, b_, st[1], len(st[0]))
    assert "680" in pair_stats("quasi", "conic", 8)[0] and "680" in pair_stats("conic", "flow", 8)[0]
    assert (fi83.index("680") + 1, sd83.index("680") + 1) == (5, 1) and all(qrels["83"].get(dd, 0) <= 0 for dd in fi83[:4])
    worst, bestq = [x for x, _ in deltas[:3]], [x for x, _ in deltas[-3:]]
    assert -0.2505 < worst[0] and worst[2] < -0.185 and 0.20 < bestq[0] and bestq[2] < 0.2505
    assert close((1 + bg_o) / bg_o, 25.4, 0.05) and close((4 + bg_o) / (3 + bg_o), 1.329, 5e-4)
    assert close(two["948"][1] - two["858"][1], 4.6123, 5e-5)
    assert close((m["MAP"]["new"] - m["MAP"]["base"]) / m["MAP"]["base"], 0.022, 5e-4)
    # counts and p-values of the window and ablation tables, and of the held-out test
    w_ = out["windows"]
    assert [(w_[k]["improved"], w_[k]["harmed"], f"{w_[k]['p']:.3f}") for k in ("2", "8", "50", "unlimited")] == \
        [(116, 94, "0.058"), (116, 94, "0.069"), (114, 94, "0.175"), (111, 98, "0.122")]
    ab = list(out["ablation"].values())
    assert [(x["improved"], x["harmed"], f"{x['p']:.3f}") for x in ab[:2]] == [(116, 94, "0.059"), (106, 106, "0.481")]
    assert (f"{dt['p_best']:.2f}", f"{dt['p_paper']:.3f}") == ("0.19", "0.076")
    # the paper's test and Indri's counting
    tt_ = out["ttest"]
    assert (f"{tt_['t']:.2f}", f"{tt_['p_one']:.3f}", f"{tt_['p_two']:.3f}") == ("1.83", "0.034", "0.068")
    i8 = out["indri"]["8"]
    assert (f"{i8['new']:.4f}", i8["improved"], i8["harmed"]) == ("0.2907", 116, 94)
    assert [(f"{out['indri'][k]['new']:.4f}", out["indri"][k]["improved"], out["indri"][k]["harmed"])
            for k in ("2", "50", "unlimited")] == [("0.2910", 116, 94), ("0.2886", 113, 95), ("0.2893", 109, 100)]
    bl = pair_stats("boundari", "layer", 8)
    assert len(set(postings["boundari"]) & set(postings["layer"])) == 370 and len(bl[0]) == 366 and bl[1] == 1149
    assert (fi185.index("858") + 1, sd185.index("858") + 1, fi185.index("948") + 1, sd185.index("948") + 1) == (4, 5, 10, 9)
    # length side effect, BM25 reference, unchanged counts, number of queries
    assert len(qids) == 225
    assert (f"{len_only['new']:.4f}", len_only["improved"], len_only["harmed"], f"{len_only['p']:.2f}") == ("0.2803", 77, 120, "0.12")
    assert (f"{pos_gain['base']:.4f}", f"{pos_gain['new']:.4f}", pos_gain["improved"], pos_gain["harmed"], f"{pos_gain['p']:.4f}") == ("0.2803", "0.2907", 121, 89, "0.0014")
    assert f"{mean([BM[q][0] for q in qids]):.3f}" == "0.307"
    assert [225 - m[k]["improved"] - m[k]["harmed"] for k in ("MAP", "nDCG@10", "P@10")] == [15, 90, 191]
    print("all checks passed")
