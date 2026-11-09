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

Writes data/pooling.json for tools/figures/relevance-judgments.py.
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
