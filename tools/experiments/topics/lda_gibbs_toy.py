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
    assert [k + 1 for k in s.z] == [1, 2, 2, 1, 2, 2, 2, 1, 1, 2] and list(s.nk) == [4, 6]   # the page's starting table
    trace = []; trace_nk1 = []
    print("\n== sweep 1, token by token")
    for i in range(len(TOKENS)):
        d, w = TOKENS[i]; old = s.z[i]
        p, u, new = s.step(i)
        pn = p / p.sum()
        trace.append((p[0], p[1], pn[0], u, old + 1, new + 1)); trace_nk1.append(int(s.nk[0])) if i == 4 else None
        print(f"token {i + 1:2d} d{d + 1} {TERMS[w]:6s} was {old + 1}  unnormalized {p[0]:.4f} {p[1]:.4f}  P(topic 1) {pn[0]:.3f}  u {u:.3f} -> {new + 1}")
        if i == 0:
            # detail for the first token: counts with it removed
            nd = s.ndk[d].copy(); nd[new] -= 1
            nw = s.nkw[:, w].copy(); nw[new] -= 1
            nk = s.nk.copy(); nk[new] -= 1
            print(f"   counts without it: n_d1,k {nd}  n_k,ship {nw}  n_k {nk}")
            assert list(nd) == [0, 2] and list(nw) == [0, 1] and list(nk) == [3, 6]
    # the page's table of the first sweep: weights to 4 decimals, P(topic 1) and u to 3, old and new topic
    page_trace = [("0.0015", "0.3528", "0.004", "0.391", 1, 2), ("0.0015", "0.3528", "0.004", "0.508", 2, 2),
                  ("0.0323", "0.3528", "0.084", "0.202", 2, 2), ("0.0022", "0.0076", "0.227", "0.471", 1, 2),
                  ("0.0022", "0.1593", "0.014", "0.628", 2, 2), ("0.0022", "0.0145", "0.133", "0.088", 2, 1),
                  ("0.3554", "0.0168", "0.955", "0.941", 2, 1), ("0.0169", "0.0168", "0.502", "0.693", 1, 2),
                  ("0.0467", "0.0145", "0.763", "0.876", 1, 2), ("0.0022", "0.0145", "0.133", "0.487", 2, 2)]
    for (w1, w2, pt, u, old, new), row in zip(trace, page_trace):
        assert (f"{w1:.4f}", f"{w2:.4f}", f"{pt:.3f}", f"{u:.3f}", old, new) == row, row
    assert trace_nk1 == [2]                                       # after word 5, topic 2 holds eight of the ten words
    assert list(s.nkw[0]) == [1, 0, 0, 1, 0]                      # topic 1 ends the sweep with one ship and one voyage
    show(s, "after sweep 1:")
    print("n_kw:\n", s.nkw, f"\nlog p(w, z) {log_joint(s.z):.4f}")
    split_at, lp_by = [], {}
    for sw in range(2, 11):
        s.sweep()
        show(s, f"after sweep {sw:2d}:")
        print(f"   log p(w,z) {log_joint(s.z):.4f}  split {is_split(s.z)}")
        lp_by[sw] = log_joint(s.z)
        if is_split(s.z): split_at.append(sw)
    assert split_at == [5, 9] and max(lp_by, key=lambda k: (round(lp_by[k], 6), -k)) == 5 and abs(lp_by[5] - lp_by[9]) < 1e-9
    assert len({s.z[i] for i in range(3)}) == 1 and s.z[0] == s.z[3]   # after ten sweeps all of d1 is with the sea words
    assert [f"{v:.3f}" for v in s.phi()[0]] == ["0.328", "0.168", "0.328", "0.168", "0.008"]
    assert [f"{v:.3f}" for v in s.phi()[1]] == ["0.012", "0.012", "0.012", "0.482", "0.482"]
    assert [f"{v:.3f}" for v in s.theta()[0]] == ["0.969", "0.031"]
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
    assert worst < 1e-15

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
    top = np.sort(post)[::-1]
    assert [f"{v:.3f}" for v in top[:6]] == ["0.124", "0.124", "0.052", "0.052", "0.051", "0.051"]
    assert f"{p_split:.3f}" == "0.247" and f"{d1_one:.3f}" == "0.412"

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
    assert [f"{v:.3f}" for v in q(frac)] == ["0.244", "0.250", "0.255"]
    assert list(q(first)) == [4, 5, 15] and max(first) == 34
    assert np.abs(np.median(phis, axis=0) - exact_phi).max() < 0.003

    print('\n== Reference pass (Nov 2026)')
    import math
    from scipy.integrate import quad, dblquad
    # The checks for the expected logarithm, the variational bound and its updates, and the two worked problems
    # that moved with them, are in variational-inference-for-lda.py (the article was split out of this one).
    f3 = lambda v: f"{v:.3f}"
    f4 = lambda v: f"{v:.4f}"
    lB = lambda a: float(gammaln(a).sum() - gammaln(np.sum(a)))          # log B(a)

    print("-- the Dirichlet integral")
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
    assert f"{dist[10]:.3f}" == "0.096" and f"{dist[50]:.4f}" == "0.0029" and f"{dist[100]:.0e}" == "4e-05"
    assert f"{sweepT.min():.0e}" == "1e-17"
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
    assert f"{S_eps:.0e}" == "1e-14"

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
    print("all reference-pass checks passed")

    # Appended (fix round, Dec 2026): the demo caption's values. Exact enumeration of all 1,024 assignments
    # with beta = 0.05, as alpha varies: the posterior probability of the sea/travel split (both labelings)
    # and that all three words of d1 share a topic. The demo (lda-gibbs.js) computes the same split exactly.
    print("\n== Demo caption: exact posterior by alpha (beta 0.05)")
    caption = {}
    for a in (0.05, 0.1, 0.15, 0.2, 0.5, 1.0, 2.0):
        lja = np.array([log_joint(z, a, BETA) for z in zs]); pa = np.exp(lja - lja.max()); pa /= pa.sum()
        sp = float(sum(pa[i] for i in range(len(zs)) if is_split(zs[i])))
        one = float(sum(pa[i] for i in range(len(zs)) if len(set(zs[i][:3])) == 1))
        caption[a] = (sp, one)
        print(f"alpha {a:4.2f}: split {sp:.4f}  all of d1 in one topic {one:.4f}")
    assert [f"{caption[a][0]:.2f}" for a in (0.05, 0.1, 0.2, 1.0)] == ["0.21", "0.25", "0.25", "0.17"]
    assert f"{caption[0.1][1]:.2f}" == "0.41" and f"{caption[1.0][1]:.2f}" == "0.17"
    assert caption[0.15][0] > caption[0.1][0] and caption[0.15][0] > caption[0.2][0]   # not monotone in alpha
    ones = [caption[a][1] for a in sorted(caption)]
    assert all(x > y for x, y in zip(ones, ones[1:]))                                  # a mixed d1 grows more likely
    print("demo caption checks passed")
