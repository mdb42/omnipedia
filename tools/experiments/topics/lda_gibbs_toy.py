"""Collapsed Gibbs sampling for LDA on the five-term example (Latent Dirichlet Allocation article).

The random numbers come from mulberry32, a small 32-bit generator also implemented in the
article's demo (app/static/wiki/demos/lda-gibbs.js), so the trace printed here is exactly what
the demo shows for the same seed. Also checks the sampling formula against the ratio of
collapsed joint probabilities. Requires numpy and scipy. Run: python lda_gibbs_toy.py
"""
import numpy as np
from scipy.special import gammaln

TERMS = ["ship", "boat", "ocean", "voyage", "trip"]
DOCS = [["ship", "ocean", "voyage"], ["boat", "ocean"], ["ship"], ["voyage", "trip"], ["voyage"], ["trip"]]
K, V = 2, len(TERMS)
ALPHA, BETA = 0.1, 0.05
SEED = 18
M32 = 0xFFFFFFFF


def mulberry32(seed):
    a = seed & M32

    def imul(x, y):
        return (x * y) & M32

    def rnd():
        nonlocal a
        a = (a + 0x6D2B79F5) & M32
        t = imul(a ^ (a >> 15), 1 | a)
        t = ((t + imul(t ^ (t >> 7), 61 | t)) & M32) ^ t
        return ((t ^ (t >> 14)) & M32) / 4294967296
    return rnd


TOKENS = [(d, TERMS.index(w)) for d, doc in enumerate(DOCS) for w in doc]


class Sampler:
    def __init__(self, seed=SEED, alpha=ALPHA, beta=BETA):
        self.rng = mulberry32(seed)
        self.alpha, self.beta = alpha, beta
        self.z = [int(self.rng() * K) for _ in TOKENS]
        self.ndk = np.zeros((len(DOCS), K), int); self.nkw = np.zeros((K, V), int); self.nk = np.zeros(K, int)
        for (d, w), k in zip(TOKENS, self.z):
            self.ndk[d, k] += 1; self.nkw[k, w] += 1; self.nk[k] += 1

    def conditional(self, i):
        """Unnormalized P(z_i = k | z_-i, w) with token i removed from the counts (caller removes it)."""
        d, w = TOKENS[i]
        return (self.ndk[d] + self.alpha) * (self.nkw[:, w] + self.beta) / (self.nk + V * self.beta)

    def step(self, i):
        d, w = TOKENS[i]; k = self.z[i]
        self.ndk[d, k] -= 1; self.nkw[k, w] -= 1; self.nk[k] -= 1
        p = self.conditional(i)
        u = self.rng()
        target = u * p.sum(); acc = 0.0; new = K - 1
        for j in range(K):
            acc += p[j]
            if target < acc: new = j; break
        self.z[i] = new
        self.ndk[d, new] += 1; self.nkw[new, w] += 1; self.nk[new] += 1
        return p, u, new

    def sweep(self):
        for i in range(len(TOKENS)): self.step(i)

    def phi(self):
        return (self.nkw + self.beta) / (self.nk[:, None] + V * self.beta)

    def theta(self):
        return (self.ndk + self.alpha) / (self.ndk.sum(1, keepdims=True) + K * self.alpha)


def log_joint(z, alpha=ALPHA, beta=BETA):
    """log p(w, z) with theta and phi integrated out (Griffiths and Steyvers 2004, eqs. 2-3)."""
    ndk = np.zeros((len(DOCS), K)); nkw = np.zeros((K, V))
    for (d, w), k in zip(TOKENS, z): ndk[d, k] += 1; nkw[k, w] += 1
    lp = 0.0
    for d in range(len(DOCS)):
        lp += gammaln(K * alpha) - K * gammaln(alpha) + gammaln(ndk[d] + alpha).sum() - gammaln(ndk[d].sum() + K * alpha)
    for k in range(K):
        lp += gammaln(V * beta) - V * gammaln(beta) + gammaln(nkw[k] + beta).sum() - gammaln(nkw[k].sum() + V * beta)
    return lp


def show(s, label):
    print(label, " ".join(f"{TERMS[w]}/d{d + 1}:{k + 1}" for (d, w), k in zip(TOKENS, s.z)))


def is_split(z):
    """True when the sea words share one topic and the travel words the other."""
    sea = {z[i] for i, (d, w) in enumerate(TOKENS) if w < 3}
    tra = {z[i] for i, (d, w) in enumerate(TOKENS) if w >= 3}
    return len(sea) == 1 and len(tra) == 1 and sea != tra


if __name__ == "__main__":
    print(f"alpha {ALPHA}, beta {BETA}, K {K}, V {V}, seed {SEED}; first random numbers:",
          [round(x, 4) for x in (lambda r: [r() for _ in range(5)])(mulberry32(SEED))])
    s = Sampler()
    show(s, "initial z:")
    print("n_dk:\n", s.ndk, "\nn_kw:\n", s.nkw, "\nn_k:", s.nk)
    print(f"log p(w, z) initial {log_joint(s.z):.4f}")
    print("\n== sweep 1, token by token")
    for i in range(len(TOKENS)):
        d, w = TOKENS[i]; old = s.z[i]
        p, u, new = s.step(i)
        pn = p / p.sum()
        print(f"token {i + 1:2d} d{d + 1} {TERMS[w]:6s} was {old + 1}  unnormalized {p[0]:.4f} {p[1]:.4f}  P(topic 1) {pn[0]:.3f}  u {u:.3f} -> {new + 1}")
        if i == 0:
            # detail for the first token: counts with it removed
            nd = s.ndk[d].copy(); nd[new] -= 1
            nw = s.nkw[:, w].copy(); nw[new] -= 1
            nk = s.nk.copy(); nk[new] -= 1
            print(f"   counts without it: n_d1,k {nd}  n_k,ship {nw}  n_k {nk}")
    show(s, "after sweep 1:")
    print("n_kw:\n", s.nkw, f"\nlog p(w, z) {log_joint(s.z):.4f}")
    for sw in range(2, 11):
        s.sweep()
        show(s, f"after sweep {sw:2d}:")
        print(f"   log p(w,z) {log_joint(s.z):.4f}  split {is_split(s.z)}")
    print("phi estimate after 10 sweeps:\n", np.round(s.phi(), 3))
    print("theta estimate after 10 sweeps:\n", np.round(s.theta(), 3))

    print("\n== the sampling formula checked against ratios of the collapsed joint")
    s2 = Sampler(seed=SEED)
    worst = 0.0
    for i in range(len(TOKENS)):
        d, w = TOKENS[i]; k0 = s2.z[i]
        s2.ndk[d, k0] -= 1; s2.nkw[k0, w] -= 1; s2.nk[k0] -= 1
        p = s2.conditional(i); p = p / p.sum()
        s2.ndk[d, k0] += 1; s2.nkw[k0, w] += 1; s2.nk[k0] += 1
        lj = []
        for k in range(K):
            z = list(s2.z); z[i] = k; lj.append(log_joint(z))
        lj = np.array(lj); q = np.exp(lj - lj.max()); q /= q.sum()
        worst = max(worst, float(abs(p - q).max()))
    print(f"largest difference over the 10 tokens: {worst:.2e}")

    print("\n== the exact posterior, by enumerating all 2^10 assignments")
    import itertools
    zs = list(itertools.product(range(K), repeat=len(TOKENS)))
    lj = np.array([log_joint(z) for z in zs]); post = np.exp(lj - lj.max()); post /= post.sum()
    key = lambda z: "".join(str(k + 1) for k in z)
    for i in np.argsort(-post)[:8]:
        print(f"  {key(zs[i])}  {post[i]:.4f}")
    p_split = float(sum(post[i] for i in range(len(zs)) if is_split(zs[i])))
    print(f"posterior probability of the sea/travel split (both labelings): {p_split:.4f}")
    d1_one = float(sum(post[i] for i in range(len(zs)) if len(set(zs[i][:3])) == 1))
    print(f"posterior probability that all three words of d1 share a topic: {d1_one:.4f}")

    def matched_phi(z):
        nkw = np.zeros((K, V))
        for (d, w), k in zip(TOKENS, z): nkw[k, w] += 1
        ph = (nkw + BETA) / (nkw.sum(1, keepdims=True) + V * BETA)
        return ph[::-1] if ph[0, 3] > ph[1, 3] else ph   # topic with more 'voyage' second
    exact_phi = sum(pz * matched_phi(z) for z, pz in zip(zs, post))
    print("exact posterior mean of phi (sea, travel):\n", np.round(exact_phi, 3))

    print("\n== 30 seeds (1..30), 10,000 sweeps each, first 100 discarded")
    first, frac, phis = [], [], []
    for seed in range(1, 31):
        s3 = Sampler(seed=seed)
        f = None; hits = 0; acc = np.zeros((K, V))
        for sw in range(1, 10001):
            s3.sweep()
            sp = is_split(s3.z)
            if sp and f is None: f = sw
            if sw > 100:
                hits += sp; acc += matched_phi(s3.z)
        first.append(f if f is not None else 10001); frac.append(hits / 9900); phis.append(acc / 9900)
    q = lambda a: np.percentile(a, [25, 50, 75])
    print("first sweep at the sea/travel split: quartiles", q(first), " min", min(first), " max", max(first))
    print("share of sweeps at the split: quartiles", np.round(q(frac), 4), " (exact posterior", round(p_split, 4), ")")
    print("median over seeds of the sampled posterior mean phi:\n", np.round(np.median(phis, axis=0), 3))

    print('\n== Reference pass (Nov 2026)')
    import math
    from scipy.special import digamma
    from scipy.integrate import quad, dblquad
    f3 = lambda v: f"{v:.3f}"
    f4 = lambda v: f"{v:.4f}"
    lB = lambda a: float(gammaln(a).sum() - gammaln(np.sum(a)))          # log B(a)

    print("-- the Dirichlet integral and the expectation of log theta")
    a2 = np.array([2.1, 1.1])
    i2 = quad(lambda t: t ** (a2[0] - 1) * (1 - t) ** (a2[1] - 1), 0, 1)[0]
    assert abs(i2 - math.exp(lB(a2))) < 1e-9
    a3 = np.array([1.5, 2.0, 2.5])
    i3 = dblquad(lambda t2, t1: t1 ** (a3[0] - 1) * t2 ** (a3[1] - 1) * (1 - t1 - t2) ** (a3[2] - 1), 0, 1, 0, lambda t1: 1 - t1)[0]
    assert abs(i3 - math.exp(lB(a3))) < 1e-7
    print(f"integral over the simplex: K=2 {i2:.6f} = B {math.exp(lB(a2)):.6f}; K=3 {i3:.6f} = B {math.exp(lB(a3)):.6f}")
    # the change of variables behind the proof: x_k = s theta_k has Jacobian s^(K-1)
    for Kj in (2, 3, 4):
        rj = np.random.default_rng(Kj)
        th = rj.dirichlet(np.ones(Kj)); sj = rj.uniform(0.5, 3)
        J = np.zeros((Kj, Kj))
        J[:Kj - 1, :Kj - 1] = sj * np.eye(Kj - 1); J[Kj - 1, :Kj - 1] = -sj; J[:, Kj - 1] = th
        assert abs(np.linalg.det(J) - sj ** (Kj - 1)) < 1e-10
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

    print("-- the Gibbs conditional against brute force, and the sweep as a Markov chain")
    index = {z: i for i, z in enumerate(zs)}
    rg = np.random.default_rng(11)
    for trial in range(200):
        z = list(zs[rg.integers(len(zs))]); i = int(rg.integers(len(TOKENS)))
        d, w = TOKENS[i]
        ndk = np.zeros((len(DOCS), K)); nkw = np.zeros((K, V)); nk = np.zeros(K)
        for j, ((dj, wj), kj) in enumerate(zip(TOKENS, z)):
            if j != i: ndk[dj, kj] += 1; nkw[kj, wj] += 1; nk[kj] += 1
        full = (ndk[d] + ALPHA) / (ndk[d].sum() + K * ALPHA) * (nkw[:, w] + BETA) / (nk + V * BETA)   # denominator kept
        formula = full / full.sum()
        brute = np.array([post[index[tuple(z[:i] + [k] + z[i + 1:])]] for k in range(K)]); brute = brute / brute.sum()
        assert abs(formula.sum() - 1) < 1e-12 and np.abs(formula - brute).max() < 1e-12
        # with the denominators kept, summing over topics AND over the word the token could be gives exactly 1
        allw = sum(((ndk[d] + ALPHA) / (ndk[d].sum() + K * ALPHA) * (nkw[:, v] + BETA) / (nk + V * BETA)).sum() for v in range(V))
        assert abs(allw - 1) < 1e-12
    print("formula = brute-force conditional from the 1,024-state posterior, for 200 random (state, word) pairs")
    # one sweep as a 1,024 x 1,024 transition matrix
    nS = len(zs)
    sweepT = np.eye(nS)
    for i in range(len(TOKENS)):
        Ti = np.zeros((nS, nS))
        for s_idx, z in enumerate(zs):
            partner = index[z[:i] + (1 - z[i],) + z[i + 1:]]
            tot = post[s_idx] + post[partner]
            Ti[s_idx, s_idx] = post[s_idx] / tot; Ti[s_idx, partner] = post[partner] / tot
        assert np.abs(post @ Ti - post).max() < 1e-15          # each single-word update leaves the posterior unchanged
        sweepT = sweepT @ Ti
    assert np.abs(post @ sweepT - post).max() < 1e-15            # so does a whole sweep
    assert sweepT.min() > 0 and np.allclose(sweepT.sum(1), 1)   # every state reaches every state in one sweep
    dist = {n: float(np.abs(np.linalg.matrix_power(sweepT, n) - post).max()) for n in (10, 50, 100, 500)}
    print(f"smallest one-sweep transition probability {sweepT.min():.2e}; largest distance of any row of the n-sweep matrix "
          f"from the posterior: " + ", ".join(f"n={n}: {v:.1e}" for n, v in dist.items()))
    assert dist[10] > dist[50] > dist[100] > dist[500] and dist[500] < 1e-9
    # the convergence proof on the page: for a positive stochastic P with smallest entry eps and S states,
    # ||pP - pi||_1 <= (1 - S eps) ||p - pi||_1. Checked on the sweep matrix (eps is tiny there) and on small
    # random positive matrices, where the factor matters.
    rc = np.random.default_rng(21)
    S_eps = nS * sweepT.min()
    for trial in range(20):
        p0 = rc.dirichlet(np.ones(nS))
        assert np.abs(p0 @ sweepT - post).sum() <= (1 - S_eps) * np.abs(p0 - post).sum() + 1e-12
    for trial in range(200):
        n_s = int(rc.integers(2, 7))
        Pm = rc.dirichlet(np.ones(n_s), size=n_s) * 0.9 + 0.1 / n_s          # rows sum to 1, every entry positive
        eps_m = Pm.min(); Qm = (Pm - eps_m) / (1 - n_s * eps_m)
        assert Qm.min() >= -1e-12 and np.allclose(Qm.sum(1), 1)
        evals, evecs = np.linalg.eig(Pm.T); pim = np.real(evecs[:, np.argmax(np.real(evals))]); pim = pim / pim.sum()
        p0 = rc.dirichlet(np.ones(n_s)); pn = p0.copy()
        for n_step in range(1, 30):
            pn = pn @ Pm
            assert np.abs(pn - pim).sum() <= 2 * (1 - n_s * eps_m) ** n_step + 1e-12
        assert np.abs(p0 @ Pm - pim).sum() <= (1 - n_s * eps_m) * np.abs(p0 - pim).sum() + 1e-12
    print(f"contraction bound of the convergence proof holds; for the sweep matrix S eps = {S_eps:.1e}")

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
    # Problem 1: the Gibbs conditional for d1's 'voyage' when every other word is at the sea/travel split
    w_sea = (2 + ALPHA) * (0 + BETA) / (5 + V * BETA)
    w_tra = (0 + ALPHA) * (2 + BETA) / (4 + V * BETA)
    z_split = (0, 0, 1, 0, 0, 0, 1, 1, 1, 1); z_allsea = (0, 0, 0, 0, 0, 0, 1, 1, 1, 1)
    assert is_split(z_split) and not is_split(z_allsea)
    ratio = post[index[z_split]] / post[index[z_allsea]]
    print(f"weights sea {w_sea:.4f}, travel {w_tra:.4f}; P(travel) {w_tra / (w_sea + w_tra):.4f}; odds {w_tra / w_sea:.4f}; "
          f"exact posterior {post[index[z_split]]:.4f} and {post[index[z_allsea]]:.4f}, ratio {ratio:.4f}")
    assert f4(w_sea) == "0.0200" and f4(w_tra) == "0.0482" and f3(w_tra / (w_sea + w_tra)) == "0.707" and f"{w_tra / w_sea:.2f}" == "2.41"
    assert abs(ratio - w_tra / w_sea) < 1e-12
    assert f3(post[index[z_split]]) == "0.124" and f3(post[index[z_allsea]]) == "0.051"
    # Problem 2: Dirichlet(2.1, 1.1)
    assert [f3(v) for v in a2 / a2.sum()] == ["0.656", "0.344"]
    print("digamma(2.1), digamma(1.1), digamma(3.2):", f4(digamma(2.1)), f4(digamma(1.1)), f4(digamma(3.2)))
    assert [f4(digamma(v)) for v in (2.1, 1.1, 3.2)] == ["0.4853", "-0.4238", "0.9988"]
    print("exp E[log theta]:", np.round(np.exp(elog2), 4), " sum", f4(np.exp(elog2).sum()), " normalized", np.round(np.exp(elog2) / np.exp(elog2).sum(), 4))
    assert [f4(v) for v in elog2] == ["-0.5135", "-1.4226"] and [f3(v) for v in np.exp(elog2)] == ["0.598", "0.241"]
    assert f3(np.exp(elog2).sum()) in ("0.839", "0.840") and f"{np.exp(elog2)[0] / np.exp(elog2).sum():.3f}" == "0.713"
    # Problem 3 uses the d3 trace above: exact 0.225, bound log 0.15, gap log 1.5
    joint_k = np.array([math.exp(lB(alpha_v + np.eye(K)[k]) - lB(alpha_v)) * topics0[k, docs_i[2][0]] for k in range(K)])
    assert np.allclose(joint_k, [0.150, 0.075]) and abs(math.log(joint_k.sum()) - lp3) < 1e-12
    assert np.allclose(joint_k / joint_k.sum(), [2 / 3, 1 / 3])
    # how close the converged bound is to log 0.15, and the gap to log 1.5
    print(f"converged phi for topic 2: {p3[0, 1]:.1e}; bound - log 0.15 = {h3[-1] - math.log(0.15):.1e}; gap {lp3 - h3[-1]:.5f}; log 1.5 = {math.log(1.5):.5f}")
    assert 1.5e-5 < p3[0, 1] < 3e-5 and f"{h3[-1] - math.log(0.15):.1e}" == "2.3e-05"
    assert f"{lp3 - h3[-1]:.5f}" == "0.40544" and f"{math.log(1.5):.5f}" == "0.40547"
    print("all reference-pass checks passed")
