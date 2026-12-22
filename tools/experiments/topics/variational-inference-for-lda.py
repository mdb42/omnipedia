"""Variational inference for LDA on the five-term example (Variational Inference for LDA article).

The expected logarithm of a Dirichlet, the evidence lower bound and its two coordinate updates
(Blei, Ng, and Jordan 2003, section 5 and appendix A.3), the trace on d3, variational EM on the six
documents against the exact evidence, and the article's two worked problems. These checks were
written in lda_gibbs_toy.py for the reference pass (Nov 2026) and moved here unchanged when the
article was split from Latent Dirichlet Allocation. Requires numpy and scipy.
Run: python variational-inference-for-lda.py
"""
import itertools
import math
import numpy as np
from scipy.special import gammaln, digamma
from scipy.integrate import quad
from lda_gibbs_toy import TERMS, DOCS, K, V, ALPHA

f3 = lambda v: f"{v:.3f}"
f4 = lambda v: f"{v:.4f}"
lB = lambda a: float(gammaln(a).sum() - gammaln(np.sum(a)))          # log B(a)

print('\n== Reference pass (Nov 2026)')
print("-- the expectation of log theta under a Dirichlet")
a2 = np.array([2.1, 1.1])
i2 = quad(lambda t: t ** (a2[0] - 1) * (1 - t) ** (a2[1] - 1), 0, 1)[0]
assert abs(i2 - math.exp(lB(a2))) < 1e-9
a3 = np.array([1.5, 2.0, 2.5])

# E[log theta_k] = digamma(a_k) - digamma(sum a): by quadrature (K = 2), by sampling (K = 3), and as d log B / d a_k
for k in range(2):
    num = quad(lambda t: math.log(t if k == 0 else 1 - t) * t ** (a2[0] - 1) * (1 - t) ** (a2[1] - 1), 0, 1)[0]
    assert abs(num / i2 - (digamma(a2[k]) - digamma(a2.sum()))) < 1e-8
    h = 1e-6; ah = a2.copy(); ah[k] += h; al = a2.copy(); al[k] -= h
    assert abs((lB(ah) - lB(al)) / (2 * h) - (digamma(a2[k]) - digamma(a2.sum()))) < 1e-6
smp = np.random.default_rng(2026).dirichlet(a3, size=400000)
assert np.abs(np.log(smp).mean(0) - (digamma(a3) - digamma(a3.sum()))).max() < 5e-3
elog2 = digamma(a2) - digamma(a2.sum())
print("Dirichlet(2.1, 1.1): mean", np.round(a2 / a2.sum(), 4), " E[log theta]", np.round(elog2, 4), " exp of it", np.round(np.exp(elog2), 4))

print("-- variational inference (Blei, Ng, and Jordan 2003, section 5 and appendix A.3), topics fixed")
docs_i = [[TERMS.index(w) for w in doc] for doc in DOCS]
alpha_v = np.full(K, ALPHA)
topics0 = np.array([[0.30, 0.20, 0.20, 0.15, 0.15], [0.15, 0.15, 0.20, 0.30, 0.20]])   # the start of the pLSA trace

def evidence(doc, topics):
    """Exact log p(w | alpha, topics) and the exact posterior mean of theta, by summing over all K^n assignments."""
    tot, mean = 0.0, np.zeros(K)
    for z in itertools.product(range(K), repeat=len(doc)):
        n = np.bincount(z, minlength=K)
        p = math.exp(lB(n + alpha_v) - lB(alpha_v)) * np.prod([topics[k, w] for k, w in zip(z, doc)])
        tot += p; mean += p * (n + alpha_v) / (n + alpha_v).sum()
    return math.log(tot), mean / tot

def elbo(doc, topics, gam, vphi):
    """The five terms of the bound (Blei, Ng, and Jordan 2003, eq. 15)."""
    e = digamma(gam) - digamma(gam.sum())
    t1 = gammaln(alpha_v.sum()) - gammaln(alpha_v).sum() + ((alpha_v - 1) * e).sum()
    t2 = (vphi * e).sum()
    bw = topics[:, doc].T
    t3 = np.where(vphi > 0, vphi * np.log(np.where(bw > 0, bw, 1e-300)), 0).sum()
    t4 = -(gammaln(gam.sum()) - gammaln(gam).sum() + ((gam - 1) * e).sum())
    t5 = -np.where(vphi > 0, vphi * np.log(np.where(vphi > 0, vphi, 1)), 0).sum()
    return float(t1 + t2 + t3 + t4 + t5)

def phi_update(doc, topics, gam):
    v = topics[:, doc].T * np.exp(digamma(gam))
    return v / v.sum(1, keepdims=True)

def e_step(doc, topics, iters=500, show=0):
    n = len(doc)
    vphi = np.full((n, K), 1 / K); gam = alpha_v + n / K
    hist = [elbo(doc, topics, gam, vphi)]
    for it in range(iters):
        vphi = phi_update(doc, topics, gam); hist.append(elbo(doc, topics, gam, vphi))
        gam = alpha_v + vphi.sum(0); hist.append(elbo(doc, topics, gam, vphi))
        if it < show:
            print(f"   round {it + 1}: phi {np.round(vphi[0], 4)}  gamma {np.round(gam, 4)}  bound after phi {hist[-2]:.4f}, after gamma {hist[-1]:.4f}")
    return gam, vphi, hist

# the bound is below the exact log evidence for arbitrary gamma and phi, and each update is the maximum of its block
rv = np.random.default_rng(5)
for doc in docs_i:
    lp = evidence(doc, topics0)[0]
    for trial in range(300):
        gam = rv.uniform(0.05, 4, size=K); vphi = rv.dirichlet(np.ones(K), size=len(doc))
        base = elbo(doc, topics0, gam, vphi)
        assert base <= lp + 1e-12
        best_phi = phi_update(doc, topics0, gam)
        assert elbo(doc, topics0, gam, best_phi) >= base - 1e-12
        for t2 in range(5):
            assert elbo(doc, topics0, gam, rv.dirichlet(np.ones(K), size=len(doc))) <= elbo(doc, topics0, gam, best_phi) + 1e-12
        best_gam = alpha_v + vphi.sum(0)
        assert elbo(doc, topics0, best_gam, vphi) >= base - 1e-12
        # as a function of gamma the bound is a constant minus KL(Dirichlet(gamma) || Dirichlet(alpha + sum phi))
        e = digamma(gam) - digamma(gam.sum())
        kl = (-lB(gam) + ((gam - 1) * e).sum()) - (-lB(best_gam) + ((best_gam - 1) * e).sum())
        assert kl >= -1e-12 and abs((elbo(doc, topics0, best_gam, vphi) - base) - kl) < 1e-9
print("bound <= exact log evidence, and each update maximizes its block, for 300 random (gamma, phi) per document")

# the trace on d3 = 'ship'
print("d3 = 'ship', alpha 0.1, start phi = (0.5, 0.5), gamma = (0.6, 0.6):")
g3, p3, h3 = e_step(docs_i[2], topics0, show=4)
lp3, mean3 = evidence(docs_i[2], topics0)
print(f"   bound at start {h3[0]:.4f}, at convergence {h3[-1]:.4f}; exact log evidence {lp3:.4f} = log 0.225; gap {lp3 - h3[-1]:.4f}")
print(f"   gamma {np.round(g3, 4)}, variational mean {np.round(g3 / g3.sum(), 4)}, exact posterior mean {np.round(mean3, 4)}")
assert all(b >= a - 1e-12 for a, b in zip(h3, h3[1:]))
assert abs(lp3 - math.log(0.225)) < 1e-12 and f3(lp3) == "-1.492"
assert [f3(v) for v in (h3[0], h3[1], h3[2], h3[3], h3[4], h3[-1])] == ["-2.957", "-2.898", "-2.794", "-2.640", "-2.384", "-1.897"]
assert [f3(v) for v in h3[5:9]] == ["-2.156", "-1.931", "-1.900", "-1.897"]
_g, _p = alpha_v + 1 / K, np.full((1, K), 1 / K); rounds = []
for _ in range(4):
    _p = phi_update(docs_i[2], topics0, _g); _g = alpha_v + _p.sum(0); rounds.append((_p[0].copy(), _g.copy()))
assert [[f3(v) for v in r[0]] for r in rounds] == [["0.667", "0.333"], ["0.879", "0.121"], ["0.992", "0.008"], ["1.000", "0.000"]]
assert [[f3(v) for v in r[1]] for r in rounds] == [["0.767", "0.433"], ["0.979", "0.221"], ["1.092", "0.108"], ["1.100", "0.100"]]
assert [f3(v) for v in g3] == ["1.100", "0.100"] and [f3(v) for v in g3 / g3.sum()] == ["0.917", "0.083"]
assert [f3(v) for v in mean3] == ["0.639", "0.361"]
assert abs(h3[-1] - math.log(0.15)) < 1e-4 and f3(math.log(0.15)) == "-1.897" and f3(math.log(1.5)) == "0.405"
assert f3(lp3 - h3[-1]) == "0.405"
# the first two rounds by hand: digamma values
print("   digamma(0.6) =", f4(digamma(0.6)), " digamma(0.7667) =", f4(digamma(0.1 + 2 / 3)), " digamma(0.4333) =", f4(digamma(0.1 + 1 / 3)),
      " exp of the last two:", f4(math.exp(digamma(0.1 + 2 / 3))), f4(math.exp(digamma(0.1 + 1 / 3))))
e1, e2 = math.exp(digamma(0.1 + 2 / 3)), math.exp(digamma(0.1 + 1 / 3))
assert f4(e1) == "0.3520" and f4(e2) == "0.0968" and f4(0.30 * 0.3520) == "0.1056" and f4(0.15 * 0.0968) == "0.0145"
assert f3(0.30 * e1 / (0.30 * e1 + 0.15 * e2)) == "0.879"
# the exact posterior mean of theta for d3 by hand
assert abs(mean3[0] - ((2 / 3) * (1.1 / 1.2) + (1 / 3) * (0.1 / 1.2))) < 1e-12

# variational EM on the six documents: E-step to convergence for each document, then the M-step for the topics
topics = topics0.copy(); table = []
for em in range(40):
    counts = np.zeros((K, V)); total = 0.0; gams = []
    for doc in docs_i:
        gam, vphi, hist = e_step(doc, topics)
        assert all(b >= a - 1e-10 for a, b in zip(hist, hist[1:]))
        total += hist[-1]; gams.append(gam)
        for nn, w in enumerate(doc): counts[:, w] += vphi[nn]
    exact = sum(evidence(doc, topics)[0] for doc in docs_i)
    table.append((total, exact))
    assert total <= exact + 1e-10
    topics = counts / counts.sum(1, keepdims=True)
print("variational EM, bound and exact log evidence at the start of each round:")
for r in range(4):
    print(f"   round {r}: bound {table[r][0]:.4f}  exact {table[r][1]:.4f}")
print(f"   round 39: bound {table[-1][0]:.4f}  exact {table[-1][1]:.4f}")
print("   final topics:\n", np.round(topics, 4), "\n   gamma:\n", np.round(np.array(gams), 3))
assert all(b[0] >= a[0] - 1e-9 for a, b in zip(table, table[1:]))            # the bound never decreases
assert [f3(t[0]) for t in table[:3]] == ["-20.295", "-16.228", "-15.217"] and f3(table[-1][0]) == "-15.217"
assert [f3(t[1]) for t in table[:3]] == ["-15.964", "-15.329", "-14.766"] and f3(table[-1][1]) == "-14.766"
assert np.allclose(topics, [[1 / 3, 1 / 6, 1 / 3, 1 / 6, 0], [0, 0, 0, 0.5, 0.5]], atol=1e-4)
assert np.allclose(np.array(gams), [[3.1, 0.1], [2.1, 0.1], [1.1, 0.1], [0.1, 2.1], [0.1, 1.1], [0.1, 1.1]], atol=1e-3)
assert f3(math.exp(-table[-1][1] / 10)) == "4.378" and f3(math.exp(-table[-1][0] / 10)) == "4.580"
print(f"   perplexity of the ten words: exact {math.exp(-table[-1][1] / 10):.3f}, from the bound {math.exp(-table[-1][0] / 10):.3f}")
# the same quantities at pLSA's best topics, the sea/travel split: every assignment is forced, so the bound is exact
split_topics = np.array([[0.4, 0.2, 0.4, 0, 0], [0, 0, 0, 0.6, 0.4]])
sb = sum(e_step(doc, split_topics)[2][-1] for doc in docs_i)
se = sum(evidence(doc, split_topics)[0] for doc in docs_i)
print(f"   at the sea/travel topics of pLSA: bound {sb:.4f}, exact log evidence {se:.4f}")
assert abs(sb - se) < 1e-6 and f3(se) == "-16.151" and se < table[-1][1]
assert f"{math.exp(digamma(0.1)):.5f}" == "0.00003" and f4(digamma(0.1)) == "-10.4238"

print("-- Worked problems")
# Problem 1: Dirichlet(2.1, 1.1)
assert [f3(v) for v in a2 / a2.sum()] == ["0.656", "0.344"]
print("digamma(2.1), digamma(1.1), digamma(3.2):", f4(digamma(2.1)), f4(digamma(1.1)), f4(digamma(3.2)))
assert [f4(digamma(v)) for v in (2.1, 1.1, 3.2)] == ["0.4853", "-0.4238", "0.9988"]
print("exp E[log theta]:", np.round(np.exp(elog2), 4), " sum", f4(np.exp(elog2).sum()), " normalized", np.round(np.exp(elog2) / np.exp(elog2).sum(), 4))
assert [f4(v) for v in elog2] == ["-0.5135", "-1.4226"] and [f3(v) for v in np.exp(elog2)] == ["0.598", "0.241"]
assert f3(np.exp(elog2).sum()) in ("0.839", "0.840") and f"{np.exp(elog2)[0] / np.exp(elog2).sum():.3f}" == "0.713"
# Problem 2 uses the d3 trace above: exact 0.225, bound log 0.15, gap log 1.5
joint_k = np.array([math.exp(lB(alpha_v + np.eye(K)[k]) - lB(alpha_v)) * topics0[k, docs_i[2][0]] for k in range(K)])
assert np.allclose(joint_k, [0.150, 0.075]) and abs(math.log(joint_k.sum()) - lp3) < 1e-12
assert np.allclose(joint_k / joint_k.sum(), [2 / 3, 1 / 3])
# how close the converged bound is to log 0.15, and the gap to log 1.5
print(f"converged phi for topic 2: {p3[0, 1]:.1e}; bound - log 0.15 = {h3[-1] - math.log(0.15):.1e}; gap {lp3 - h3[-1]:.5f}; log 1.5 = {math.log(1.5):.5f}")
assert 1.5e-5 < p3[0, 1] < 3e-5 and f"{h3[-1] - math.log(0.15):.1e}" == "2.3e-05"
assert f"{lp3 - h3[-1]:.5f}" == "0.40544" and f"{math.log(1.5):.5f}" == "0.40547"
# Fix round (Dec 2026): asserts for numbers the page states that were not yet asserted; nothing printed
def run_from(doc, tpc, g0, iters=500):
    gam = np.array(g0, dtype=float)
    for _ in range(iters):
        vphi = phi_update(doc, tpc, gam); gam = alpha_v + vphi.sum(0)
    return gam, vphi, elbo(doc, tpc, gam, vphi)
# the second stopping point on d3: from gamma = (0.3, 0.9) the topic-2 branch, at log 0.075; (0.45, 0.75) and (0.6, 0.6) reach topic 1
g2, v2, b2 = run_from(docs_i[2], topics0, [0.3, 0.9])
assert f"{b2:.6f}" == "-2.590176" and f3(b2) == "-2.590" == f3(math.log(0.075))
assert v2[0, 1] > 0.9999 and [f4(v) for v in g2] == ["0.1001", "1.0999"]
for g0 in ([0.45, 0.75], [0.6, 0.6]):
    _g, _v, _b = run_from(docs_i[2], topics0, g0)
    assert _v[0, 0] > 0.9999 and f3(_b) == "-1.897"
# a grid of phi_1, each with its best gamma: two local maxima, near 0 (topic 2) and near 1 (topic 1, the larger)
grid = []
for p1 in np.linspace(0, 1, 20001):
    _v = np.array([[p1, 1 - p1]]); grid.append(elbo(docs_i[2], topics0, alpha_v + _v.sum(0), _v))
grid = np.array(grid)
locmax = [i for i in range(1, len(grid) - 1) if grid[i] >= grid[i - 1] and grid[i] >= grid[i + 1]]
assert len(locmax) == 2 and locmax[0] < 100 and locmax[1] > 19900 and grid[locmax[1]] > grid[locmax[0]]
assert f3(math.log(0.075)) == "-2.590"                                     # Problem 2, topic 2
# the round-2 weights in Problem 1's last sentence: mean shares 0.639 and 0.361, weights more than three to one
assert [f3(v) for v in ((0.1 + 2 / 3) / 1.2, (0.1 + 1 / 3) / 1.2)] == ["0.639", "0.361"] and abs((0.1 + 2 / 3) / 1.2 - mean3[0]) < 1e-12
assert e1 / e2 > 3
# at the fitted topics: per-document gaps (zero where every word has one possible topic) and voyage's committed phi
assert topics.min() > 0 and topics.min() < 1e-150                         # the "0" entries are positive and tiny
gaps = []
for doc in docs_i:
    _gam, _vphi, _hist = e_step(doc, topics); gaps.append(evidence(doc, topics)[0] - _hist[-1])
    if TERMS.index("voyage") in doc:
        assert _vphi[doc.index(TERMS.index("voyage"))].max() > 0.9999       # "essentially wholly" in one topic
assert all(g >= -1e-10 for g in gaps)
assert [f4(abs(g)) for g in gaps] == ["0.1335", "0.0000", "0.0000", "0.0298", "0.2877", "0.0000"]
# exact evidence, fitted topics minus the sea/travel split, document by document
diffs = [evidence(doc, topics)[0] - evidence(doc, split_topics)[0] for doc in docs_i]
assert [f"{d:+.4f}" for d in diffs] == ["+1.5325", "-0.3646", "-0.1823", "+0.0707", "+0.1054", "+0.2231"]
assert f"{diffs[0]:.2f}" == "1.53" and f"{sum(diffs):.2f}" == "1.38" and f"{sum(diffs[1:]):.2f}" == "-0.15"
assert abs(sum(diffs) - (table[-1][1] - se)) < 1e-9
print("all reference-pass checks passed")
