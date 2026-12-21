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

# ---------------------------------------------------------------------------------------------
print('\n== Reference pass (Nov 2026)')
# Numbers added to online-evaluation when it was converted to the reference style.

def check(name, got, want, tol=5e-4):
    ok = abs(got - want) <= tol
    print(f"  {'ok ' if ok else 'BAD'} {name}: {got:.4f} (article {want})")
    assert ok, name

# the exact sample-size formula written out for the one-point case
check("(z_a + z_b)^2", (z_a + z_b) ** 2, 7.849)
n_exact_1 = (z_a + z_b) ** 2 * (0.40 * 0.60 + 0.41 * 0.59) / 0.01 ** 2
check("exact n, 40% to 41%", n_exact_1, 37824, 0.5)
# worked problem 1: a 20% click rate, one point
n_rule_20 = 16 * 0.20 * 0.80 / 0.01 ** 2
n_exact_20 = (z_a + z_b) ** 2 * (0.20 * 0.80 + 0.21 * 0.79) / 0.01 ** 2
check("rule of thumb, 20% to 21%", n_rule_20, 25600, 0.5)
print("  exact, 20% to 21%:", n_exact_20)
check("exact n, 20% to 21%", n_exact_20, 25580, 1.0)
check("ratio to the 40% case (rule)", n_rule_20 / 38400, 0.667)

# fairness of team-draft to a single uniformly random click in the top k: exact, for every k
for k in (1, 2, 3, 4, 5, 6):
    pa = Fraction(0)
    for coins in itertools.product("AB", repeat=3):
        il = team_draft(A, B, coins)[:k]
        pa += Fraction(1, 8) * Fraction(sum(1 for _, t in il if t == "A"), k)
    assert pa == Fraction(1, 2), (k, pa)
print("  a random click in the top k credits A with probability 1/2 for k = 1..6")

# worked problem 2: two rankings that share their top document
A2 = ["a", "b", "c", "d"]
B2 = ["a", "c", "d", "e"]
lists = {}
for coins in itertools.product("AB", repeat=2):
    il = team_draft(A2, B2, coins)[:4]
    lists["".join(coins)] = il
    print("  coins", "".join(coins), il)
assert lists["AA"] == [("a", "A"), ("c", "B"), ("b", "A"), ("d", "B")]
assert lists["AB"] == [("a", "A"), ("c", "B"), ("d", "B"), ("b", "A")]
assert lists["BA"] == [("a", "B"), ("b", "A"), ("c", "A"), ("d", "B")]
assert lists["BB"] == [("a", "B"), ("b", "A"), ("c", "B"), ("d", "A")]
def win_prob(doc):
    w = {"A": Fraction(0), "B": Fraction(0)}
    for il in lists.values():
        team = dict(il)[doc]
        w[team] += Fraction(1, 4)
    return w
assert win_prob("a") == {"A": Fraction(1, 2), "B": Fraction(1, 2)}
assert win_prob("c") == {"A": Fraction(1, 4), "B": Fraction(3, 4)}
assert win_prob("b") == {"A": Fraction(1), "B": Fraction(0)}
assert win_prob("d") == {"A": Fraction(1, 4), "B": Fraction(3, 4)}
print("  click on a:", win_prob("a"), " on c:", win_prob("c"), " on b:", win_prob("b"), " on d:", win_prob("d"))

# worked problem 3: the interleaving summary and a sign test on the wins
wins_a, wins_b, ties = 450, 380, 170
delta_ab = (wins_a + ties / 2) / (wins_a + wins_b + ties) - 0.5
check("Delta_AB", delta_ab, 0.035, 1e-9)
n_dec = wins_a + wins_b
p_sign = 2 * sum(math.comb(n_dec, j) for j in range(wins_a, n_dec + 1)) / 2 ** n_dec
z_sign = (wins_a - 0.5 - n_dec / 2) / (math.sqrt(n_dec) / 2)
print("  sign test on 450 wins of 830: exact p", p_sign, " z with continuity correction", z_sign)
check("sign test p", p_sign, 0.017, 5e-4)
check("z", z_sign, 2.40, 6e-3)

# worked problem 4: the reweighting estimator on a two-action log
q = {"x": Fraction(4, 5), "y": Fraction(1, 5)}          # old system's choice probabilities
mu = {"x": Fraction(3, 10), "y": Fraction(1, 2)}        # click probability when each is shown
for target in ("x", "y"):
    expect = sum(q[a] * (mu[a] if a == target else 0) / q[a] for a in q)
    assert expect == mu[target]
naive = sum(q[a] * mu[a] for a in q)
check("click rate of the log itself", float(naive), 0.34, 1e-12)
# variance of one term of the estimate for the policy 'always y': r/q with probability q*mu, else 0
second = q["y"] * mu["y"] / q["y"] ** 2
var_term = second - mu["y"] ** 2
check("variance of one reweighted term", float(var_term), 2.25, 1e-12)
# the article's formula for a 0/1 outcome, mu/q - mu^2, by enumerating the term's distribution, for both policies
for target in ("x", "y"):
    values = [(q[a_] * mu[a_], 1 / q[a_]) if a_ == target else (q[a_] * mu[a_], Fraction(0)) for a_ in q]
    mean_t = sum(pr * v for pr, v in values)
    var_t = sum(pr * v * v for pr, v in values) - mean_t ** 2
    assert var_t == mu[target] / q[target] - mu[target] ** 2, (target, var_t)
check("variance for 'always x'", float(mu["x"] / q["x"] - mu["x"] ** 2), 0.285, 1e-12)
check("variance of one term if y were always shown", float(mu["y"] * (1 - mu["y"])), 0.25, 1e-12)
rng = np.random.default_rng(0)
n_log = 200000
acts = rng.random(n_log) < float(q["y"])                 # True where y was shown
clicks = rng.random(n_log) < np.where(acts, float(mu["y"]), float(mu["x"]))
est = float(np.mean(np.where(acts, clicks / float(q["y"]), 0.0)))
print("  simulated log of", n_log, "events: reweighted estimate for 'always y'", round(est, 4))
assert abs(est - 0.5) < 0.02

# ---------------------------------------------------------------------------------------------
print('\n== Numbers the online-evaluation page states (Dec 2026)')

# the sample-size table: exact formula rounded to the nearest user, and the rule of thumb
want = {0.02: (9489, 9600), 0.01: (37824, 38400), 0.005: (151005, 153600), 0.002: (942643, 960000)}
for r in S["rows"]:
    ex, rule = want[r["delta"]]
    assert round(r["n_exact"]) == ex, (r["delta"], r["n_exact"])
    assert round(r["n_rule"]) == rule, (r["delta"], r["n_rule"])
assert round(coef, 1) == 15.7
print("  ok  sample-size table and the constant 15.7")

# the simulated A/B design at 38,400 users per group: power 80.5% (IQR 80.0 to 81.1), false positives 5.0%
sim = S["sim"]
assert sim["n_per_arm"] == 38400
assert round(100 * sim["power"]["median"], 1) == 80.5
assert round(100 * sim["power"]["q1"], 1) == 80.0 and round(100 * sim["power"]["q3"], 1) == 81.1
assert round(100 * sim["false_pos"]["median"], 1) == 5.0
print("  ok  simulated power 80.5% (80.0 to 81.1), false positives 5.0%")

# the eight team-draft lists of A = (a, b, c, d), B = (b, e, a, f), and the credit for three click patterns
lists_page = {
    "AAA": "aA bB cA eB dA fB", "AAB": "aA bB cA eB fB dA", "ABA": "aA bB eB cA dA fB", "ABB": "aA bB eB cA fB dA",
    "BAA": "bB aA cA eB dA fB", "BAB": "bB aA cA eB fB dA", "BBA": "bB aA eB cA dA fB", "BBB": "bB aA eB cA fB dA",
}
for t_ in traces:
    got = " ".join(f"{d}{tm}" for d, tm in zip(t_["list"], t_["teams"]))
    assert got == lists_page[t_["coins"]], (t_["coins"], got)
    assert t_["b,e"][2] == "B" and t_["a"][2] == "A" and t_["a,e"][2] == "tie"
assert all(v == "1/8" for v in out["team_draft"]["distinct"].values()) and len(out["team_draft"]["distinct"]) == 8
print("  ok  eight team-draft lists, each 1/8; b,e -> B, a -> A, a,e -> tie under every sequence")

# the ambiguous query (Chapelle et al., 2012, section 3.2)
assert win == {"R1": Fraction(49, 100), "R2": Fraction(51, 100), "tie": Fraction(0)}
assert sat == {"R1": Fraction(98, 100), "R2": Fraction(51, 100)}
print("  ok  ambiguous query: R2 wins 51/100, R1 49/100; satisfied in the top two 98% and 51%")

# Problem 4: the log is worth one ninth as much per event for 'always y'
assert mu["y"] * (1 - mu["y"]) / var_term == Fraction(1, 9)
print("  ok  problem 4: 0.25 / 2.25 = 1/9")


def balanced(A, B, a_first):
    """Balanced interleaving (Radlinski et al., 2008, Algorithm 1): the lagging pointer picks next."""
    il, ka, kb = [], 0, 0
    while ka < len(A) and kb < len(B):
        if ka < kb or (ka == kb and a_first):
            if A[ka] not in il:
                il.append(A[ka])
            ka += 1
        else:
            if B[kb] not in il:
                il.append(B[kb])
            kb += 1
    return il


def balanced_credit(A, B, il, clicked):
    """Credit of Radlinski et al. (2008), eq. 1-3: compare clicks in the top k of A and of B, where k is the
    smallest depth at which the lowest click appears in A or in B."""
    low = max(il.index(c) for c in clicked)
    doc = il[low]
    k = min(A.index(doc) + 1 if doc in A else 10 ** 9, B.index(doc) + 1 if doc in B else 10 ** 9)
    ha = sum(1 for c in clicked if c in A[:k])
    hb = sum(1 for c in clicked if c in B[:k])
    return "A" if ha > hb else "B" if hb > ha else "tie"


# the flaw: A = (a, b, c, d), B = (b, c, d, a); one uniformly random click credits B three times in four
A3, B3 = ["a", "b", "c", "d"], ["b", "c", "d", "a"]
for a_first, expect in ((True, ["a", "b", "c", "d"]), (False, ["b", "a", "c", "d"])):
    il = balanced(A3, B3, a_first)
    assert il == expect, il
    wins_b = Fraction(sum(balanced_credit(A3, B3, il, [d]) == "B" for d in il), len(il))
    assert wins_b == Fraction(3, 4), (a_first, wins_b)
print("  ok  balanced interleaving of (a,b,c,d) and (b,c,d,a): lists (a,b,c,d) and (b,a,c,d);"
      " a random click credits B with probability 3/4 under each coin")
