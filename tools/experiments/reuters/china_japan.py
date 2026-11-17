"""The China/Japan example of Manning, Raghavan, and Schuetze (2008, sections 13.2-13.3), worked in full.

Every number in the Naive Bayes and Bernoulli articles' worked examples comes from here:
count tables, unsmoothed and smoothed estimates, per-term log contributions, the smoothing
sweep over alpha, the linear-classifier weights, and the Bernoulli log-odds decomposition.
Writes data/china_japan.json for the figure scripts.  Run: python china_japan.py
"""
import json
import math
from pathlib import Path

TRAIN = [("Chinese Beijing Chinese", "China"), ("Chinese Chinese Shanghai", "China"),
         ("Chinese Macao", "China"), ("Tokyo Japan Chinese", "Japan")]
TEST = "Chinese Chinese Chinese Tokyo Japan".split()
V = ["Chinese", "Beijing", "Shanghai", "Macao", "Tokyo", "Japan"]
B = len(V)
CLASSES = ["China", "Japan"]
out = {"V": V}


def docs_of(c):
    return [d.split() for d, y in TRAIN if y == c]


prior = {c: len(docs_of(c)) / len(TRAIN) for c in CLASSES}
T = {c: {t: sum(d.count(t) for d in docs_of(c)) for t in V} for c in CLASSES}
tot = {c: sum(T[c].values()) for c in CLASSES}
print("priors", prior)
print("token counts T_ct", T, "totals", tot)
out.update(prior=prior, T=T, tot=tot)


def mult_cond(c, alpha):
    return {t: (T[c][t] + alpha) / (tot[c] + alpha * B) for t in V}


# Unsmoothed (alpha = 0) and add-one (alpha = 1)
for alpha in (0, 1):
    print(f"\nmultinomial, alpha = {alpha}")
    for c in CLASSES:
        cond = mult_cond(c, alpha)
        s = prior[c] * math.prod(cond[t] for t in TEST)
        print(f"  {c}: " + ", ".join(f"{t} {cond[t]:.4f}" for t in V) + f" -> score {s:.6g}")
        out[f"mult_a{alpha}_{c}"] = {"cond": cond, "score": s}

# Log-space table with alpha = 1: contribution of the prior and of each test token type
print("\nlog contributions (natural log), alpha = 1")
logtab = []
for t in ["(prior)"] + sorted(set(TEST), key=TEST.index):
    row = {"term": t, "tf": TEST.count(t) if t != "(prior)" else 1}
    for c in CLASSES:
        lp = math.log(prior[c]) if t == "(prior)" else math.log(mult_cond(c, 1)[t])
        row[c + "_each"] = lp
        row[c] = lp * row["tf"]
    logtab.append(row)
    print(f"  {t:9s} tf={row['tf']}  China {row['China_each']:.3f} x{row['tf']} = {row['China']:.3f}"
          f"   Japan {row['Japan_each']:.3f} x{row['tf']} = {row['Japan']:.3f}")
sums = {c: sum(r[c] for r in logtab) for c in CLASSES}
print("  sums", {c: round(v, 3) for c, v in sums.items()})
post = math.exp(sums["China"]) / (math.exp(sums["China"]) + math.exp(sums["Japan"]))
print(f"  normalized posterior P(China | d) = {post:.3f}")
out.update(logtab=logtab, logsums=sums, post_china=post)


# Smoothing sweep: log odds China vs Japan as alpha varies
def log_odds(alpha):
    cc, cj = mult_cond("China", alpha), mult_cond("Japan", alpha)
    return math.log(prior["China"] / prior["Japan"]) + sum(math.log(cc[t] / cj[t]) for t in TEST)


alphas = [10 ** (x / 50) for x in range(-200, 101)]
sweep = [(a, log_odds(a)) for a in alphas]
lo, hi = 1e-4, 1.0
for _ in range(200):
    mid = math.sqrt(lo * hi)
    lo, hi = (mid, hi) if log_odds(mid) < 0 else (lo, mid)
print(f"\nlog odds China:Japan at alpha 0.01 {log_odds(0.01):.3f}, 0.1 {log_odds(0.1):.3f}, 0.5 {log_odds(0.5):.3f},"
      f" 1 {log_odds(1):.3f}, 10 {log_odds(10):.3f}, large alpha limit {math.log(3):.3f}")
print(f"decision flips from Japan to China at alpha = {hi:.4f}")
out.update(sweep=sweep, alpha_flip=hi)

# Linear form: weight per term, bias
cc, cj = mult_cond("China", 1), mult_cond("Japan", 1)
w = {t: math.log(cc[t] / cj[t]) for t in V}
b = math.log(prior["China"] / prior["Japan"])
print("\nlinear weights w_t = log P(t|China)/P(t|Japan):", {t: round(x, 3) for t, x in w.items()}, "bias", round(b, 3))
print("  score of test doc = b + sum tf*w =", round(b + sum(TEST.count(t) * w[t] for t in V), 3))
out.update(w=w, b=b)

# Bernoulli
print("\nBernoulli")
present = set(TEST)
bern = {}
for c in CLASSES:
    docs = docs_of(c)
    Nct = {t: sum(t in d for d in docs) for t in V}
    p = {t: (Nct[t] + 1) / (len(docs) + 2) for t in V}
    factors = {t: (p[t] if t in present else 1 - p[t]) for t in V}
    s = prior[c] * math.prod(factors.values())
    s_noabs = prior[c] * math.prod(p[t] for t in V if t in present)
    bern[c] = {"Nct": Nct, "p": p, "factor": factors, "score": s, "score_present_only": s_noabs,
               "log": {t: math.log(f) for t, f in factors.items()}}
    print(f"  {c}: N_ct {Nct}")
    print(f"     p {{{', '.join(f'{t}: {x:.3f}' for t, x in p.items())}}}")
    print(f"     factors {{{', '.join(f'{t}: {x:.3f}' for t, x in factors.items())}}}")
    print(f"     score {s:.6f} (log {math.log(s):.3f}); present terms only {s_noabs:.6f}")
lo_b = math.log(bern["China"]["score"] / bern["Japan"]["score"])
post_b = bern["China"]["score"] / (bern["China"]["score"] + bern["Japan"]["score"])
print(f"  log odds China:Japan {lo_b:.3f}; P(China | d) = {post_b:.3f}")
# Decomposition into the RSJ-style form: constant + sum over present terms of presence weights
pc, pj = bern["China"]["p"], bern["Japan"]["p"]
wpres = {t: math.log(pc[t] * (1 - pj[t]) / (pj[t] * (1 - pc[t]))) for t in V}
const = math.log(prior["China"] / prior["Japan"]) + sum(math.log((1 - pc[t]) / (1 - pj[t])) for t in V)
print("  presence weights log[p(1-q)/(q(1-p))]:", {t: round(x, 3) for t, x in wpres.items()})
print(f"  constant (prior + all-absent) {const:.3f}; constant + present weights = {const + sum(wpres[t] for t in present):.3f}")
for t in V:
    print(f"    {t}: log(p/q) if present {math.log(pc[t]/pj[t]):.3f}, log((1-p)/(1-q)) if absent {math.log((1-pc[t])/(1-pj[t])):.3f}")
# Multinomial evidence of Chinese x3 vs Bernoulli single presence
print(f"  multinomial odds factor of Chinese x3: {(cc['Chinese']/cj['Chinese'])**3:.3f}; Bernoulli presence factor {pc['Chinese']/pj['Chinese']:.3f}")
# Bernoulli decision when the test document has Chinese only (drop Tokyo, Japan)
out.update(bern=bern, bern_logodds=lo_b, bern_post=post_b, bern_wpres=wpres, bern_const=const)

# Underflow: how many tokens of probability 1e-4 before a product underflows double precision
n, x = 0, 1.0
while x > 0:
    x *= 1e-4
    n += 1
print(f"\nproduct of 1e-4 underflows to 0 after {n} factors (smallest subnormal ~4.9e-324)")
out["underflow_n"] = n

Path(__file__).with_name("data").mkdir(exist_ok=True)
json.dump(out, open(Path(__file__).with_name("data") / "china_japan.json", "w"), indent=1)

print('\n== Reference pass (Nov 2026)')
import itertools
from fractions import Fraction as Fr


def close(x, y, tol=5e-4):
    return abs(x - y) < tol


# --- naive-bayes: maximum likelihood. No distribution beats the relative frequencies (checked on a grid of
# 2,000 seeded random distributions for the China class, counts 5,1,1,1,0,0).
import random
rnd = random.Random(790)
Tc = [T["China"][t] for t in V]
mle = [x / sum(Tc) for x in Tc]
ll = lambda th: sum(n * math.log(p) for n, p in zip(Tc, th) if n)
for _ in range(2000):
    g = [rnd.gammavariate(1, 1) for _ in V]
    th = [x / sum(g) for x in g]
    assert ll(th) <= ll(mle) + 1e-12
assert mle[0] == 0.625 and mle[4] == 0 and prior["China"] == 0.75
print("MLE: 2,000 random distributions never beat the relative frequencies", [round(x, 3) for x in mle])

# --- naive-bayes: add-one smoothing is the posterior mean under a uniform Dirichlet prior.
# E[theta_t] = Z(a + e_t) / Z(a) with Z(a) = prod Gamma(a_t) / Gamma(sum a), evaluated with lgamma.
def logZ(a):
    return sum(math.lgamma(x) for x in a) - math.lgamma(sum(a))
for c in CLASSES:
    a = [T[c][t] + 1 for t in V]
    for i, t in enumerate(V):
        a2 = a[:]; a2[i] += 1
        mean = math.exp(logZ(a2) - logZ(a))
        assert close(mean, mult_cond(c, 1)[t], 1e-12), (c, t)
a = [T["China"][t] + 1 for t in V]
assert a == [6, 2, 2, 2, 1, 1] and sum(a) == 14
print("Dirichlet(6,2,2,2,1,1) posterior means equal the add-one estimates 6/14, 2/14, 1/14")
# the mode under the uniform prior is the MLE; under Dirichlet(2,...,2) it is the add-one estimate
mode2 = [(T["China"][t] + 2 - 1) / (tot["China"] + 2 * B - B) for t in V]
assert all(close(m, mult_cond("China", 1)[t], 1e-12) for m, t in zip(mode2, V))
# heavy smoothing: every estimate tends to 1/6 and the log odds to log 3
assert close(mult_cond("China", 1e9)["Tokyo"], 1 / 6, 1e-6) and close(log_odds(1e9), math.log(3), 1e-6)

# --- naive-bayes: the algorithm, and a token outside the vocabulary
lo1 = log_odds(1)
assert close(lo1, 0.799)
shift = math.log((1 / 14) / (1 / 9))
print(f"OOV token given the zero-count probability: shift {shift:.3f}; one such token {lo1 + shift:.3f}, two {lo1 + 2 * shift:.3f}")
assert close(shift, -0.442) and close(lo1 + shift, 0.357) and close(lo1 + 2 * shift, -0.085)

# --- naive-bayes, Problem 1 (Exercise 13.9, multinomial): Taipei/Taiwan data
TR2 = [("Taipei Taiwan", 1), ("Macao Taiwan Shanghai", 1), ("Japan Sapporo", 0), ("Sapporo Osaka Taiwan", 0)]
TEST2 = "Taiwan Taiwan Sapporo".split()
V2 = sorted({w for d, _ in TR2 for w in d.split()})
assert len(V2) == 7
def mult2(y):
    toks = [w for d, yy in TR2 if yy == y for w in d.split()]
    assert len(toks) == 5
    cond = {w: Fr(toks.count(w) + 1, len(toks) + len(V2)) for w in V2}
    s = Fr(1, 2)
    for w in TEST2:
        s *= cond[w]
    return cond, s
(c1, s1), (c0, s0) = mult2(1), mult2(0)
assert (c1["Taiwan"], c1["Sapporo"], c0["Taiwan"], c0["Sapporo"]) == (Fr(1, 4), Fr(1, 12), Fr(1, 6), Fr(1, 4))
assert s1 == Fr(1, 384) and s0 == Fr(1, 288) and s1 / (s1 + s0) == Fr(3, 7) and s1 / s0 == Fr(3, 4)
assert close(float(s1), 0.00260, 5e-6) and close(float(s0), 0.00347, 5e-6) and close(math.log(0.75), -0.288)
print(f"Ex 13.9 multinomial: China {s1} = {float(s1):.5f}, not China {s0} = {float(s0):.5f}, P(China|d) = {s1 / (s1 + s0)}")

# --- naive-bayes, Problem 2 (Exercise 13.7): document prior against token prior
tok_bias = math.log(tot["China"] / tot["Japan"])
assert (tot["China"], tot["Japan"]) == (8, 3) and close(tok_bias, 0.981) and close(lo1 - math.log(3) + tok_bias, 0.681)

# --- naive-bayes, Problem 3: n occurrences of Chinese, one each of Tokyo and Japan
vals = [b + n * w["Chinese"] + w["Tokyo"] + w["Japan"] for n in range(4)]
print("log odds for n = 0..3 occurrences of Chinese:", [round(x, 3) for x in vals])
assert [round(x, 3) for x in vals] == [-1.171, -0.515, 0.142, 0.799]
assert close(-(w["Tokyo"] + w["Japan"] + b) / w["Chinese"], 1.78, 5e-3)
assert close(b, 1.099) and close(w["Chinese"], 0.657) and close(w["Tokyo"], -1.135)

# --- naive-bayes, Problem 4 (Exercise 13.8): scoring by distinct term gives the same sums
for c in CLASSES:
    cond = mult_cond(c, 1)
    by_token = math.log(prior[c]) + sum(math.log(cond[t]) for t in TEST)
    by_type = math.log(prior[c]) + sum(TEST.count(t) * math.log(cond[t]) for t in set(TEST))
    assert close(by_token, by_type, 1e-12) and close(by_token, sums[c], 1e-12)
assert len(TEST) == 5 and len(set(TEST)) == 3 and close(sums["China"], -8.108) and close(sums["Japan"], -8.907)

# --- naive-bayes, Problem 5 (Exercise 13.10): English or not, letters as features
src = {"ozb": (0, Fr(4, 9)), "uzu": (0, Fr(4, 9)), "zoo": (1, Fr(1, 18)), "bun": (1, Fr(1, 18))}
pri = {y: sum(p for yy, p in src.values() if yy == y) for y in (0, 1)}
assert pri == {0: Fr(8, 9), 1: Fr(1, 9)}
def letters(y, pos=None):
    """Letter distribution of class y (all positions pooled, or one position), zero replaced by 0.01."""
    mass = {}
    for word, (yy, p) in src.items():
        if yy == y:
            for ch in (word if pos is None else word[pos]):
                mass[ch] = mass.get(ch, 0) + p
    z = sum(mass.values())
    return {ch: (mass[ch] / z if ch in mass else Fr(1, 100)) for ch in "bnouz"}
E, NE = letters(1), letters(0)
assert E == {"b": Fr(1, 6), "n": Fr(1, 6), "o": Fr(1, 3), "u": Fr(1, 6), "z": Fr(1, 6)}
assert NE == {"b": Fr(1, 6), "n": Fr(1, 100), "o": Fr(1, 6), "u": Fr(1, 3), "z": Fr(1, 3)}
se = pri[1] * E["z"] * E["o"] * E["o"]; sn = pri[0] * NE["z"] * NE["o"] * NE["o"]
assert se == Fr(1, 486) and sn == Fr(8, 972) and sn / se == 4
pe = pri[1] * letters(1, 0)["z"] * letters(1, 1)["o"] * letters(1, 2)["o"]
pn = pri[0] * letters(0, 0)["z"] * letters(0, 1)["o"] * letters(0, 2)["o"]
assert pe == Fr(1, 72) and pn == Fr(8, 9) * Fr(1, 100) ** 3 and pe / pn == 15625
assert close(float(se), 0.00206, 5e-6) and close(float(sn), 0.00823, 5e-6) and close(float(pe), 0.0139, 5e-5)
print(f"Ex 13.10: zoo pooled English {se} vs not {sn} (not English); positional English {pe} vs not {float(pn):.2e} (English)")

# --- bernoulli-naive-bayes: maximum likelihood for one coin, N_ct heads in N_c documents (grid check)
for Nc, Nct in ((3, 3), (3, 1), (3, 0), (1, 1), (433, 227)):
    L = lambda p: Nct * (math.log(p) if Nct else 0) + (Nc - Nct) * (math.log(1 - p) if Nc - Nct else 0)
    grid = [i / 1000 for i in range(1, 1000)]
    best = max(grid, key=L)
    assert abs(best - Nct / Nc) <= 1 / 1000 + 1e-12, (Nc, Nct, best)
# smoothed estimate = posterior mean of a Beta(1,1) prior = Dirichlet with two outcomes
for Nc, Nct in ((3, 3), (3, 1), (3, 0), (1, 1), (1, 0)):
    a = [Nct + 1, Nc - Nct + 1]
    assert close(math.exp(logZ([a[0] + 1, a[1]]) - logZ(a)), (Nct + 1) / (Nc + 2), 1e-12)

# --- bernoulli-naive-bayes: a duplicated feature
w2 = math.log(0.8 / 0.4)
post = lambda lo: 1 / (1 + math.exp(-lo))
assert close(w2, 0.693) and close(post(w2), 0.667)
assert [round(post(k * w2), 3) for k in (2, 3, 10)] == [0.8, 0.889, 0.999]
# over a grid of priors b and copy counts k: the decision with k copies differs from the true one only
# when the prior opposes the evidence (b < 0 here), and it does differ for some such b
flips = [(bb / 10, k) for bb in range(-30, 31) for k in range(2, 11) if (bb / 10 + k * w2 > 0) != (bb / 10 + w2 > 0)]
assert flips and all(bb < 0 for bb, _ in flips) and (-1.0, 2) in flips
assert close(-1 + w2, -0.307) and close(post(-1 + w2), 0.424) and close(-1 + 2 * w2, 0.386) and close(post(-1 + 2 * w2), 0.595)
print("duplicated feature: equal priors 0.667 -> 0.800, 0.889, 0.999; prior -1: truth -0.307 (0.424), two copies 0.386 (0.595)")

# --- bernoulli-naive-bayes, Problem 1 (Exercise 13.9, Bernoulli)
def bern2(y):
    docs = [set(d.split()) for d, yy in TR2 if yy == y]
    p = {w: Fr(sum(w in d for d in docs) + 1, len(docs) + 2) for w in V2}
    s = Fr(1, 2)
    for w in V2:
        s *= p[w] if w in TEST2 else 1 - p[w]
    return p, s
(p1, b1), (p0, b0) = bern2(1), bern2(0)
assert p1 == {"Taiwan": Fr(3, 4), "Sapporo": Fr(1, 4), "Taipei": Fr(1, 2), "Macao": Fr(1, 2), "Shanghai": Fr(1, 2),
              "Japan": Fr(1, 4), "Osaka": Fr(1, 4)}
assert p0 == {"Taiwan": Fr(1, 2), "Sapporo": Fr(3, 4), "Taipei": Fr(1, 4), "Macao": Fr(1, 4), "Shanghai": Fr(1, 4),
              "Japan": Fr(1, 2), "Osaka": Fr(1, 2)}
assert b1 == Fr(27, 4096) and b0 == Fr(81, 4096) and b1 / (b1 + b0) == Fr(1, 4) and b1 / b0 == Fr(1, 3)
assert close(float(b1), 0.00659, 5e-6) and close(float(b0), 0.01978, 5e-6) and close(math.log(1 / 3), -1.099)
assert Fr(2, 3) ** 3 * Fr(3, 2) ** 2 == Fr(2, 3) and Fr(3, 2) * Fr(1, 3) * Fr(2, 3) == Fr(1, 3)
print(f"Ex 13.9 Bernoulli: China {b1}, not China {b0}, P(China|d) = {b1 / (b1 + b0)}")

# --- bernoulli-naive-bayes, Problem 2 (Exercise 13.2): three sentences
import re
S = ["He moved from London, Ontario, to London, England.", "He moved from London, England, to London, Ontario.",
     "He moved from England to London, Ontario."]
bags = [sorted(re.findall(r"[a-z]+", s.lower())) for s in S]
sets = [set(x) for x in bags]
assert sets[0] == sets[1] == sets[2] and len(sets[0]) == 7
assert bags[0] == bags[1] != bags[2] and bags[0].count("london") == 2 and bags[2].count("london") == 1

# --- bernoulli-naive-bayes, Problem 3 (Exercise 13.4) on the running example: Chinese
china_docs = [d.split() for d, y in TRAIN if y == "China"]
china_toks = [t for d in china_docs for t in d]
assert (china_toks.count("Chinese"), len(china_toks), sum("Chinese" in d for d in china_docs), len(china_docs)) == (5, 8, 3, 3)
assert close((china_toks.count("Chinese") + 1) / (len(china_toks) + B), mult_cond("China", 1)["Chinese"], 1e-12)
assert close((sum("Chinese" in d for d in china_docs) + 1) / (len(china_docs) + 2), pc["Chinese"], 1e-12)
assert close(mult_cond("China", 1)["Chinese"], 0.429) and close(pc["Chinese"], 0.8)

# --- bernoulli-naive-bayes, Problem 4: all 64 documents over the six terms
assert close(const, 2.023) and close(wpres["Chinese"], 0.693) and close(wpres["Beijing"], 0.288) and close(wpres["Tokyo"], -2.079)
count = {"China": 0, "Japan": 0}
by_group = {0: [0, 0], 1: [0, 0], 2: [0, 0]}
for r in range(7):
    for doc in itertools.combinations(V, r):
        lo = const + sum(wpres[t] for t in doc)
        # direct evaluation of the two products as a cross-check on the linear form
        sc = {c: prior[c] * math.prod(bern[c]["p"][t] if t in doc else 1 - bern[c]["p"][t] for t in V) for c in CLASSES}
        assert close(lo, math.log(sc["China"] / sc["Japan"]), 1e-9)
        win = "China" if lo > 0 else "Japan"
        count[win] += 1
        by_group[("Tokyo" in doc) + ("Japan" in doc)][win == "Japan"] += 1
print("Bernoulli decisions over all 64 documents:", count, "by number of Tokyo/Japan present:", by_group)
assert count == {"China": 46, "Japan": 18} and by_group == {0: [16, 0], 1: [30, 2], 2: [0, 16]}
assert close(const + wpres["Tokyo"], -0.057) and close(const + 2 * wpres["Tokyo"], -2.136)
assert close(wpres["Chinese"] + 3 * wpres["Beijing"], 1.556)
print("reference pass: all checks passed")
