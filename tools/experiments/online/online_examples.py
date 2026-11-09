"""Worked examples for the online-evaluation article (no data needed).

1. A/B sample sizes for a difference in click rate: the exact normal-approximation formula,
   Kohavi et al.'s rule of thumb n = 16 sigma^2 / Delta^2, and a seeded simulation of the power
   actually achieved (30 runs of 2,000 experiments).
2. Team-draft interleaving of the rankings A = (a, b, c, d), B = (b, e, a, f): every coin-flip
   sequence, the interleaved list, the teams, and the credit for several click patterns,
   including the expectation for a user who clicks at random.
3. Chapelle et al.'s (2012, section 3.2) ambiguous-query example in which team-draft
   interleaving prefers the worse ranking.

Writes online.json next to this script for tools/figures/online-evaluation.py.
Run: python online_examples.py (numpy and scipy).
"""
import itertools
import json
import math
import statistics
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy import stats

out = {}


def mq(xs):
    q = statistics.quantiles(xs, n=4, method="inclusive")
    return {"median": statistics.median(xs), "q1": q[0], "q3": q[2]}


# ---- 1. sample sizes ------------------------------------------------------------------------
z_a = stats.norm.ppf(0.975)
z_b = stats.norm.ppf(0.80)
coef = 2 * (z_a + z_b) ** 2
p0 = 0.40
rows = []
for delta in (0.02, 0.01, 0.005, 0.002):
    p1 = p0 + delta
    var_avg = (p0 * (1 - p0) + p1 * (1 - p1)) / 2
    n_exact = coef * var_avg / delta ** 2
    n_rule = 16 * p0 * (1 - p0) / delta ** 2
    rows.append({"delta": delta, "relative": delta / p0, "n_exact": n_exact, "n_rule": n_rule})
out["sample_size"] = {"p0": p0, "z_alpha": z_a, "z_beta": z_b, "coef": coef, "rows": rows}

# simulated power at the rule-of-thumb size for delta = 0.01
delta = 0.01
n = int(round(16 * p0 * (1 - p0) / delta ** 2))
powers, nulls = [], []
for seed in range(30):
    rng = np.random.default_rng(seed)
    exps = 2000
    xa = rng.binomial(n, p0, size=exps) / n
    xb = rng.binomial(n, p0 + delta, size=exps) / n
    xn = rng.binomial(n, p0, size=exps) / n
    for treat, store in ((xb, powers), (xn, nulls)):
        pool = (xa + treat) / 2
        se = np.sqrt(pool * (1 - pool) * 2 / n)
        z = (treat - xa) / se
        store.append(float(np.mean(np.abs(z) > z_a)))
out["sample_size"]["sim"] = {"n_per_arm": n, "delta": delta, "power": mq(powers), "false_pos": mq(nulls)}

# ---- 2. team-draft trace -----------------------------------------------------------------------


def team_draft(A, B, coins):
    """coins: one entry per round, 'A' or 'B' = who picks first. Returns list of (doc, team)."""
    shown, out_, ia, ib = set(), [], 0, 0
    r = 0
    while True:
        rest_a = [d for d in A if d not in shown]
        rest_b = [d for d in B if d not in shown]
        if not rest_a and not rest_b:
            break
        first = coins[r] if r < len(coins) else "A"
        for who in (first, "B" if first == "A" else "A"):
            src = A if who == "A" else B
            nxt = next((d for d in src if d not in shown), None)
            if nxt is not None:
                shown.add(nxt)
                out_.append((nxt, who))
        r += 1
    return out_


def credit(il, clicks):
    ha = sum(1 for d, t in il if d in clicks and t == "A")
    hb = sum(1 for d, t in il if d in clicks and t == "B")
    return ha, hb, "A" if ha > hb else "B" if hb > ha else "tie"


A = ["a", "b", "c", "d"]
B = ["b", "e", "a", "f"]
traces = []
for coins in itertools.product("AB", repeat=3):
    il = team_draft(A, B, coins)
    row = {"coins": "".join(coins), "list": [d for d, _ in il], "teams": [t for _, t in il]}
    for name, clicks in (("b,e", {"b", "e"}), ("a", {"a"}), ("b", {"b"}), ("c", {"c"}), ("a,e", {"a", "e"})):
        row[name] = credit(il, clicks)
    traces.append(row)
out["team_draft"] = {"A": A, "B": B, "traces": traces}
# distinct interleavings and their probabilities
dist = {}
for t in traces:
    key = " ".join(f"{d}{t['teams'][i]}" for i, d in enumerate(t["list"]))
    dist[key] = dist.get(key, 0) + Fraction(1, 8)
out["team_draft"]["distinct"] = {k: str(v) for k, v in dist.items()}
# a user who clicks exactly one result, uniformly among the top k shown: P(A wins), P(B wins)
rand_user = {}
for k in (1, 2, 3, 4, 6):
    pa = pb = Fraction(0)
    for t in traces:
        for i in range(min(k, len(t["list"]))):
            w = Fraction(1, 8) * Fraction(1, min(k, len(t["list"])))
            if t["teams"][i] == "A":
                pa += w
            else:
                pb += w
    rand_user[k] = (str(pa), str(pb))
out["team_draft"]["random_single_click"] = rand_user
# a user who clicks b and e (B's results) under every coin sequence
out["team_draft"]["b_e_outcomes"] = sorted({t["b,e"][2] for t in traces})

# ---- 3. the ambiguous-query example -------------------------------------------------------------
# 49% of users want a, 49% want b, 2% want c; each clicks only the first result that satisfies them.
R1 = ["a", "b", "x1", "x2"]
R2 = ["b", "c", "y1", "y2"]
intents = {"a": Fraction(49, 100), "b": Fraction(49, 100), "c": Fraction(2, 100)}
win = {"R1": Fraction(0), "R2": Fraction(0), "tie": Fraction(0)}
for coins in itertools.product("AB", repeat=2):
    il = team_draft(R1, R2, coins)
    for want, pw in intents.items():
        team = next((t for d, t in il if d == want), None)
        outcome = "tie" if team is None else ("R1" if team == "A" else "R2")
        win[outcome] += pw * Fraction(1, 4)
sat = {"R1": intents["a"] + intents["b"], "R2": intents["b"] + intents["c"]}
out["ambiguous"] = {"R1": R1, "R2": R2, "wins": {k: str(v) for k, v in win.items()},
                    "satisfied_top2": {k: str(v) for k, v in sat.items()}}

Path(__file__).with_name("online.json").write_text(json.dumps(out, indent=1))

S = out["sample_size"]
print("z", round(z_a, 4), round(z_b, 4), "coef 2(z_a+z_b)^2 =", round(coef, 3))
for r in S["rows"]:
    print(f"delta {r['delta']} ({r['relative']:.2%}) exact {r['n_exact']:.0f} rule {r['n_rule']:.0f}")
print("sim", S["sim"])
for t in traces:
    print(t["coins"], list(zip(t["list"], t["teams"])), "b,e:", t["b,e"], "a:", t["a"], "c:", t["c"], "a,e:", t["a,e"])
print("distinct", out["team_draft"]["distinct"])
print("random single click", rand_user)
print("ambiguous", out["ambiguous"])
