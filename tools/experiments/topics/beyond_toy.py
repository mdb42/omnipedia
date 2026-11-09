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
