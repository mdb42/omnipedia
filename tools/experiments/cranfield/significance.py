"""Numbers for the significance-testing article.

1. The article's ten-topic example: the paired t-test step by step, the sign test, the Wilcoxon
   signed-rank test (exact, by enumerating the 1,024 sign assignments), the exact randomization
   distribution, and the bootstrap (percentile interval and shift-method p value).
2. A real comparison: BM25 with and without Porter stemming on all 225 Cranfield queries, every
   test applied to the per-query average precision.
3. Topic-set size: how often a random subset of n queries shows the opposite sign to the full
   225, and how often a t-test on n queries finds the difference significant (30 runs).
4. Multiple comparisons: m variants that are truly no different from a baseline, tested at
   0.05 with and without the Bonferroni correction (30 runs).

Monte Carlo quantities report median and IQR over 30 seeds, plus the seed-0 value.
Writes data/significance.json for tools/figures/significance-testing.py.
Run from this directory with a Python that has ir_datasets, nltk and scipy.
"""
import itertools
import json
import math
import random
import statistics
from pathlib import Path

import numpy as np
from scipy import stats

from evalruns import QIDS, REL, run, ap, mean

out = {}


def mq(xs):
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return {"median": statistics.median(xs), "q1": q[0], "q3": q[2]}


def sd(xs):
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def paired_t(d):
    n = len(d)
    t = mean(d) / (sd(d) / math.sqrt(n))
    return t, 2 * stats.t.sf(abs(t), n - 1)


def sign_test(d):
    w = sum(1 for x in d if x > 0)
    l = sum(1 for x in d if x < 0)
    return w, l, stats.binomtest(w, w + l, 0.5).pvalue


def midranks(absd):
    order = sorted(range(len(absd)), key=lambda i: absd[i])
    r = [0.0] * len(absd)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and absd[order[j + 1]] == absd[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def randomization(d, trials, seed):
    """Two-sided paired randomization test by Monte Carlo (numpy generator seeded with seed).
    Monte Carlo p-value (b + 1)/(B + 1): b of the B sampled sign assignments are at least as extreme as
    the observed one, which is counted as one more sample (Theorem 6 of the library article
    permutation-tests; b/B is not a valid p-value and can be exactly 0)."""
    rng = np.random.default_rng(seed)
    x = np.asarray(d)
    obs = abs(x.sum())
    signs = rng.choice((-1.0, 1.0), size=(trials, len(x)))
    b = int((np.abs(signs @ x) >= obs - 1e-9).sum())
    return (b + 1) / (trials + 1)


def bootstrap(d, trials, seed):
    """Percentile 95% interval for the mean difference, and the shift-method two-sided p value."""
    rng = np.random.default_rng(seed)
    x = np.asarray(d)
    n = len(x)
    means = np.sort(x[rng.integers(0, n, size=(trials, n))].mean(axis=1))
    m = x.mean()
    lo, hi = float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))
    p = float(np.mean(np.abs(means - means.mean()) >= abs(m) - 1e-12))
    return lo, hi, p, means.tolist()


# ---- 1. the ten-topic example (scores in hundredths, so ties are exact) -----------------
A = [42, 31, 55, 28, 61, 47, 35, 52, 39, 44]
B = [45, 36, 54, 33, 66, 49, 41, 58, 37, 51]
d100 = [b - a for a, b in zip(A, B)]
d = [x / 100 for x in d100]
n = len(d)
dbar = mean(d)
dev = [x - dbar for x in d]
ss = sum(v * v for v in dev)
s_d = math.sqrt(ss / (n - 1))
se = s_d / math.sqrt(n)
t, p_t = paired_t(d)
tcrit = stats.t.ppf(0.975, n - 1)
w, l, p_sign = sign_test(d)
absd = [abs(x) for x in d100]
ranks = midranks(absd)
wplus = sum(r for r, x in zip(ranks, d100) if x > 0)
wminus = sum(r for r, x in zip(ranks, d100) if x < 0)
# exact null distributions over all 2^10 sign assignments
rand_null, wil_null = [], []
for signs in itertools.product((1, -1), repeat=n):
    rand_null.append(sum(s * x for s, x in zip(signs, d100)) / n / 100)
    wil_null.append(sum(r for r, s in zip(ranks, signs) if s > 0))
obs_w = min(wplus, wminus)
total_rank = n * (n + 1) / 2
p_wil_exact = sum(1 for x in wil_null if min(x, total_rank - x) <= obs_w + 1e-9) / len(wil_null)
p_wil_scipy = stats.wilcoxon(d100).pvalue
extreme = sum(1 for x in rand_null if abs(x) >= dbar - 1e-12)
p_rand_exact = extreme / len(rand_null)
upper = sum(1 for x in rand_null if x >= dbar - 1e-12)
mc = [randomization(d, 100_000, s) for s in range(30)]
boot = [bootstrap(d, 100_000, s) for s in range(30)]
lo0, hi0, pb0, means0 = boot[0]
# t-based 95% interval for comparison
t_lo, t_hi = dbar - tcrit * se, dbar + tcrit * se
out["toy"] = {
    "A": A, "B": B, "d": d, "dbar": dbar, "dev": dev, "dev_sq": [v * v for v in dev], "ss": ss,
    "s_d": s_d, "se": se, "t": t, "df": n - 1, "p_t": p_t, "t_crit": tcrit, "t_ci": [t_lo, t_hi],
    "sign": {"wins": w, "losses": l, "p": p_sign},
    "wilcoxon": {"abs": absd, "ranks": ranks, "W_plus": wplus, "W_minus": wminus,
                 "p_exact": p_wil_exact, "p_scipy": p_wil_scipy,
                 "count_le": sum(1 for x in wil_null if min(x, total_rank - x) <= obs_w + 1e-9)},
    "randomization": {"exact_extreme": extreme, "exact_upper": upper, "p_exact": p_rand_exact,
                      "null": sorted(rand_null),
                      "mc_seed0": mc[0], "mc": mq(mc)},
    "bootstrap": {"ci_seed0": [lo0, hi0], "p_seed0": pb0,
                  "ci_lo": mq([b[0] for b in boot]), "ci_hi": mq([b[1] for b in boot]),
                  "p": mq([b[2] for b in boot]),
                  "hist_seed0": means0[::50]},
}
# what the randomization test does when one topic carries the whole difference
d_one = [0.0] * 9 + [0.36]
one_null = [sum(s * x for s, x in zip(signs, d_one)) / n for signs in itertools.product((1, -1), repeat=n)]
out["toy"]["one_topic"] = {"p_rand": sum(1 for x in one_null if abs(x) >= 0.036 - 1e-12) / 1024,
                           "p_t": paired_t(d_one)[1]}

# ---- 2. stemming on Cranfield ---------------------------------------------------------------
stem_run, nostem_run = run("BM25"), run("BM25 unstemmed")
ap_s = [ap(stem_run[q], REL[q]) for q in QIDS]
ap_u = [ap(nostem_run[q], REL[q]) for q in QIDS]
dc = [s - u for s, u in zip(ap_s, ap_u)]
tc, ptc = paired_t(dc)
wc, lc, psc = sign_test(dc)
ties_c = sum(1 for x in dc if x == 0)
nz = [x for x in dc if x != 0]
wil_c = stats.wilcoxon(nz)
mc_c = [randomization(dc, 20_000, s) for s in range(30)]
boot_c = [bootstrap(dc, 20_000, s) for s in range(30)]
indep = stats.ttest_ind(ap_s, ap_u)
out["cranfield"] = {
    "map_stem": mean(ap_s), "map_nostem": mean(ap_u), "dbar": mean(dc), "s_d": sd(dc),
    "sd_ap_stem": sd(ap_s), "sd_ap_nostem": sd(ap_u),
    "se": sd(dc) / math.sqrt(len(dc)), "t": tc, "p_t": ptc,
    "t_ci": [mean(dc) - stats.t.ppf(0.975, len(dc) - 1) * sd(dc) / math.sqrt(len(dc)),
             mean(dc) + stats.t.ppf(0.975, len(dc) - 1) * sd(dc) / math.sqrt(len(dc))],
    "wins": wc, "losses": lc, "ties": ties_c, "p_sign": psc,
    "p_wilcoxon": wil_c.pvalue,
    "p_rand": mq(mc_c), "p_rand_seed0": mc_c[0],
    "boot_ci_lo": mq([b[0] for b in boot_c]), "boot_ci_hi": mq([b[1] for b in boot_c]),
    "boot_p": mq([b[2] for b in boot_c]),
    "unpaired_t": indep.statistic, "unpaired_p": indep.pvalue,
    "effect_size_dz": mean(dc) / sd(dc),
    "big_wins": sorted(dc, reverse=True)[:5], "big_losses": sorted(dc)[:5],
    "diffs_sorted": sorted(dc),
    "ap_pairs": list(zip(ap_u, ap_s)),
}

# ---- 3. topic-set size ------------------------------------------------------------------------
pairs = {
    "stemming": ("BM25", "BM25 unstemmed"),
    "TF-IDF vs BIM": ("TF-IDF", "BIM"),
    "stop words": ("BM25", "BM25 stop words kept"),
}
apq = {}
for a, b in pairs.values():
    for s in (a, b):
        if s not in apq:
            r = run(s)
            apq[s] = {q: ap(r[q], REL[q]) for q in QIDS}
SIZES = [5, 10, 25, 50, 100, 150]
sizes_out = {}
for label, (a, b) in pairs.items():
    full = mean(apq[a][q] - apq[b][q] for q in QIDS)
    rows = []
    for nq in SIZES:
        wrong, power = [], []
        for seed in range(30):
            rng = random.Random(seed * 1000 + nq)
            wr = pw = 0
            draws = 300
            for _ in range(draws):
                sub = rng.sample(QIDS, nq)
                dd = [apq[a][q] - apq[b][q] for q in sub]
                m = mean(dd)
                if m * full < 0:
                    wr += 1
                if sd(dd) > 0:
                    tt, pp = paired_t(dd)
                    if pp < 0.05 and tt * full > 0:
                        pw += 1
            wrong.append(wr / draws)
            power.append(pw / draws)
        rows.append({"n": nq, "wrong_sign": mq(wrong), "power": mq(power)})
    sizes_out[label] = {"systems": [a, b], "full_diff": full, "rows": rows,
                        "p_full": paired_t([apq[a][q] - apq[b][q] for q in QIDS])[1]}
out["sizes"] = sizes_out

# ---- 4. multiple comparisons ------------------------------------------------------------------
# A null variant: per query, baseline AP plus the absolute stemming difference with a random
# sign, so variant and baseline are exchangeable query by query (the null hypothesis is true).
absdc = [abs(x) for x in dc]
M = [1, 2, 5, 10, 20, 30, 50]
mult = []
for m in M:
    raw, bonf = [], []
    x = np.asarray(absdc)
    nq = len(x)
    for seed in range(30):
        rng = np.random.default_rng(seed * 100 + m)
        exps = 1000
        signs = rng.choice((-1.0, 1.0), size=(exps, m, nq))
        dd = signs * x
        tt = dd.mean(axis=2) / (dd.std(axis=2, ddof=1) / math.sqrt(nq))
        ps = 2 * stats.t.sf(np.abs(tt), nq - 1)
        pmin = ps.min(axis=1)
        raw.append(float(np.mean(pmin < 0.05)))
        bonf.append(float(np.mean(pmin < 0.05 / m)))
    mult.append({"m": m, "fwer_raw": mq(raw), "fwer_bonf": mq(bonf), "theory": 1 - 0.95 ** m,
                 "expected_false": 0.05 * m})
out["multiple"] = mult

# topics needed for 80% power at 0.05 and at the Bonferroni level 0.05/20 (normal approximation)
ratio = sd(dc) / mean(dc)
out["planning"] = {
    "z_sum_sq": (stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) ** 2,
    "n_80": (stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) ** 2 * ratio ** 2,
    "n_80_bonf20": (stats.norm.ppf(1 - 0.0025 / 2) + stats.norm.ppf(0.8)) ** 2 * ratio ** 2,
    "power_normal": {n: float(stats.norm.sf(stats.norm.ppf(0.975) - mean(dc) / (sd(dc) / math.sqrt(n))))
                     for n in (25, 50, 100)},
}

# ---- asserts: every number the library article significance-testing states from this script -------
def near(x, want, tol):
    assert abs(x - want) <= tol + 1e-12, (x, want)    # tol is half a unit of the last digit printed


def mq_near(m, med, lo, hi, tol):
    near(m["median"], med, tol); near(m["q1"], lo, tol); near(m["q3"], hi, tol)


T, C = out["toy"], out["cranfield"]
# ten-topic example
near(dbar, 0.036, 1e-12); near(ss, 0.00844, 1e-12); near(s_d, 0.0306, 5e-5); near(se, 0.00968, 5e-6)
near(t, 3.72, 5e-3); near(p_t, 0.0048, 5e-5); near(tcrit, 2.262, 5e-4)
near(t_lo, 0.014, 5e-4); near(t_hi, 0.058, 5e-4)
assert (w, l) == (8, 2); near(p_sign, 0.109, 5e-4)
assert (wplus, wminus) == (51.5, 3.5) and T["wilcoxon"]["count_le"] == 12; near(p_wil_exact, 0.012, 5e-4)
assert (extreme, upper) == (14, 7); near(p_rand_exact, 0.0137, 5e-5)
mq_near(T["randomization"]["mc"], 0.0137, 0.0135, 0.0140, 5e-5)
mq_near(T["bootstrap"]["ci_lo"], 0.017, 0.017, 0.017, 5e-4)
mq_near(T["bootstrap"]["ci_hi"], 0.053, 0.053, 0.053, 5e-4)
mq_near(T["bootstrap"]["p"], 0.00016, 0.00014, 0.00019, 5e-6)
near(math.sqrt(sum(x * x for x in d)) / n, 0.0146, 5e-5); near(math.sqrt(ss) / n, 0.0092, 5e-5)
assert T["one_topic"]["p_rand"] == 1.0; near(T["one_topic"]["p_t"], 0.34, 5e-3)
# stemming on Cranfield
assert len(dc) == 225
near(C["map_stem"], 0.307, 5e-4); near(C["map_nostem"], 0.282, 5e-4)
near(C["dbar"], 0.02434, 5e-6); near(C["dbar"], 0.024, 5e-4); near(C["s_d"], 0.1093, 5e-5)
near(C["sd_ap_stem"], 0.2394, 5e-5); near(C["sd_ap_nostem"], 0.2277, 5e-5)
near(C["se"], 0.0073, 5e-5); near(C["t"], 3.34, 5e-3); near(C["p_t"], 0.0010, 5e-5)
near(C["t_ci"][0], 0.010, 5e-4); near(C["t_ci"][1], 0.039, 5e-4)
assert (C["wins"], C["losses"], C["ties"]) == (129, 83, 13); near(C["p_sign"], 0.0019, 5e-5)
# test-collections: the largest per-query loss from stemming (0.45), and the spread of per-query AP
# against the mean difference ("nine to ten times": 0.2277 / 0.0243 = 9.4, 0.2394 / 0.0243 = 9.8)
near(-C["big_losses"][0], 0.45, 5e-3)
assert all(9 <= C[k] / C["dbar"] <= 10 for k in ("sd_ap_stem", "sd_ap_nostem"))
near(C["p_wilcoxon"], 0.0003, 5e-5)
mq_near(C["p_rand"], 0.0007, 0.0006, 0.0008, 5e-5)
mq_near(C["boot_p"], 0.0011, 0.0009, 0.0012, 5e-5)
near(C["boot_ci_lo"]["median"], 0.010, 5e-4); near(C["boot_ci_hi"]["median"], 0.039, 5e-4)
near(C["unpaired_t"], 1.11, 5e-3); near(C["unpaired_p"], 0.27, 5e-3)
near(C["effect_size_dz"], 0.22, 5e-3)
near(225 / 224 * C["effect_size_dz"] ** 2, 0.05, 5e-3)          # extra term about 5% of the scatter term
# topic-set size: medians of 300 subsets x 30 seeds, as the article's table and figure caption state them
want = {"stemming": {10: (0.23, 0.06), 25: (0.12, 0.15), 50: (0.03, 0.32), 100: (0.0, 0.66)},
        "TF-IDF vs BIM": {10: (0.05, 0.28), 25: (0.003, 0.67), 50: (0.0, 0.94), 100: (0.0, 1.0)}}
for label, rows in want.items():
    got = {r["n"]: r for r in sizes_out[label]["rows"]}
    for nq, (wr, pw) in rows.items():
        near(got[nq]["wrong_sign"]["median"], wr, 5e-3 if wr >= 0.01 else 5e-4)
        near(got[nq]["power"]["median"], pw, 5e-3)
near(sizes_out["stemming"]["full_diff"], 0.024, 5e-4); near(sizes_out["TF-IDF vs BIM"]["full_diff"], 0.074, 5e-4)
near(sizes_out["stop words"]["full_diff"], 0.001, 5e-4); assert sizes_out["stop words"]["p_full"] > 0.05
g = {r["n"]: r for r in sizes_out["stemming"]["rows"]}
assert 8 <= 1 / g[25]["wrong_sign"]["median"] <= 10 and 6 <= 1 / g[25]["power"]["median"] <= 8   # one in nine, one in seven
# multiple comparisons
mm = {r["m"]: r for r in mult}
near(mm[20]["fwer_raw"]["median"], 0.63, 5e-3); near(mm[20]["theory"], 0.64, 5e-3); near(mm[10]["theory"], 0.40, 5e-3)
near(mm[20]["fwer_bonf"]["median"], 0.038, 5e-4)
assert all(r["fwer_bonf"]["median"] <= 0.05 for r in mult)
# planning
near(out["planning"]["n_80"], 158.4, 0.05); near(out["planning"]["n_80"], 158, 0.5)
near(out["planning"]["n_80_bonf20"], 300, 2); near(out["planning"]["power_normal"][100], 0.61, 5e-3)
print("asserts passed")

Path("data").mkdir(exist_ok=True)
Path("data/significance.json").write_text(json.dumps(out, indent=1))

T = out["toy"]
print("toy: dbar", dbar, "ss", round(ss, 6), "s_d", round(s_d, 5), "se", round(se, 5), "t", round(t, 4), "p", round(p_t, 5), "tcrit", round(tcrit, 4), "CI", [round(x, 4) for x in (t_lo, t_hi)])
print("dev", [round(x, 3) for x in dev], "dev^2", [round(x * x, 6) for x in dev])
print("sign", w, l, round(p_sign, 5))
print("wilcoxon ranks", ranks, "W+", wplus, "W-", wminus, "p exact", round(p_wil_exact, 5), "count", T["wilcoxon"]["count_le"], "scipy", round(p_wil_scipy, 5))
print("rand exact", extreme, upper, round(p_rand_exact, 5), "mc seed0", mc[0], "mc", T["randomization"]["mc"])
print("boot seed0 CI", [round(x, 4) for x in (lo0, hi0)], "p", pb0, "CIlo", T["bootstrap"]["ci_lo"], "CIhi", T["bootstrap"]["ci_hi"], "p", T["bootstrap"]["p"])
print("one topic", T["one_topic"])
C = out["cranfield"]
print("cranfield", {k: (round(v, 5) if isinstance(v, float) else v) for k, v in C.items() if k not in ("diffs_sorted", "ap_pairs")})
for label, v in sizes_out.items():
    print(label, v["systems"], round(v["full_diff"], 4), "p_full", v["p_full"])
    for r in v["rows"]:
        print("   n", r["n"], "wrong", {k: round(x, 3) for k, x in r["wrong_sign"].items()}, "power", {k: round(x, 3) for k, x in r["power"].items()})
for r in mult:
    print(r["m"], "raw", {k: round(x, 3) for k, x in r["fwer_raw"].items()}, "bonf", {k: round(x, 3) for k, x in r["fwer_bonf"].items()}, "theory", round(r["theory"], 3))
print("planning", out["planning"])
