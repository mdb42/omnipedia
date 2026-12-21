"""Numbers for the relevance-judgments article.

1. Pooling simulated on Cranfield: the twelve runs of evalruns.py pooled to depth k; pool size
   and the fraction of the known relevant documents the pool contains.
2. Leave-one-out pool bias (as in Zobel, 1998): each run scored against a pool built without
   it, unpooled documents counting as nonrelevant; MAP change and rank change.
3. Kappa: the textbook's table (pooled and Cohen's chance agreement) and a high-prevalence table.
4. Substituting assessors: a simulated second assessor (30 seeds) re-judges every query; how
   much MAP moves, how much the ranking of the twelve runs moves (Kendall's tau), and the
   overlap and kappa between the two assessors. A second, biased assessor shows the case that
   does change rankings.

Checks every number the article takes from it (exits nonzero on a mismatch, before writing), then
writes data/pooling.json for tools/figures/relevance-judgments.py.
Run from this directory with a Python that has ir_datasets and nltk.
"""
import json
import random
import statistics
from pathlib import Path

from evalruns import QIDS, QRELS, REL, all_runs, ap, mean, kendall_tau, SYSTEMS

NAMES = [n for n, _, _ in SYSTEMS]
runs = all_runs()
out = {"systems": NAMES}


def mq(xs):
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return {"median": statistics.median(xs), "q1": q[0], "q3": q[2]}


def maps(rel):
    return {n: mean(ap(runs[n][q], rel[q]) for q in QIDS) for n in NAMES}


true_map = maps(REL)
out["true_map"] = true_map
order = sorted(NAMES, key=lambda n: -true_map[n])
out["true_order"] = order

# ---- 1. pool depth ----------------------------------------------------------------------
DEPTHS = [1, 2, 3, 5, 10, 15, 20, 30, 50, 75, 100, 150, 200]
total_rel = sum(len(REL[q]) for q in QIDS)


def pool(q, k, members=NAMES):
    s = set()
    for n in members:
        s.update(runs[n][q][:k])
    return s


depth_rows = []
for k in DEPTHS:
    sizes, found = [], 0
    for q in QIDS:
        p = pool(q, k)
        sizes.append(len(p))
        found += len(p & REL[q])
    best_single = max(sum(len(set(runs[n][q][:k]) & REL[q]) for q in QIDS) for n in NAMES)
    depth_rows.append({"k": k, "pool_mean": mean(sizes), "pool_max_possible": 12 * k,
                       "found_frac": found / total_rel, "best_single_frac": best_single / total_rel,
                       "judged_frac_of_collection": mean(sizes) / 1400})
out["depth"] = depth_rows
# relevant documents no run retrieves at all (within its top 1000)
never = sum(len(REL[q] - pool(q, 1000)) for q in QIDS)
out["never_retrieved"] = never
# documents per query each run contributes uniquely at depth 10
uniq = {}
for n in NAMES:
    others = [m for m in NAMES if m != n]
    u = ur = 0
    for q in QIDS:
        mine = set(runs[n][q][:10]) - pool(q, 10, others)
        u += len(mine)
        ur += len(mine & REL[q])
    uniq[n] = {"unique_docs_per_query": u / len(QIDS), "unique_relevant_total": ur}
out["unique_at_10"] = uniq

# the three-system example in the article
A = [3, 7, 12, 5, 9]
B = [7, 3, 15, 22, 5]
Cc = [12, 40, 3, 7, 18]
out["toy_pool"] = sorted(set(A) | set(B) | set(Cc))

# ---- 2. leave-one-out -------------------------------------------------------------------
loo = {}
for k in (10, 20, 50):
    rows = {}
    for n in NAMES:
        others = [m for m in NAMES if m != n]
        rel_loo = {q: REL[q] & pool(q, k, others) for q in QIDS}
        rel_full = {q: REL[q] & pool(q, k) for q in QIDS}
        m_loo = mean(ap(runs[n][q], rel_loo[q]) for q in QIDS)
        m_full = mean(ap(runs[n][q], rel_full[q]) for q in QIDS)
        rows[n] = {"map_pool": m_full, "map_loo": m_loo}
    # rank of each system when it alone is scored against the pool without it,
    # the others against the full pool
    for n in NAMES:
        scores = {m: rows[m]["map_pool"] for m in NAMES}
        scores[n] = rows[n]["map_loo"]
        rk = sorted(NAMES, key=lambda m: -scores[m]).index(n) + 1
        rk_full = sorted(NAMES, key=lambda m: -rows[m]["map_pool"]).index(n) + 1
        rows[n]["rank_pool"] = rk_full
        rows[n]["rank_loo"] = rk
    tau_pool_vs_true = kendall_tau([rows[n]["map_pool"] for n in NAMES], [true_map[n] for n in NAMES])
    loo[k] = {"rows": rows, "tau_pool_vs_true": tau_pool_vs_true,
              "max_drop": max(rows[n]["map_pool"] - rows[n]["map_loo"] for n in NAMES),
              "rank_changes": sum(1 for n in NAMES if rows[n]["rank_loo"] != rows[n]["rank_pool"])}
out["loo"] = loo

# a narrow pool: only the four stemmed BM25 variants contribute; every other run is "new"
NARROW = ["BM25", "BM25 b=0", "BM25 k1=3", "BM25 stop words kept"]
narrow = {}
for k in (5, 10, 20, 50):
    rel_n = {q: REL[q] & pool(q, k, NARROW) for q in QIDS}
    rel_f = {q: REL[q] & pool(q, k) for q in QIDS}
    m_n = {n: mean(ap(runs[n][q], rel_n[q]) for q in QIDS) for n in NAMES}
    m_f = {n: mean(ap(runs[n][q], rel_f[q]) for q in QIDS) for n in NAMES}
    unj = {n: mean(sum(1 for d in runs[n][q][:10] if d not in pool(q, k, NARROW)) / 10 for q in QIDS)
           for n in NAMES}
    narrow[k] = {"map_narrow": m_n, "map_full_pool": m_f, "unjudged_top10": unj,
                 "found_frac": sum(len(rel_n[q]) for q in QIDS) / total_rel,
                 "order_narrow": sorted(NAMES, key=lambda n: -m_n[n]),
                 "tau_vs_true": kendall_tau([m_n[n] for n in NAMES], [true_map[n] for n in NAMES])}
out["narrow"] = {"members": NARROW, "by_depth": narrow}

# ---- 3. kappa ---------------------------------------------------------------------------


def kappas(a, b, c, d):
    """2x2 table: a = both relevant, b = J1 rel / J2 non, c = J1 non / J2 rel, d = both non."""
    n = a + b + c + d
    pa = (a + d) / n
    p1, p2 = (a + b) / n, (a + c) / n
    pr = (2 * a + b + c) / (2 * n)
    pe_pooled = pr ** 2 + (1 - pr) ** 2
    pe_cohen = p1 * p2 + (1 - p1) * (1 - p2)
    return {"n": n, "PA": pa, "p1": p1, "p2": p2, "p_rel_pooled": pr,
            "PE_pooled": pe_pooled, "kappa_pooled": (pa - pe_pooled) / (1 - pe_pooled),
            "PE_cohen": pe_cohen, "kappa_cohen": (pa - pe_cohen) / (1 - pe_cohen)}


out["kappa_textbook"] = kappas(300, 20, 10, 70)
out["kappa_prevalence"] = kappas(10, 15, 15, 360)
out["kappa_biased_judges"] = kappas(10, 60, 0, 330)

# ---- 4. a second assessor -----------------------------------------------------------------
# Model (an assumption, not data): the second assessor keeps each of the first assessor's
# relevant documents with a probability that falls with its grade, and also marks as relevant
# some documents the first assessor did not, drawn from the top 20 of the pooled runs.
KEEP = {1: 0.9, 2: 0.8, 3: 0.6, 4: 0.4}
ADD = 0.04   # probability that an unjudged pooled document is marked relevant
POOL_K = 20


def second_assessor(rng, biased_toward=None):
    alt = {}
    for q in QIDS:
        keep = {d for d in sorted(REL[q], key=int) if rng.random() < KEEP[QRELS[q][d]]}
        cand = sorted(pool(q, POOL_K) - REL[q], key=int)
        if biased_toward is None:
            add = {d for d in cand if rng.random() < ADD}
        else:
            # the biased assessor adds only documents that one run places in its top 5
            top = set(runs[biased_toward][q][:5])
            add = {d for d in cand if d in top and rng.random() < 0.5}
        alt[q] = keep | add
    return alt


def agreement(alt):
    """Overlap and Cohen's kappa between the two assessors over the depth-20 pool."""
    jac, a = [], [0, 0, 0, 0]
    for q in QIDS:
        r1, r2 = REL[q], alt[q]
        u = r1 | r2
        if u:
            jac.append(len(r1 & r2) / len(u))
        for d in pool(q, POOL_K) | r1 | r2:
            x, y = d in r1, d in r2
            a[0 if x and y else 1 if x else 2 if y else 3] += 1
    return mean(jac), kappas(*a)


sims = []
for seed in range(30):
    rng = random.Random(seed)
    alt = second_assessor(rng)
    m2 = maps(alt)
    jac, kp = agreement(alt)
    sims.append({"seed": seed, "tau": kendall_tau([true_map[n] for n in NAMES], [m2[n] for n in NAMES]),
                 "mean_abs_change": mean(abs(m2[n] - true_map[n]) for n in NAMES),
                 "mean_rel_change": mean(abs(m2[n] - true_map[n]) / true_map[n] for n in NAMES),
                 "jaccard": jac, "kappa": kp["kappa_cohen"], "maps": m2,
                 "swaps": sum(1 for i in range(len(order)) for j in range(i + 1, len(order))
                              if m2[order[i]] < m2[order[j]])})
out["assessor"] = {
    "keep": KEEP, "add": ADD, "pool_k": POOL_K,
    "tau": mq([s["tau"] for s in sims]), "mean_abs_change": mq([s["mean_abs_change"] for s in sims]),
    "mean_rel_change": mq([s["mean_rel_change"] for s in sims]),
    "jaccard": mq([s["jaccard"] for s in sims]), "kappa": mq([s["kappa"] for s in sims]),
    "swaps": mq([s["swaps"] for s in sims]),
    "seed0_maps": sims[0]["maps"],
}
# median-tau run for the figure
sims_sorted = sorted(sims, key=lambda s: s["tau"])
out["assessor"]["median_run_maps"] = sims_sorted[len(sims) // 2]["maps"]
out["assessor"]["median_run_tau"] = sims_sorted[len(sims) // 2]["tau"]

bsims = []
for seed in range(30):
    rng = random.Random(1000 + seed)
    alt = second_assessor(rng, biased_toward="TF-IDF unstemmed")
    m2 = maps(alt)
    jac, kp = agreement(alt)
    bsims.append({"tau": kendall_tau([true_map[n] for n in NAMES], [m2[n] for n in NAMES]),
                  "rank_tfidf_unstemmed": sorted(NAMES, key=lambda n: -m2[n]).index("TF-IDF unstemmed") + 1,
                  "jaccard": jac, "kappa": kp["kappa_cohen"], "maps": m2})
out["biased_assessor"] = {
    "tau": mq([s["tau"] for s in bsims]),
    "rank_tfidf_unstemmed": mq([s["rank_tfidf_unstemmed"] for s in bsims]),
    "rank_tfidf_unstemmed_all": sorted(s["rank_tfidf_unstemmed"] for s in bsims),
    "jaccard": mq([s["jaccard"] for s in bsims]), "kappa": mq([s["kappa"] for s in bsims]),
    "true_rank_tfidf_unstemmed": order.index("TF-IDF unstemmed") + 1,
    "median_run_maps": sorted(bsims, key=lambda s: s["tau"])[15]["maps"],
}

# ---- checks: every number the article takes from this script ------------------------------
failures = []


def check(label, got, want, places=None, tol=None):
    """Pass when got, rounded as the article prints it, equals want."""
    if tol is None:
        tol = 0.5 * 10 ** -places + 1e-12 if places is not None else 0
    ok = abs(got - want) <= tol
    print(f"  {'ok ' if ok else 'BAD'} {label}: {got:.6g} (article {want})")
    if not ok:
        failures.append(label)


print("checks:")
check("toy pool size", len(out["toy_pool"]), 9)
check("relevant pairs", total_rel, 1612)
check("never retrieved", never, 16)
check("best true MAP", true_map[order[0]], 0.311, 3)
check("worst true MAP", true_map[order[-1]], 0.029, 3)
# the pool-depth table: k -> (pool size, share of 12k %, share of collection %, found %, best single %)
TABLE = {1: (3.8, 32, 0.3, 11, 5), 5: (17.8, 30, 1.3, 34, 23), 10: (33.7, 28, 2.4, 45, 34),
         20: (63.8, 27, 4.6, 56, 46), 50: (148.4, 25, 10.6, 70, 60), 100: (277.1, 23, 19.8, 80, 71)}
rows_by_k = {r["k"]: r for r in depth_rows}
for k, (size, s12, scol, fnd, best) in TABLE.items():
    r = rows_by_k[k]
    check(f"k={k} pool size", r["pool_mean"], size, 1)
    check(f"k={k} share of 12k %", 100 * r["pool_mean"] / (12 * k), s12, 0)
    check(f"k={k} share of collection %", 100 * r["judged_frac_of_collection"], scol, 1)
    check(f"k={k} found %", 100 * r["found_frac"], fnd, 0)
    check(f"k={k} best single %", 100 * r["best_single_frac"], best, 0)
gaps = [100 * (r["found_frac"] - r["best_single_frac"]) for r in depth_rows]
check("smallest pool-over-best gap, points", min(gaps), 6, 0)
check("largest pool-over-best gap, points", max(gaps), 11, 0)
check("depth 100 judges a fifth of the collection", rows_by_k[100]["judged_frac_of_collection"], 0.2, 2)
check("depth 100 finds 80%", rows_by_k[100]["found_frac"], 0.80, 2)
check("depth 100 distinct per query", rows_by_k[100]["pool_mean"], 277, 0)
check("Raw TF contributes the most unique documents",
      max(uniq, key=lambda n: uniq[n]["unique_docs_per_query"]) == "Raw TF", True)
# depth-10 pool of all twelve, and leave-one-out
L10 = loo[10]["rows"]
check("BM25 true MAP", true_map["BM25"], 0.307, 3)
check("BM25 MAP against depth-10 pool", L10["BM25"]["map_pool"], 0.438, 3)
check("every MAP rises at depth 10", all(L10[n]["map_pool"] > true_map[n] for n in NAMES), True)
check("tau, depth-10 pool vs true", loo[10]["tau_pool_vs_true"], 64 / 66, tol=1e-9)
check("tau, depth-10 pool vs true (printed)", loo[10]["tau_pool_vs_true"], 0.97, 2)
check("tau, depth-20 pool vs true", loo[20]["tau_pool_vs_true"], 1.0, tol=1e-9)
check("LOO max drop at 10", loo[10]["max_drop"], 0.0065, 4)
check("LOO Raw TF pool", L10["Raw TF"]["map_pool"], 0.0411, 4)
check("LOO Raw TF loo", L10["Raw TF"]["map_loo"], 0.0346, 4)
check("LOO largest drop is Raw TF's",
      max(NAMES, key=lambda n: L10[n]["map_pool"] - L10[n]["map_loo"]) == "Raw TF", True)
check("LOO rank changes at 10", loo[10]["rank_changes"], 1)
check("LOO BM25 k1=3 drop", L10["BM25 k1=3"]["map_pool"] - L10["BM25 k1=3"]["map_loo"], 0.0022, 4)
check("LOO BM25 k1=3 loses a place", L10["BM25 k1=3"]["rank_loo"] - L10["BM25 k1=3"]["rank_pool"], 1)
check("LOO rank changes at 20", loo[20]["rank_changes"], 0)
check("LOO rank changes at 50", loo[50]["rank_changes"], 0)
# the narrow (BM25-only) pool and its table
N10 = narrow[10]
check("narrow depth-10 found %", 100 * N10["found_frac"], 39, 0)
check("narrow depth-10 tau", N10["tau_vs_true"], 62 / 66, tol=1e-9)
check("narrow depth-10 tau (printed)", N10["tau_vs_true"], 0.94, 2)
check("narrow depth-5 tau", narrow[5]["tau_vs_true"], 0.88, 2)
NTABLE = {"BM25 k1=3": (0.311, 0.467, 0, 1, 1), "BM25": (0.307, 0.463, 0, 2, 3),
          "BM25 stop words kept": (0.306, 0.464, 0, 3, 2), "TF-IDF": (0.294, 0.438, 13, 4, 4),
          "BM25 unstemmed": (0.282, 0.420, 21, 5, 5), "QL Dirichlet": (0.277, 0.419, 16, 6, 6),
          "TF-IDF unstemmed": (0.274, 0.398, 29, 7, 8), "BM25 b=0": (0.271, 0.407, 0, 8, 7),
          "QL unstemmed": (0.255, 0.377, 32, 9, 9), "BIM": (0.220, 0.323, 23, 10, 10),
          "Coordination": (0.172, 0.258, 38, 11, 11), "Raw TF": (0.029, 0.037, 88, 12, 12)}
for n, (tm, nm, unj, r0, r1) in NTABLE.items():
    check(f"narrow table {n} true MAP", true_map[n], tm, 3)
    check(f"narrow table {n} pool MAP", N10["map_narrow"][n], nm, 3)
    check(f"narrow table {n} unjudged %", 100 * N10["unjudged_top10"][n], unj, 0)
    check(f"narrow table {n} true rank", order.index(n) + 1, r0)
    check(f"narrow table {n} pool rank", N10["order_narrow"].index(n) + 1, r1)
outsiders = [n for n in NAMES if n not in NARROW and n != "Raw TF"]
check("outsiders' least unjudged %", 100 * min(N10["unjudged_top10"][n] for n in outsiders), 13, 0)
check("outsiders' most unjudged %", 100 * max(N10["unjudged_top10"][n] for n in outsiders), 38, 0)
# kappa: the 400-document table, rare relevance, unequal rates
KT, KP, KB = out["kappa_textbook"], out["kappa_prevalence"], out["kappa_biased_judges"]
check("400 docs P(A)", KT["PA"], 0.925, 3)
check("400 docs pooled P(relevant)", KT["p_rel_pooled"], 0.7875, 4)
check("400 docs pooled P(E)", KT["PE_pooled"], 0.6653, 4)
check("400 docs pooled kappa", KT["kappa_pooled"], 0.776, 3)
check("400 docs p1", KT["p1"], 0.8, 3)
check("400 docs p2", KT["p2"], 0.775, 3)
check("400 docs Cohen P(E)", KT["PE_cohen"], 0.665, 3)
check("400 docs Cohen kappa", KT["kappa_cohen"], 0.776, 3)
check("rare relevance P(A) (92.5%)", 100 * KP["PA"], 92.5, 1)
check("rare relevance p", KP["p_rel_pooled"], 0.0625, 4)
check("rare relevance P(E)", KP["PE_pooled"], 0.8828, 4)
check("rare relevance kappa", KP["kappa_pooled"], 0.36, 2)
check("unequal rates P(A)", KB["PA"], 0.85, 2)
check("unequal rates Cohen P(E)", KB["PE_cohen"], 0.8088, tol=1e-4)   # article sums rounded terms
check("unequal rates Cohen kappa", KB["kappa_cohen"], 0.216, 3)
check("unequal rates pooled P(E)", KB["PE_pooled"], 0.82, 2)
check("unequal rates pooled kappa", KB["kappa_pooled"], 0.167, 3)
# the simulated second assessor (medians and interquartile ranges over 30 seeds)
AS = out["assessor"]
for key, scale, places, want in (("jaccard", 1, 2, (0.45, 0.45, 0.46)), ("kappa", 1, 2, (0.60, 0.59, 0.61)),
                                 ("mean_abs_change", 1, 3, (0.067, 0.065, 0.072)),
                                 ("mean_rel_change", 100, 0, (31, 29, 33)), ("tau", 1, 2, (0.91, 0.91, 0.94)),
                                 ("swaps", 1, 0, (3, 2, 3))):
    for stat, w in zip(("median", "q1", "q3"), want):
        check(f"assessor {key} {stat}", scale * AS[key][stat], w, places)
check("assessor overlap inside Voorhees's 0.42-0.49", 0.42 <= AS["jaccard"]["median"] <= 0.49, True)
BA = out["biased_assessor"]
check("biased overlap", BA["jaccard"]["median"], 0.48, 2)
check("biased kappa", BA["kappa"]["median"], 0.63, 2)
check("biased tau", BA["tau"]["median"], 0.42, 2)
check("biased median-run discordant pairs", 66 * (1 - BA["tau"]["median"]) / 2, 19, tol=1e-9)
check("unstemmed TF-IDF true rank", BA["true_rank_tfidf_unstemmed"], 7)
check("unstemmed TF-IDF first in all 30 seeds", BA["rank_tfidf_unstemmed_all"] == [1] * 30, True)
if failures:
    raise SystemExit(f"{len(failures)} check(s) failed: {failures}")
print("all checks passed")

Path("data").mkdir(exist_ok=True)
Path("data/pooling.json").write_text(json.dumps(out, indent=1))

print("true MAP:", {n: round(true_map[n], 4) for n in order})
print("total relevant", total_rel, "never retrieved by any run in top 1000:", never)
for r in depth_rows:
    print(f"k={r['k']:4d} pool {r['pool_mean']:7.1f} of {r['pool_max_possible']:5d}  found {r['found_frac']:.3f}  best single {r['best_single_frac']:.3f}  judged {r['judged_frac_of_collection']:.3f}")
print("unique at 10:", {n: (round(v['unique_docs_per_query'], 2), v['unique_relevant_total']) for n, v in uniq.items()})
for k, v in loo.items():
    print(f"LOO k={k}: tau(pool vs true) {v['tau_pool_vs_true']:.3f}  max drop {v['max_drop']:.4f}  rank changes {v['rank_changes']}")
    for n in order:
        r = v["rows"][n]
        print(f"   {n:22s} pool {r['map_pool']:.4f} loo {r['map_loo']:.4f} drop {r['map_pool'] - r['map_loo']:.4f} rank {r['rank_pool']} -> {r['rank_loo']}")
for key in ("kappa_textbook", "kappa_prevalence", "kappa_biased_judges"):
    print(key, {a: round(b, 4) for a, b in out[key].items()})
print("assessor:", {k: v for k, v in out["assessor"].items() if k not in ("seed0_maps", "median_run_maps")})
print("biased assessor:", {k: v for k, v in out["biased_assessor"].items() if k != "median_run_maps"})
for k, v in narrow.items():
    print(f"narrow pool k={k}: found {v['found_frac']:.3f} tau {v['tau_vs_true']:.3f}")
    for n in order:
        print(f"   {n:22s} true {true_map[n]:.4f} narrow {v['map_narrow'][n]:.4f} fullpool {v['map_full_pool'][n]:.4f} unjudged@10 {v['unjudged_top10'][n]:.2f} rank {order.index(n)+1}->{v['order_narrow'].index(n)+1}")
