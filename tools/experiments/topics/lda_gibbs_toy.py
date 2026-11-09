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
