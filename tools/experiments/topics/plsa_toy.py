"""Probabilistic latent semantic analysis by EM on the five-term example of the LSI article. Requires numpy."""
import numpy as np

terms = ["ship", "boat", "ocean", "voyage", "trip"]
C = np.array([[1, 0, 1, 0, 0, 0],
              [0, 1, 0, 0, 0, 0],
              [1, 1, 0, 0, 0, 0],
              [1, 0, 0, 1, 1, 0],
              [0, 0, 0, 1, 0, 1]], dtype=float)   # n(w, d)
M, N = C.shape; K = 2
best, lls = None, []
for seed in range(20):
    rng = np.random.default_rng(seed)
    pw_z = rng.random((M, K)); pw_z /= pw_z.sum(0)          # P(w|z)
    pz_d = rng.random((K, N)); pz_d /= pz_d.sum(0)          # P(z|d)
    for it in range(500):
        joint = pw_z[:, :, None] * pz_d[None, :, :]          # w x z x d
        den = joint.sum(1, keepdims=True)
        post = np.divide(joint, den, out=np.zeros_like(joint), where=den > 0)   # E-step: P(z|d,w)
        weighted = C[:, None, :] * post                      # n(d,w) P(z|d,w)
        pw_z = weighted.sum(2); pw_z /= pw_z.sum(0)          # M-step
        pz_d = weighted.sum(0); pz_d /= pz_d.sum(0)
    ll = float((C * np.log((pw_z @ pz_d) + 1e-300)).sum())
    if best is None or ll > best[0]: best = (ll, pw_z.copy(), pz_d.copy(), seed)
    print(f"seed {seed}: log-likelihood {ll:.4f}"); lls.append(round(ll, 2))
ll, pw_z, pz_d, seed = best
print("distinct solutions (log-likelihood):", sorted(set(lls), reverse=True))
print(f"best of 20 starts (seed {seed}): log-likelihood {ll:.4f}")
for k in range(K):
    print(f"topic {k}: " + ", ".join(f"{t} {p:.2f}" for t, p in sorted(zip(terms, pw_z[:, k]), key=lambda x: -x[1])))
print("P(z|d) for d1..d6:")
print(np.round(pz_d, 2))
print("parameters:", K * (M - 1) + N * (K - 1), "free values for", int(C.sum()), "word occurrences")
