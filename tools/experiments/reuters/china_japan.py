"""The China/Japan example of Manning, Raghavan, and Schuetze (2008, sections 13.2-13.3), worked in full.

Every number in the worked examples of the Naive Bayes Classification and Bernoulli pages comes from here:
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


print('\n== Reference pass (Nov 2026; problems and page numbers revised Dec 2026)')
# Every number the Naive Bayes Classification and Bernoulli pages take from this script, and the arithmetic of
# their worked problems. Decimals are compared as the pages print them, rounded from the unrounded values.
import itertools
import random
import re
from fractions import Fraction as Fr


def close(x, y, tol=5e-4):
    return abs(x - y) < tol


def r(x, nd=3):
    """x rounded to nd decimals, as the pages print it."""
    return float(f"{x:.{nd}f}")


def s3(x):
    """x to three significant figures (the pages' form for numbers below 0.01)."""
    return float(f"{x:.3g}")


# ---------- naive-bayes: the example and its estimates ----------
assert B == 6 and 6 ** 5 == 7776 and len(TEST) == 5
assert tot == {"China": 8, "Japan": 3} and T["China"]["Chinese"] == 5 and prior == {"China": 0.75, "Japan": 0.25}
cond0 = {c: mult_cond(c, 0) for c in CLASSES}
assert (cond0["China"]["Chinese"], cond0["China"]["Beijing"], cond0["China"]["Tokyo"]) == (0.625, 0.125, 0)
assert r(cond0["Japan"]["Chinese"]) == 0.333 and cond0["Japan"]["Beijing"] == 0
assert out["mult_a0_China"]["score"] == 0 and s3(out["mult_a0_Japan"]["score"]) == 0.00103
assert close(out["mult_a0_Japan"]["score"], 1 / 972, 1e-15)
# add-one table, exact and as printed
exact1 = {c: {t: Fr(T[c][t] + 1, tot[c] + B) for t in V} for c in CLASSES}
assert [exact1["China"][t] for t in V] == [Fr(6, 14), Fr(2, 14), Fr(2, 14), Fr(2, 14), Fr(1, 14), Fr(1, 14)]
assert [exact1["Japan"][t] for t in V] == [Fr(2, 9), Fr(1, 9), Fr(1, 9), Fr(1, 9), Fr(2, 9), Fr(2, 9)]
assert [r(mult_cond("China", 1)[t]) for t in V] == [0.429, 0.143, 0.143, 0.143, 0.071, 0.071]
assert [r(mult_cond("Japan", 1)[t]) for t in V] == [0.222, 0.111, 0.111, 0.111, 0.222, 0.222]
assert s3(out["mult_a1_China"]["score"]) == 0.000301 and s3(out["mult_a1_Japan"]["score"]) == 0.000135
assert r(post) == 0.690
print(f"add-one scores {out['mult_a1_China']['score']:.3g} and {out['mult_a1_Japan']['score']:.3g}, P(China | d) = {post:.3f}")

# --- maximum likelihood. No distribution beats the relative frequencies (2,000 seeded random distributions for the
# China class, counts 5,1,1,1,0,0).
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


# --- add-one smoothing is the posterior mean under a uniform Dirichlet prior.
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
# smoothing moves more in the small class: Japan's Chinese 0.333 -> 0.222, China's 0.625 -> 0.429
assert (r(cond0["Japan"]["Chinese"]), r(mult_cond("Japan", 1)["Chinese"])) == (0.333, 0.222)
assert (r(cond0["China"]["Chinese"]), r(mult_cond("China", 1)["Chinese"])) == (0.625, 0.429)

# --- how the smoothing constant changes the decision
assert r(log_odds(0.01)) == -8.170 and r(log_odds(0.1)) == -3.450 and r(log_odds(1)) == 0.799
assert r(hi) == 0.573 and r(hi, 2) == 0.57 and log_odds(hi * 0.999) < 0 < log_odds(hi * 1.001)
assert r(math.log(3)) == 1.099 and r(math.log(3), 2) == 1.10 and r(log_odds(10)) == 1.457
# heavy smoothing: every estimate tends to 1/6 and the log odds to log 3, approached from above
assert close(mult_cond("China", 1e9)["Tokyo"], 1 / 6, 1e-6) and close(log_odds(1e9), math.log(3), 1e-6)
assert log_odds(10) > log_odds(1e3) > log_odds(1e6) > math.log(3)

# --- computing in log space
assert n == 81 and math.ulp(0.0) == 4.9e-324
rows = {row["term"]: row for row in logtab}
assert [r(rows["(prior)"][c]) for c in CLASSES] == [-0.288, -1.386]
assert [r(rows["Chinese"][c + "_each"]) for c in CLASSES] == [-0.847, -1.504]
assert [r(rows["Chinese"][c]) for c in CLASSES] == [-2.542, -4.512] and rows["Chinese"]["tf"] == 3
assert [r(rows["Tokyo"][c]) for c in CLASSES] == [r(rows["Japan"][c]) for c in CLASSES] == [-2.639, -1.504]
assert r(sums["China"]) == -8.108 and r(sums["Japan"]) == -8.907
assert r(sums["China"] - sums["Japan"]) == 0.799
assert r(math.log(out["mult_a1_China"]["score"] / out["mult_a1_Japan"]["score"])) == 0.799
# the words alone favor Japan: 2 x 1.135 = 2.270 against 3 x 0.657 = 1.970, a lead of 0.300; the prior adds 1.099
assert r(-w["Tokyo"]) == r(-w["Japan"]) == 1.135 and r(-(w["Tokyo"] + w["Japan"])) == 2.270
assert r(w["Chinese"]) == 0.657 and r(3 * w["Chinese"]) == 1.970
assert r(-(w["Tokyo"] + w["Japan"]) - 3 * w["Chinese"]) == 0.300 and r(b) == 1.099

# --- the linear form: weights table
assert [r(w[t]) for t in V] == [0.657, 0.251, 0.251, 0.251, -1.135, -1.135]
assert close(b + sum(TEST.count(t) * w[t] for t in V), log_odds(1), 1e-12)
assert all(close(w[t], math.log(exact1["China"][t] / exact1["Japan"][t]), 1e-12) for t in V)

# --- a test token outside the vocabulary: dropped, the log odds stay 0.799; given the zero-count probability, they
# shift by log(9/14) per such token
oov_doc = TEST + ["Osaka"]
assert r(b + sum(w[t] for t in oov_doc if t in V)) == 0.799
lo1 = log_odds(1)
shift = math.log((1 / 14) / (1 / 9))
print(f"OOV token given the zero-count probability: shift {shift:.3f}; one such token {lo1 + shift:.3f}, two {lo1 + 2 * shift:.3f}")
assert r(shift) == -0.442 and r(lo1 + shift) == 0.357 and r(lo1 + 2 * shift) == -0.085

# --- naive-bayes, Problem 1 (adapted from Exercise 13.9, multinomial parts)
TR1 = [("Taipei Taiwan", 1), ("Taiwan Macao", 1), ("Shanghai Shanghai", 1),
       ("Sapporo Osaka Osaka Taiwan", 0), ("Japan Sapporo", 0)]
TEST1 = "Taiwan Taiwan Sapporo".split()
V1 = sorted({x for d, _ in TR1 for x in d.split()})
assert len(V1) == 7
pri1 = {y: Fr(sum(yy == y for _, yy in TR1), len(TR1)) for y in (1, 0)}
assert pri1 == {1: Fr(3, 5), 0: Fr(2, 5)}


def mult1(y):
    toks = [x for d, yy in TR1 if yy == y for x in d.split()]
    assert len(toks) == 6 and len(toks) + len(V1) == 13
    cond = {x: Fr(toks.count(x) + 1, len(toks) + len(V1)) for x in V1}
    s = pri1[y]
    for x in TEST1:
        s *= cond[x]
    return cond, s


(m1, ms1), (m0, ms0) = mult1(1), mult1(0)
assert (m1["Taiwan"], m1["Sapporo"], m0["Taiwan"], m0["Sapporo"]) == (Fr(3, 13), Fr(1, 13), Fr(2, 13), Fr(3, 13))
assert ms1 == Fr(27, 10985) and ms0 == Fr(24, 10985) and s3(float(ms1)) == 0.00246 and s3(float(ms0)) == 0.00218
assert ms1 / (ms1 + ms0) == Fr(9, 17) and r(9 / 17) == 0.529 and ms1 / ms0 == Fr(9, 8) and r(math.log(9 / 8)) == 0.118
words1 = (m1["Taiwan"] / m0["Taiwan"]) ** 2 * (m1["Sapporo"] / m0["Sapporo"])
assert m1["Taiwan"] / m0["Taiwan"] == Fr(3, 2) and m1["Sapporo"] / m0["Sapporo"] == Fr(1, 3) and words1 == Fr(3, 4)
assert r(math.log(3 / 4)) == -0.288 and pri1[1] / pri1[0] == Fr(3, 2) and r(math.log(3 / 2)) == 0.405
assert words1 * Fr(3, 2) == Fr(9, 8) and words1 < 1      # with equal priors the document goes to the complement
print(f"Problem 1 multinomial: c {ms1} = {float(ms1):.3g}, not c {ms0} = {float(ms0):.3g}, P(c | d) = {ms1 / (ms1 + ms0)}")

# --- naive-bayes, Problem 2 (Exercise 13.7): document prior against token prior
tok_bias = math.log(tot["China"] / tot["Japan"])
assert sum(tot.values()) == 11 and (tot["China"], tot["Japan"]) == (8, 3)
assert r(math.log(3)) == 1.099 and r(tok_bias) == 0.981 and r(lo1 - math.log(3) + tok_bias) == 0.681

# --- naive-bayes, Problem 3: n occurrences of Chinese, one each of Tokyo and Japan
vals = [b + k * w["Chinese"] + w["Tokyo"] + w["Japan"] for k in range(4)]
print("log odds for n = 0..3 occurrences of Chinese:", [round(x, 3) for x in vals])
assert [r(x) for x in vals] == [-1.171, -0.515, 0.142, 0.799]
assert r(-(w["Tokyo"] + w["Japan"] + b)) == 1.171 and r(-(w["Tokyo"] + w["Japan"] + b) / w["Chinese"], 2) == 1.78
assert r(b) == 1.099 and r(w["Chinese"]) == 0.657 and r(w["Tokyo"]) == -1.135

# --- naive-bayes, Problem 4 (Exercise 13.8): scoring by distinct term gives the same sums
for c in CLASSES:
    cond = mult_cond(c, 1)
    by_token = math.log(prior[c]) + sum(math.log(cond[t]) for t in TEST)
    by_type = math.log(prior[c]) + sum(TEST.count(t) * math.log(cond[t]) for t in set(TEST))
    assert close(by_token, by_type, 1e-12) and close(by_token, sums[c], 1e-12)
assert len(TEST) == 5 and len(set(TEST)) == 3 and 2 * 5 == 10 and 2 * 3 == 6
assert r(sums["China"]) == -8.108 and r(sums["Japan"]) == -8.907

# --- naive-bayes, Problem 5 (adapted from Exercise 13.10): English or not, letters as features
src = {"xfo": (0, Fr(2, 5)), "ucx": (0, Fr(2, 5)), "fox": (1, Fr(1, 10)), "cub": (1, Fr(1, 10))}
pri5 = {y: sum(p for yy, p in src.values() if yy == y) for y in (0, 1)}
assert pri5 == {0: Fr(4, 5), 1: Fr(1, 5)}


def letters(y, pos=None, zero=Fr(1, 100)):
    """Letter distribution of class y (all positions pooled, or one position); a zero becomes `zero`."""
    mass = {}
    for word, (yy, p) in src.items():
        if yy == y:
            for ch in (word if pos is None else word[pos]):
                mass[ch] = mass.get(ch, 0) + p
    z = sum(mass.values())
    return {ch: (mass[ch] / z if ch in mass else zero) for ch in "bcfoux"}


E, NE = letters(1), letters(0)
assert E == {ch: Fr(1, 6) for ch in "bcfoux"}
assert NE == {"b": Fr(1, 100), "c": Fr(1, 6), "f": Fr(1, 6), "o": Fr(1, 6), "u": Fr(1, 6), "x": Fr(1, 3)}
se = pri5[1] * E["f"] * E["o"] * E["x"]; sn = pri5[0] * NE["f"] * NE["o"] * NE["x"]
assert se == Fr(1, 1080) and sn == Fr(1, 135) and sn / se == 8
assert s3(float(se)) == 0.000926 and s3(float(sn)) == 0.00741


def positional(y, zero=Fr(1, 100)):
    return pri5[y] * letters(y, 0, zero)["f"] * letters(y, 1, zero)["o"] * letters(y, 2, zero)["x"]


pe, pn = positional(1), positional(0)
assert letters(1, 0)["f"] == letters(1, 1)["o"] == letters(1, 2)["x"] == Fr(1, 2) and letters(0, 2)["x"] == Fr(1, 2)
assert pe == Fr(1, 40) and r(float(pe)) == 0.025 and pn == Fr(4, 5) * Fr(1, 100) ** 2 * Fr(1, 2) == Fr(1, 25000)
assert float(pn) == 4e-5 and pe / pn == 625
assert positional(1, Fr(1, 1000)) / positional(0, Fr(1, 1000)) == 62500
print(f"Problem 5: fox pooled English {se} vs not {sn} (not English, factor 8); positional English {pe} vs not {pn} (English, factor {pe / pn})")

# ---------- bernoulli-naive-bayes ----------
# maximum likelihood for one coin, N_ct heads in N_c documents (grid of 999 values of p, five pairs of counts)
pairs = ((3, 3), (3, 1), (3, 0), (1, 1), (433, 227))
grid = [i / 1000 for i in range(1, 1000)]
assert len(grid) == 999 and len(pairs) == 5
for Nc, Nct in pairs:
    L = lambda p: Nct * (math.log(p) if Nct else 0) + (Nc - Nct) * (math.log(1 - p) if Nc - Nct else 0)
    best = max(grid, key=L)
    assert abs(best - Nct / Nc) <= 1 / 1000 + 1e-12, (Nc, Nct, best)
# smoothed estimate = posterior mean of a Beta(1,1) prior = Dirichlet with two outcomes
for Nc, Nct in ((3, 3), (3, 1), (3, 0), (1, 1), (1, 0)):
    a = [Nct + 1, Nc - Nct + 1]
    assert close(math.exp(logZ([a[0] + 1, a[1]]) - logZ(a)), (Nct + 1) / (Nc + 2), 1e-12)

# the China/Japan table: document counts and estimates, exact
docsets = {c: [set(d) for d in docs_of(c)] for c in CLASSES}
pex = {c: {t: Fr(sum(t in d for d in docsets[c]) + 1, len(docsets[c]) + 2) for t in V} for c in CLASSES}
assert bern["China"]["Nct"]["Chinese"] == 3 and T["China"]["Chinese"] == 5 and len(docsets["China"]) == 3
assert [pex["China"][t] for t in V] == [Fr(4, 5), Fr(2, 5), Fr(2, 5), Fr(2, 5), Fr(1, 5), Fr(1, 5)]
assert [pex["Japan"][t] for t in V] == [Fr(2, 3), Fr(1, 3), Fr(1, 3), Fr(1, 3), Fr(2, 3), Fr(2, 3)]
assert r(bern["China"]["score"]) == 0.005 and r(bern["Japan"]["score"]) == 0.022
assert r(bern["China"]["score"], 6) == 0.005184 and r(bern["Japan"]["score"], 6) == 0.021948
# the log table, one row per coin
lt_ = {c: bern[c]["log"] for c in CLASSES}
assert [r(math.log(prior[c])) for c in CLASSES] == [-0.288, -1.386] and r(math.log(3)) == 1.099
assert [r(lt_[c]["Chinese"]) for c in CLASSES] == [-0.223, -0.405] and r(lt_["China"]["Chinese"] - lt_["Japan"]["Chinese"]) == 0.182
assert [r(lt_[c]["Tokyo"]) for c in CLASSES] == [r(lt_[c]["Japan"]) for c in CLASSES] == [-1.609, -0.405]
assert r(lt_["China"]["Tokyo"] - lt_["Japan"]["Tokyo"]) == -1.204
assert [r(lt_[c]["Beijing"]) for c in CLASSES] == [-0.511, -0.405] and r(lt_["China"]["Beijing"] - lt_["Japan"]["Beijing"]) == -0.105
assert r(math.log(bern["China"]["score"])) == -5.262 and r(math.log(bern["Japan"]["score"])) == -3.819
assert r(lo_b) == -1.443 and r(post_b) == 0.191 and r(post) == 0.690
# Chinese x3 in the multinomial model against one presence in the Bernoulli model
assert cc["Chinese"] / cj["Chinese"] == (6 / 14) / (2 / 9) and Fr(6, 14) / Fr(2, 9) == Fr(27, 14)
assert r((27 / 14) ** 3, 1) == 7.2 and r((cc["Chinese"] / cj["Chinese"]) ** 3) == 7.173
assert pex["China"]["Chinese"] / pex["Japan"]["Chinese"] == Fr(6, 5) and r(math.log(1.2)) == 0.182
# absences: leaving them out still gives Japan
assert r(bern["China"]["score_present_only"]) == 0.024 and r(bern["Japan"]["score_present_only"]) == 0.074
assert bern["China"]["score_present_only"] < bern["Japan"]["score_present_only"]
# the linear form: constant and presence weights
absent_w = {t: math.log((1 - pc[t]) / (1 - pj[t])) for t in V}
assert [r(absent_w[t]) for t in V] == [-0.511, -0.105, -0.105, -0.105, 0.875, 0.875]
assert r(const) == 2.023 and [r(wpres[t]) for t in V] == [0.693, 0.288, 0.288, 0.288, -2.079, -2.079]
assert r(const + wpres["Chinese"] + wpres["Tokyo"] + wpres["Japan"]) == -1.443
assert close(const + sum(wpres[t] for t in present), lo_b, 1e-12)

# --- a duplicated feature
w2 = math.log(0.8 / 0.4)
post_ = lambda lo: 1 / (1 + math.exp(-lo))
assert r(w2) == 0.693 and r(post_(w2)) == 0.667
assert [r(post_(k * w2)) for k in (2, 3, 10)] == [0.800, 0.889, 0.999]
assert all(close(post_(k * w2), 2 ** k / (2 ** k + 1), 1e-12) for k in range(1, 11))
# over a grid of priors b from -3 to 3 in steps of 0.1 and copy counts 2 to 10: the decision with k copies differs
# from the true one only when the prior opposes the evidence (b < 0 here), and it does differ for some such b
bgrid = [bb / 10 for bb in range(-30, 31)]
assert len(bgrid) == 61 and bgrid[0] == -3 and bgrid[-1] == 3
flips = [(bb, k) for bb in bgrid for k in range(2, 11) if (bb + k * w2 > 0) != (bb + w2 > 0)]
assert flips and all(bb < 0 for bb, _ in flips) and (-1.0, 2) in flips
# the band: a flip happens exactly when |w| < |b| < k|w|
assert all(((bb + k * w2 > 0) != (bb + w2 > 0)) == (bb < 0 and w2 < -bb < k * w2) for bb in bgrid for k in range(2, 11))
assert r(-1 + w2) == -0.307 and r(post_(-1 + w2)) == 0.424 and r(-1 + 2 * w2) == 0.386 and r(post_(-1 + 2 * w2)) == 0.595
assert r(2 * w2) == 1.386
print("duplicated feature: equal priors 0.667 -> 0.800, 0.889, 0.999; prior -1: truth -0.307 (0.424), two copies 0.386 (0.595)")

# --- bernoulli-naive-bayes, Problem 1 (adapted from Exercise 13.9, Bernoulli parts), on the data of naive-bayes
# Problem 1


def bern1(y):
    docs = [set(d.split()) for d, yy in TR1 if yy == y]
    p = {x: Fr(sum(x in d for d in docs) + 1, len(docs) + 2) for x in V1}
    s = pri1[y]
    for x in V1:
        s *= p[x] if x in TEST1 else 1 - p[x]
    return p, s


(p1, b1), (p0, b0) = bern1(1), bern1(0)
assert p1 == {"Taiwan": Fr(3, 5), "Sapporo": Fr(1, 5), "Taipei": Fr(2, 5), "Macao": Fr(2, 5), "Shanghai": Fr(2, 5),
              "Osaka": Fr(1, 5), "Japan": Fr(1, 5)}
assert p0 == {"Taiwan": Fr(1, 2), "Sapporo": Fr(3, 4), "Taipei": Fr(1, 4), "Macao": Fr(1, 4), "Shanghai": Fr(1, 4),
              "Osaka": Fr(1, 2), "Japan": Fr(1, 2)}
assert b1 == Fr(3888, 390625) and b0 == Fr(81, 5120) and s3(float(b1)) == 0.00995 and s3(float(b0)) == 0.0158
odds1 = b1 / b0
assert odds1 == Fr(49152, 78125) and r(float(odds1)) == 0.629 and odds1 < 1
assert b1 / (b1 + b0) == Fr(49152, 127277) and r(float(b1 / (b1 + b0))) == 0.386
# factor by factor
f_prior, f_taiwan, f_sapporo = pri1[1] / pri1[0], p1["Taiwan"] / p0["Taiwan"], p1["Sapporo"] / p0["Sapporo"]
assert (f_prior, f_taiwan, f_sapporo) == (Fr(3, 2), Fr(6, 5), Fr(4, 15)) and f_prior * f_taiwan * f_sapporo == Fr(12, 25)
f_abs = {x: (1 - p1[x]) / (1 - p0[x]) for x in V1 if x not in TEST1}
assert f_abs == {"Taipei": Fr(4, 5), "Macao": Fr(4, 5), "Shanghai": Fr(4, 5), "Osaka": Fr(8, 5), "Japan": Fr(8, 5)}
absences = math.prod(f_abs.values())
assert absences == Fr(4096, 3125) and r(float(absences)) == 1.311 and Fr(12, 25) * absences == odds1
assert Fr(12, 25) / (1 + Fr(12, 25)) == Fr(12, 37) and r(12 / 37) == 0.324
# the two models disagree: multinomial c (9/8), Bernoulli c-bar; without the second Taiwan the multinomial odds are 3/4
assert ms1 / ms0 == Fr(9, 8) > 1 > odds1 and Fr(3, 2) * Fr(3, 2) * Fr(1, 3) == Fr(3, 4)
assert Fr(3, 2) * Fr(3, 2) ** 2 * Fr(1, 3) == Fr(9, 8) and f_sapporo < Fr(1, 3)
print(f"Problem 1 Bernoulli: c {b1} = {float(b1):.3g}, not c {b0} = {float(b0):.3g}, P(c | d) = {b1 / (b1 + b0)} = {float(b1 / (b1 + b0)):.3f}")

# --- bernoulli-naive-bayes, Problem 2 (adapted from Exercise 13.2): four sentences
S4 = ["Paris, Texas, is smaller than Paris, France.", "Paris, France, is smaller than Paris, Texas.",
      "Paris, France, is smaller than Texas.", "Texas is smaller than France."]
bags = [sorted(re.findall(r"[a-z]+", s.lower())) for s in S4]
sets = [set(x) for x in bags]
assert sets[0] == sets[1] == sets[2] == {"paris", "texas", "is", "smaller", "than", "france"} and len(sets[0]) == 6
assert sets[3] == sets[0] - {"paris"}
assert bags[0] == bags[1] and len({tuple(x) for x in bags}) == 3 and [x.count("paris") for x in bags] == [2, 2, 1, 0]
assert all(x.count(t) == 1 for x in bags[:3] for t in sets[0] - {"paris"})

# --- bernoulli-naive-bayes, Problem 3 (adapted from Exercise 13.4) on the running example: Chinese
china_docs = [d.split() for d, y in TRAIN if y == "China"]
china_toks = [t for d in china_docs for t in d]
assert (china_toks.count("Chinese"), len(china_toks), sum("Chinese" in d for d in china_docs), len(china_docs)) == (5, 8, 3, 3)
assert Fr(5 + 1, 8 + 6) == Fr(6, 14) == exact1["China"]["Chinese"] and Fr(3 + 1, 3 + 2) == Fr(4, 5) == pex["China"]["Chinese"]
assert r(mult_cond("China", 1)["Chinese"]) == 0.429 and pc["Chinese"] == 0.8

# --- bernoulli-naive-bayes, Problem 4: all 64 documents over the six terms
count = {"China": 0, "Japan": 0}
by_group = {0: [0, 0], 1: [0, 0], 2: [0, 0]}
ndocs = 0
for k in range(7):
    for doc in itertools.combinations(V, k):
        ndocs += 1
        lo = const + sum(wpres[t] for t in doc)
        # direct evaluation of the two products as a cross-check on the linear form
        sc = {c: prior[c] * math.prod(bern[c]["p"][t] if t in doc else 1 - bern[c]["p"][t] for t in V) for c in CLASSES}
        assert close(lo, math.log(sc["China"] / sc["Japan"]), 1e-9)
        win = "China" if lo > 0 else "Japan"
        count[win] += 1
        by_group[("Tokyo" in doc) + ("Japan" in doc)][win == "Japan"] += 1
print("Bernoulli decisions over all 64 documents:", count, "by number of Tokyo/Japan present:", by_group)
assert ndocs == 2 ** 6 == 64 and count == {"China": 46, "Japan": 18} and by_group == {0: [16, 0], 1: [30, 2], 2: [0, 16]}
assert 2 * 15 == 30 and 16 + 30 == 46
assert r(const + wpres["Tokyo"]) == -0.057 and r(-2 * wpres["Tokyo"]) == 4.159 and r(const + 2 * wpres["Tokyo"]) == -2.136
assert r(wpres["Chinese"] + 3 * wpres["Beijing"]) == 1.556 and wpres["Beijing"] > -(const + wpres["Tokyo"])
assert const + 2 * wpres["Tokyo"] + wpres["Chinese"] + 3 * wpres["Beijing"] < 0
print("reference pass: all checks passed")
