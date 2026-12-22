"""Small worked examples for the Topic Models Beyond LDA article, on the five-term example.

1. Topic-smoothed document models (the mixture of Wei and Croft 2006) for the one-word query
   "boat", using the best pLSA topics (plsa_trace.py) and lambda = 0.7 for illustration.
2. NMF of the term-document counts with K = 2, under squared error and under the generalized
   KL divergence, and the KL solution normalized into pLSA's form.
Requires numpy and scikit-learn. Run: python beyond_toy.py
"""
import numpy as np
from sklearn.decomposition import NMF
import plsa_trace as P

np.set_printoptions(precision=3, suppress=True)
terms = P.terms
C = P.C

pw = np.array([[0.30, 0.15], [0.20, 0.15], [0.20, 0.20], [0.15, 0.30], [0.15, 0.20]])
pd = np.full((2, 6), 0.5)
for _ in range(200):
    _, _, pw, pd = P.em_step(pw, pd)
lam = 0.7
w = terms.index("boat")
print("== query 'boat', lambda", lam)
for d in range(6):
    pdoc = C[w, d] / C[:, d].sum()
    ptop = float(pw[w] @ pd[:, d])
    print(f"d{d + 1}: P_doc {pdoc:.3f}  topic estimate {ptop:.3f}  mixture {lam * pdoc + (1 - lam) * ptop:.3f}")

print("\n== NMF, K = 2 (X = C, terms x documents, factored as W (terms x topics) H (topics x documents))")
for loss in ("frobenius", "kullback-leibler"):
    best = None
    for seed in range(20):
        m = NMF(n_components=2, init="random", random_state=seed, beta_loss=loss, solver="mu", max_iter=20000, tol=1e-12)
        W = m.fit_transform(C); H = m.components_
        err = m.reconstruction_err_
        if best is None or err < best[0] - 1e-9: best = (err, W, H, seed)
    err, W, H, seed = best
    order = np.argsort(-W[terms.index("ship")])          # put the topic with more "ship" first
    W, H = W[:, order], H[order]
    print(f"{loss}: best of 20 random starts (seed {seed}), error {err:.4f}")
    print("W:\n", W); print("H:\n", H); print("W H:\n", W @ H)
    if loss == "kullback-leibler":
        colsum = W.sum(0)
        Pwz = W / colsum                                   # P(w|z)
        Hs = H * colsum[:, None]                           # expected counts per topic and document
        Pzd = Hs / Hs.sum(0)                               # P(z|d)
        print("normalized: P(w|z):\n", Pwz, "\nP(z|d):\n", Pzd)
        print("pLSA log-likelihood of the normalized solution:", round(P.loglik(Pwz, Pzd), 4))
        W_kl, H_kl = W.copy(), H.copy()
    else:
        err_fro, W_fro, H_fro = err, W.copy(), H.copy()

print('\n== Reference pass (Nov 2026)')
f3 = lambda v: f"{v:.3f}"
assert np.allclose(pw, [[0.4, 0], [0.2, 0], [0.4, 0], [0, 0.6], [0, 0.4]], atol=1e-6)
assert np.allclose(pd, [[2 / 3, 1, 1, 0, 0, 0], [1 / 3, 0, 0, 1, 1, 1]], atol=1e-6)
# percentage gains quoted from Wei and Croft (2006), Tables 4 and 5, recomputed from their MAP values
wc = {"AP": (0.2179, 0.2651, 0.2745), "FT": (0.2589, 0.2807, 0.2835), "SJMN": (0.2032, 0.2307, 0.2633),
      "LA": (0.2468, 0.2666, 0.2614), "WSJ": (0.2958, 0.3253, 0.3422)}
gain = {c: 100 * (l - q) / q for c, (q, l, r) in wc.items()}
vs_rm = {c: 100 * (l - r) / r for c, (q, l, r) in wc.items()}
print("LBDM over QL, percent:", {c: round(v, 1) for c, v in gain.items()}, " LBDM against RM, percent:", {c: round(v, 1) for c, v in vs_rm.items()})
assert [f"{gain[c]:.1f}" for c in wc] == ["21.7", "8.4", "13.5", "8.0", "10.0"]
assert [f"{vs_rm[c]:.1f}" for c in wc] == ["-3.4", "-1.0", "-12.4", "2.0", "-4.9"]
# (the paper's own percentage columns print +7.54 for FT in Table 4 and +0.20 for LA in Table 5; the article quotes
#  the MAP values and the percentages computed from them)
assert sum(l > r for q, l, r in wc.values()) == 1 and all(l > q for q, l, r in wc.values())

print("-- Worked problems")


def mix(word, d):
    w_i = terms.index(word)
    return lam * C[w_i, d] / C[:, d].sum() + (1 - lam) * float(pw[w_i] @ pd[:, d])


# Problem 1: the two-word query 'boat voyage', scored by the product of the two words' mixture probabilities
pb = [mix("boat", d) for d in range(6)]; pv = [mix("voyage", d) for d in range(6)]
print("P(boat|d):", np.round(pb, 4), " P(voyage|d):", np.round(pv, 4), " product:", np.round(np.multiply(pb, pv), 5))
assert [f3(v) for v in pb] == ["0.040", "0.410", "0.060", "0.000", "0.000", "0.000"]
assert [f3(v) for v in pv] == ["0.293", "0.000", "0.000", "0.530", "0.880", "0.180"]
prod = np.multiply(pb, pv)
assert f"{prod[0]:.4f}" == "0.0117" and np.allclose(prod[1:], 0)
v_i = terms.index("voyage")
doc_part, topic_part = C[v_i, 0] / C[:, 0].sum(), float(pw[v_i] @ pd[:, 0])      # d1: 1/3 and (1/3)(0.6)
assert f3(doc_part) == "0.333" and f3(topic_part) == "0.200" and f3(lam * doc_part + (1 - lam) * topic_part) == "0.293"
assert f"{round(pb[0], 3) * round(pv[0], 3):.4f}" == "0.0117"                     # the product as the table shows it
# Problem 2: the KL solution's product W H in d1's column is the document's length times pLSA's P(w | d1)
col = (W_kl @ H_kl)[:, 0]
print("W H, column d1:", np.round(col, 3), " sum", round(col.sum(), 3), " 3 P(w|d1):", np.round(3 * (pw @ pd)[:, 0], 3))
assert np.allclose(col, [0.8, 0.4, 0.8, 0.6, 0.4], atol=2e-3) and abs(col.sum() - 3) < 2e-3
assert np.allclose(3 * (pw @ pd)[:, 0], [0.8, 0.4, 0.8, 0.6, 0.4])
assert [f3(v) for v in W_kl[:3, 0]] == ["0.742", "0.371", "0.742"] and [f3(v) for v in H_kl[:, 0]] == ["1.078", "0.390"]
r3 = lambda v: round(float(v), 3)                                                 # the factors as the article prints them
assert [f3(v) for v in W_kl[3:, 1]] == ["1.537", "1.025"]
assert [f3(r3(W_kl[i, 0]) * r3(H_kl[0, 0])) for i in (0, 1)] == ["0.800", "0.400"]
assert [f3(r3(W_kl[i, 1]) * r3(H_kl[1, 0])) for i in (3, 4)] == ["0.599", "0.400"]
# the squared-error factor quoted in the article: raw weights of the first component
assert [f"{v:.2f}" for v in W_fro[:4, 0]] == ["0.63", "0.28", "0.73", "0.36"]
assert np.allclose((W_kl @ H_kl).sum(0), C.sum(0), atol=5e-3) and np.allclose((W_kl @ H_kl).sum(1), C.sum(1), atol=5e-3)
# Problem 3: with one component, nonnegativity costs nothing: the first SVD layer is already nonnegative
U, s, Vt = np.linalg.svd(C, full_matrices=False)
if U[0, 0] < 0: U[:, 0] *= -1; Vt[0] *= -1
C1 = s[0] * np.outer(U[:, 0], Vt[0])
e1 = np.linalg.norm(C - C1)
errs1 = [NMF(n_components=1, init="random", random_state=seed, solver="mu", max_iter=20000, tol=1e-12).fit(C).reconstruction_err_ for seed in range(5)]
best1 = min(errs1)
print(f"rank 1: SVD error {e1:.4f}, smallest entry of the first layer {C1.min():.3f}; NMF with one component, five starts: {np.round(errs1, 4)}")
assert (U[:, 0] > 0).all() and (Vt[0] > 0).all() and C1.min() > 0 and f3(C1.min()) == "0.034"
assert f3(e1) == "2.307" and all(abs(e - e1) < 1e-4 for e in errs1) and f"{best1:.4f}" == "2.3073"
C2 = U[:, :2] @ np.diag(s[:2]) @ Vt[:2]
assert f"{C2[4, 1]:.2f}" == "-0.39" and C2.min() < 0
e2 = np.sqrt((s[2:] ** 2).sum())
print(f"rank 2: SVD error {e2:.4f}, NMF (squared error) {err_fro:.4f}, difference {err_fro - e2:.4f}")
assert f3(e2) == "1.668" and f3(err_fro) == "1.736" and f3(err_fro - e2) == "0.068"

# Fix round (21 December 2026): the remaining numbers the article takes from this script
# KL-NMF normalized into pLSA's form: the log-likelihood -10.549, as the article prints it
Pwz_kl = W_kl / W_kl.sum(0); Hs_kl = H_kl * W_kl.sum(0)[:, None]; Pzd_kl = Hs_kl / Hs_kl.sum(0)
assert f3(P.loglik(Pwz_kl, Pzd_kl)) == "-10.549" and f3(P.loglik(pw, pd)) == "-10.549"
# document weights of d2 and d3, and the column sums of the term factor
assert [f3(v) for v in H_kl[:, 1]] == ["1.078", "0.000"] and [f3(v) for v in H_kl[:, 2]] == ["0.539", "0.000"]
assert f3(W_kl[:, 0].sum()) == "1.855" and f"{W_kl[:, 1].sum():.2f}" == "2.56"    # unrounded sums (the second is 2.561...)
assert f3(sum(r3(v) for v in W_kl[:3, 0])) == "1.855" and f3(sum(r3(v) for v in W_kl[3:, 1])) == "2.562"   # as summed on the page
# d1's expected counts (2.0 and 1.0) and its mixture (0.667, 0.333)
assert [f"{v:.1f}" for v in Hs_kl[:, 0]] == ["2.0", "1.0"] and [f3(v) for v in Pzd_kl[:, 0]] == ["0.667", "0.333"]
assert [f"{v:.1f}" for v in (r3(H_kl[0, 0]) * 1.855, r3(H_kl[1, 0]) * 2.562)] == ["2.0", "1.0"]
# squared error: d1's fitted voyage comes mostly through the sea component (0.514 against 0.259)
v_sea, v_travel = W_fro[v_i, 0] * H_fro[0, 0], W_fro[v_i, 1] * H_fro[1, 0]
assert f3(v_sea) == "0.514" and f3(v_travel) == "0.259" and v_sea > v_travel
# Problem 1's intermediate columns: the document term and the topic term of 'voyage' for every document
doc_v = [C[v_i, d] / C[:, d].sum() for d in range(6)]; top_v = [float(pw[v_i] @ pd[:, d]) for d in range(6)]
assert [f3(v) for v in doc_v] == ["0.333", "0.000", "0.000", "0.500", "1.000", "0.000"]
assert [f3(v) for v in top_v] == ["0.200", "0.000", "0.000", "0.600", "0.600", "0.600"]
print("all reference-pass checks passed")
