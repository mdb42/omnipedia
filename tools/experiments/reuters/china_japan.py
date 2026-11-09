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
