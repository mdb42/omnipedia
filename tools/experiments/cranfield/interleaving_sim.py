"""Simulated users for the online-evaluation article.

Rankings come from two Cranfield runs, BM25 with and without stemming (stemmed is better on
the judgments: MAP 0.307 against 0.282). Simulated users click under a position-based model,
an assumption chosen for illustration and not fitted to any log:

    P(click on the result at rank r) = exam[r] * attract[grade of the document]
    exam[r] = 1 / r                         for ranks 1..10
    attract = 0.9 (grades 1-2), 0.6 (grade 3), 0.3 (grade 4), 0.05 (nonrelevant)

1. Position bias: clicks by rank against the fraction of results that are relevant by rank.
2. Sensitivity: an A/B test on clicks per query (two independent groups) against team-draft
   interleaving (one group; per impression +1 if A's team gets more clicks, -1 if B's, 0 if
   tied). For users who all behave alike and for users whose click probabilities are scaled by
   a gamma(0.5, 2) factor, the mean and variance of each design's per-impression statistic
   are estimated from 400,000 impressions (30 seeds, median and IQR), giving the impressions
   needed for 80% power at 0.05. Those sizes are then checked by simulating 100 experiments
   (30 runs): power in the right direction, and the error rate when both systems are BM25.

Writes data/interleaving.json for tools/figures/online-evaluation.py.
Run from this directory with a Python that has ir_datasets, nltk, numpy and scipy.
"""
import itertools
import json
import math
import statistics
from pathlib import Path

import numpy as np
from scipy import stats

from evalruns import QIDS, QRELS, run

K = 10
EXAM = np.array([1 / r for r in range(1, K + 1)])
ATTR = {1: 0.9, 2: 0.9, 3: 0.6, 4: 0.3}
NONREL = 0.05


def attract(q, d):
    g = QRELS[q].get(d, 0)
    return ATTR.get(g, NONREL)


def mq(xs):
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return {"median": statistics.median(xs), "q1": q[0], "q3": q[2]}


A_run, B_run = run("BM25"), run("BM25 unstemmed")
nq = len(QIDS)

# per-query click probabilities for the plain top-10 lists
def probs(r):
    return np.array([[EXAM[i] * attract(q, r[q][i]) if i < len(r[q]) else 0 for i in range(K)] for q in QIDS])


PA, PB = probs(A_run), probs(B_run)
relA = np.array([[1.0 if QRELS[q].get(A_run[q][i], 0) > 0 else 0 for i in range(K)] for q in QIDS])

# ---- team-draft interleavings: 2^5 coin sequences for 10 positions ------------------------------


def team_draft(A, B, coins, k=K):
    shown, il = set(), []
    for first in coins:
        for who in (first, "B" if first == "A" else "A"):
            src = A if who == "A" else B
            nxt = next((d for d in src if d not in shown), None)
            if nxt is not None and len(il) < k:
                shown.add(nxt)
                il.append((nxt, who))
    return il


COINS = list(itertools.product("AB", repeat=K // 2))
IP = np.zeros((nq, len(COINS), K))      # click probability at each interleaved position
IT = np.zeros((nq, len(COINS), K))      # 1 if the position belongs to team A, -1 if team B
for qi, q in enumerate(QIDS):
    for ci, coins in enumerate(COINS):
        il = team_draft(A_run[q], B_run[q], coins)
        for i, (d, t) in enumerate(il):
            IP[qi, ci, i] = EXAM[i] * attract(q, d)
            IT[qi, ci, i] = 1 if t == "A" else -1

# the same interleaving machinery with B replaced by A, for the null check
IPN = np.zeros((nq, len(COINS), K))
ITN = np.zeros((nq, len(COINS), K))
for qi, q in enumerate(QIDS):
    for ci, coins in enumerate(COINS):
        il = team_draft(A_run[q], A_run[q], coins)
        for i, (d, t) in enumerate(il):
            IPN[qi, ci, i] = EXAM[i] * attract(q, d)
            ITN[qi, ci, i] = 1 if t == "A" else -1


# Users differ: each impression gets a click propensity u that multiplies every click
# probability (capped at 1). "uniform" users all have u = 1; "varied" users draw u from a gamma
# distribution with mean 1 and variance 2 (another assumption, for illustration).
USERS = {"uniform": None, "varied": (0.5, 2.0)}


def propensity(rng, n, kind):
    if USERS[kind] is None:
        return np.ones((n, 1))
    shape, scale = USERS[kind]
    return rng.gamma(shape, scale, size=(n, 1))


def interleave_outcomes(rng, n, ip, it, kind):
    qi = rng.integers(0, nq, n)
    ci = rng.integers(0, len(COINS), n)
    p = np.minimum(1.0, ip[qi, ci] * propensity(rng, n, kind))
    clicks = rng.random((n, K)) < p
    return np.sign((clicks * it[qi, ci]).sum(axis=1))      # +1 A wins, -1 B wins, 0 tie


def ab_clicks(rng, n, pm, kind):
    qi = rng.integers(0, nq, n)
    p = np.minimum(1.0, pm[qi] * propensity(rng, n, kind))
    return (rng.random((n, K)) < p).sum(axis=1)


def interleave_test(rng, n, ip, it, kind):
    o = interleave_outcomes(rng, n, ip, it, kind)
    wins, losses = int((o > 0).sum()), int((o < 0).sum())
    if wins + losses == 0:
        return 1.0, 0
    return stats.binomtest(wins, wins + losses, 0.5).pvalue, wins - losses


def ab_test(rng, n, pa, pb, kind):
    ca, cb = ab_clicks(rng, n // 2, pa, kind), ab_clicks(rng, n // 2, pb, kind)
    return stats.ttest_ind(ca, cb, equal_var=False).pvalue, ca.mean() - cb.mean()


out = {"model": {"exam": EXAM.tolist(), "attract": ATTR, "nonrel": NONREL, "users": USERS}}
out["clicks_per_query"] = {"A": float(PA.sum(axis=1).mean()), "B": float(PB.sum(axis=1).mean())}
out["click_rate_by_rank"] = PA.mean(axis=0).tolist()
out["relevant_by_rank"] = relA.mean(axis=0).tolist()
out["same_doc_by_rank"] = {"grade_2": (EXAM * 0.9).tolist(), "nonrelevant": (EXAM * NONREL).tolist()}
# share of queries whose top result is the same document in both rankings
out["same_top1"] = float(np.mean([A_run[q][0] == B_run[q][0] for q in QIDS]))

Z = stats.norm.ppf(0.975) + stats.norm.ppf(0.80)
designs = {}
for kind in USERS:
    est = {"il_mean": [], "il_var": [], "il_tie": [], "ab_delta": [], "ab_var": [], "n_il": [], "n_ab": []}
    for seed in range(30):
        rng = np.random.default_rng(seed)
        o = interleave_outcomes(rng, 400_000, IP, IT, kind)
        ca, cb = ab_clicks(rng, 400_000, PA, kind), ab_clicks(rng, 400_000, PB, kind)
        m, v = o.mean(), o.var()
        delta, var = ca.mean() - cb.mean(), (ca.var() + cb.var()) / 2
        est["il_mean"].append(float(m))
        est["il_var"].append(float(v))
        est["il_tie"].append(float(np.mean(o == 0)))
        est["ab_delta"].append(float(delta))
        est["ab_var"].append(float(var))
        # impressions for 80% power at two-sided 0.05: interleaving is a one-sample test on o,
        # A/B a two-sample test with half the impressions in each group
        est["n_il"].append(float(Z ** 2 * v / m ** 2))
        est["n_ab"].append(float(2 * 2 * Z ** 2 * var / delta ** 2))
    designs[kind] = {k: mq(v) for k, v in est.items()}
    designs[kind]["ratio"] = designs[kind]["n_ab"]["median"] / designs[kind]["n_il"]["median"]
    print(kind, {k: {a: round(b, 5) for a, b in v.items()} if isinstance(v, dict) else round(v, 2)
                 for k, v in designs[kind].items()}, flush=True)
out["designs"] = designs

# check: simulated power at the predicted sizes, and the error rate when nothing differs
check = {}
for kind in USERS:
    n_il = int(round(designs[kind]["n_il"]["median"]))
    n_ab = int(round(designs[kind]["n_ab"]["median"]))
    acc = {"il": [], "ab": [], "il_null": [], "ab_null": []}
    for seed in range(30):
        rng = np.random.default_rng(10_000 + seed)
        R = 100
        c = dict.fromkeys(acc, 0)
        for _ in range(R):
            p, s = interleave_test(rng, n_il, IP, IT, kind)
            c["il"] += p < 0.05 and s > 0
            p, s = interleave_test(rng, n_il, IPN, ITN, kind)
            c["il_null"] += p < 0.05
            if n_ab <= 200_000:
                p, s = ab_test(rng, n_ab, PA, PB, kind)
                c["ab"] += p < 0.05 and s > 0
                p, s = ab_test(rng, n_ab, PA, PA, kind)
                c["ab_null"] += p < 0.05
        for k in acc:
            acc[k].append(c[k] / R)
    check[kind] = {"n_il": n_il, "n_ab": n_ab, **{k: mq(v) for k, v in acc.items()}}
    print(kind, check[kind], flush=True)
out["check"] = check

Path("data").mkdir(exist_ok=True)
Path("data/interleaving.json").write_text(json.dumps(out, indent=1))
print("clicks per query", out["clicks_per_query"], "same top1", out["same_top1"])
print("click rate by rank", [round(x, 3) for x in out["click_rate_by_rank"]])
print("relevant by rank", [round(x, 3) for x in out["relevant_by_rank"]])
