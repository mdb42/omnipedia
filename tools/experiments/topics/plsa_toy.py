"""Probabilistic latent semantic analysis by EM on the six documents of the library page what-is-topic-modeling. Requires numpy."""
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

print('\n== Reference pass (Nov 2026)')
# the two topics and six mixtures stated in What Is Topic Modeling are the best fit found above
order = np.argsort(-pw_z[0])                                  # topic with "ship" first
Tw, Td = pw_z[:, order], pz_d[order]
sea, travel = np.array([0.4, 0.2, 0.4, 0, 0]), np.array([0, 0, 0, 0.6, 0.4])
assert np.allclose(Tw[:, 0], sea, atol=1e-6) and np.allclose(Tw[:, 1], travel, atol=1e-6)
assert np.allclose(Td, [[2 / 3, 1, 1, 0, 0, 0], [1 / 3, 0, 0, 1, 1, 1]], atol=1e-6)
f3 = lambda v: f"{v:.3f}"
assert f3(2 / 3 * 0.4) == "0.267" and f3(1 / 3 * 0.6) == "0.200" and f3(2 / 3 * 0.2) == "0.133"

print("-- Worked problems (what-is-topic-modeling)")
# Problem 1: the fitted word distribution of every document, a matrix product
Pwd = np.outer(sea, [2 / 3, 1, 1, 0, 0, 0]) + np.outer(travel, [1 / 3, 0, 0, 1, 1, 1])
print("P(w|d), rows ship boat ocean voyage trip, columns d1..d6:\n", np.round(Pwd, 3))
assert np.allclose(Pwd.sum(0), 1)
assert [f3(v) for v in Pwd[:, 0]] == ["0.267", "0.133", "0.267", "0.200", "0.133"]
assert np.allclose(Pwd[:, 1], sea) and np.allclose(Pwd[:, 2], sea)
for d in (3, 4, 5): assert np.allclose(Pwd[:, d], travel)
obs = C / C.sum(0)
assert np.allclose(obs[:, 1], [0, 0.5, 0.5, 0, 0]) and np.allclose(obs[:, 0], [1 / 3, 0, 1 / 3, 1 / 3, 0])
# Problem 2: the query word 'boat'
pb = Pwd[1]
print("P(boat|d):", np.round(pb, 3), " documents containing 'boat':", [d + 1 for d in range(N) if C[1, d] > 0])
assert [f3(v) for v in pb] == ["0.133", "0.200", "0.200", "0.000", "0.000", "0.000"]
assert [d + 1 for d in range(N) if C[1, d] > 0] == [2]
# Problem 3: d1 under a hard assignment and under its mixture
p_mix = float(np.prod([Pwd[w, 0] for w in (0, 2, 3)]))
p_sea = float(np.prod([sea[w] for w in (0, 2, 3)])); p_tra = float(np.prod([travel[w] for w in (0, 2, 3)]))
print(f"probability of d1's three words: mixture {p_mix:.4f}, all sea {p_sea}, all travel {p_tra}")
assert f"{p_mix:.4f}" == "0.0142" and p_sea == 0 and p_tra == 0 and abs(p_mix - (4 / 15) ** 2 * 0.2) < 1e-15
post_ship = (2 / 3 * 0.4) / (2 / 3 * 0.4 + 1 / 3 * 0); post_voy = (1 / 3 * 0.6) / (2 / 3 * 0 + 1 / 3 * 0.6)
assert post_ship == 1 and post_voy == 1
print("all reference-pass checks passed")

# == Asserts (21 December 2026) for What Is Topic Modeling: the co-occurrences in the six documents, the 20 starts,
# and Problem 4 under the second-best fit, all from the runs above. Silent.
D_ = (C > 0).astype(int); both = lambda u, v: [d + 1 for d in range(N) if D_[terms.index(u), d] and D_[terms.index(v), d]]
assert both("ship", "boat") == [] and both("ship", "ocean") == [1] and both("ship", "voyage") == [1]
assert both("boat", "ocean") == [2] and [d + 1 for d in range(N) if D_[2, d]] == [1, 2]
# rerun the same 20 starts (same seeds, same updates) and keep each one's fit
fits = []
for s_ in range(20):
    r_ = np.random.default_rng(s_)
    a_ = r_.random((M, K)); a_ /= a_.sum(0)
    b_ = r_.random((K, N)); b_ /= b_.sum(0)
    for it in range(500):
        j_ = a_[:, :, None] * b_[None, :, :]; dn = j_.sum(1, keepdims=True)
        q_ = np.divide(j_, dn, out=np.zeros_like(j_), where=dn > 0); wt_ = C[:, None, :] * q_
        a_ = wt_.sum(2); a_ /= a_.sum(0); b_ = wt_.sum(0); b_ /= b_.sum(0)
    o_ = np.argsort(-a_[0]); fits.append((round(float((C * np.log(a_ @ b_ + 1e-300)).sum()), 2), a_[:, o_], b_[o_]))
assert [f[0] for f in fits] == lls
# six of the 20 starts reached the sea/travel fit (log-likelihood -10.55), two the second-best fit (-11.37)
sea_travel = [f for f in fits if np.allclose(f[1], np.stack([sea, travel], 1), atol=1e-6)]
assert len(sea_travel) == 6 == lls.count(-10.55) and all(f[0] == -10.55 for f in sea_travel)
second = [f for f in fits if f[0] == -11.37]
assert len(second) == 2
for _, a_, b_ in second:
    # topics: ship 2/7, voyage 3/7, trip 2/7 and boat 1/3, ocean 2/3; d1 two-thirds in the first, d2 in the second,
    # d3 to d6 in the first
    assert np.allclose(a_.T, [[2 / 7, 0, 0, 3 / 7, 2 / 7], [0, 1 / 3, 2 / 3, 0, 0]], atol=1e-6)
    assert np.allclose(b_[0], [2 / 3, 0, 1, 1, 1, 1], atol=1e-6)
    P2 = a_ @ b_
    # Problem 4: P(boat|d) = 1/9, 1/3, 0, 0, 0, 0 (0.111, 0.333) and P(voyage|d3) = 3/7; d1 two-thirds travel
    assert [f3(v) for v in P2[1]] == ["0.111", "0.333", "0.000", "0.000", "0.000", "0.000"]
    assert np.allclose(P2[1], [1 / 9, 1 / 3, 0, 0, 0, 0], atol=1e-6) and abs(P2[3, 2] - 3 / 7) < 1e-6
    assert np.allclose(P2.sum(0), 1)
