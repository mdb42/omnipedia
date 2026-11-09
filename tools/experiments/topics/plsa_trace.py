"""pLSA by EM on the five-term example, traced step by step from a fixed start
(Probabilistic Latent Semantic Analysis article), plus perplexities used in Evaluating Topic Models.

Writes plsa_curves.csv (log-likelihood by iteration for 20 random starts) for the figure script.
Requires numpy. Run: python plsa_trace.py
"""
import os
import numpy as np

np.set_printoptions(precision=4, suppress=True, linewidth=120)
terms = ["ship", "boat", "ocean", "voyage", "trip"]
C = np.array([[1, 0, 1, 0, 0, 0],
              [0, 1, 0, 0, 0, 0],
              [1, 1, 0, 0, 0, 0],
              [1, 0, 0, 1, 1, 0],
              [0, 0, 0, 1, 0, 1]], dtype=float)   # n(d, w), stored terms x documents
M, N = C.shape
K = 2


def loglik(pw_z, pz_d):
    return float((C * np.log(pw_z @ pz_d + 1e-300)).sum())


def em_step(pw_z, pz_d):
    joint = pw_z[:, :, None] * pz_d[None, :, :]                    # w x z x d
    den = joint.sum(1, keepdims=True)
    post = np.divide(joint, den, out=np.zeros_like(joint), where=den > 0)   # P(z | d, w)
    weighted = C[:, None, :] * post
    new_w = weighted.sum(2); new_w /= new_w.sum(0)
    new_d = weighted.sum(0); new_d /= new_d.sum(0)
    return post, weighted, new_w, new_d


def lower_bound(pw_z, pz_d, q):
    """sum n(d,w) sum_z q(z) log(P(w|z)P(z|d)/q(z)), the bound EM maximizes."""
    joint = pw_z[:, :, None] * pz_d[None, :, :]
    m = (C[:, None, :] > 0) & (q > 0)
    return float((C[:, None, :] * np.where(m, q * np.log(np.where(m, joint / np.where(q > 0, q, 1), 1)), 0)).sum())


if __name__ == "__main__":
    pw_z = np.array([[0.30, 0.15], [0.20, 0.15], [0.20, 0.20], [0.15, 0.30], [0.15, 0.20]])
    pz_d = np.full((K, N), 0.5)
    print("start P(w|z):\n", pw_z, "\nstart P(z|d): all 0.5")
    print(f"log-likelihood at start {loglik(pw_z, pz_d):.4f}")
    print("P(w|d) at start:\n", pw_z @ pz_d)
    pairs = [(w, d) for d in range(N) for w in range(M) if C[w, d] > 0]
    hist = [loglik(pw_z, pz_d)]
    for it in range(1, 3):
        post, weighted, nw, nd = em_step(pw_z, pz_d)
        print(f"\n== iteration {it}: E-step, P(z1 | d, w) for each occurrence")
        for w, d in pairs:
            num = pw_z[w] * pz_d[:, d]
            print(f"  d{d + 1} {terms[w]:7s} numerators {num[0]:.4f} {num[1]:.4f}  P(z1|d,w) {post[w, 0, d]:.4f}")
        print("M-step: expected counts by word and topic (sum over d):\n", weighted.sum(2))
        print("new P(w|z):\n", nw)
        print("expected counts by topic and document:\n", weighted.sum(0))
        print("new P(z|d):\n", nd)
        # the bound at the old parameters with q = posterior equals the log-likelihood
        print(f"bound with q = posterior at old parameters: {lower_bound(pw_z, pz_d, post):.4f} (log-likelihood {loglik(pw_z, pz_d):.4f})")
        print(f"bound at new parameters with the same q: {lower_bound(nw, nd, post):.4f}")
        pw_z, pz_d = nw, nd
        print(f"log-likelihood after iteration {it}: {loglik(pw_z, pz_d):.4f}")
        hist.append(loglik(pw_z, pz_d))
    for it in range(3, 201):
        _, _, pw_z, pz_d = em_step(pw_z, pz_d)
        hist.append(loglik(pw_z, pz_d))
    print("\nlog-likelihood by iteration 0..10:", np.round(hist[:11], 4))
    print("iterations 20, 50, 100, 200:", [round(hist[i], 4) for i in (20, 50, 100, 200)])
    print("non-decreasing:", all(b >= a - 1e-12 for a, b in zip(hist, hist[1:])))
    print("final P(w|z):\n", pw_z, "\nfinal P(z|d):\n", pz_d)
    ll = hist[-1]

    print("\n== perplexity of the training words (10 occurrences)")
    n = C.sum()
    print(f"uniform over 5 words: {5:.3f}")
    pw = C.sum(1) / n
    ll_uni = float((C.sum(1) * np.log(pw)).sum())
    print(f"unigram model P(w) = {pw}: log-likelihood {ll_uni:.4f}, perplexity {np.exp(-ll_uni / n):.3f}")
    print(f"pLSA K=2 best fit: log-likelihood {ll:.4f}, perplexity {np.exp(-ll / n):.3f}")
    Pd = C / C.sum(0)
    ll_sat = float((C * np.log(np.where(C > 0, Pd, 1))).sum())
    print(f"each document its own word distribution (K=6): log-likelihood {ll_sat:.4f}, perplexity {np.exp(-ll_sat / n):.3f}")

    print("\n== 20 random starts, 500 iterations each")
    rows = []
    for seed in range(20):
        rng = np.random.default_rng(seed)
        a = rng.random((M, K)); a /= a.sum(0)
        b = rng.random((K, N)); b /= b.sum(0)
        h = [loglik(a, b)]
        for it in range(500):
            _, _, a, b = em_step(a, b)
            h.append(loglik(a, b))
        rows.append(h)
        print(f"seed {seed:2d}: start {h[0]:.3f}  after 5 {h[5]:.3f}  final {h[-1]:.4f}")
    finals = sorted({round(r[-1], 2) for r in rows}, reverse=True)
    print("distinct final values:", finals, " counts:", [sum(round(r[-1], 2) == f for r in rows) for f in finals])
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plsa_curves.csv")
    with open(out, "w") as f:
        f.write("seed," + ",".join(f"it{i}" for i in range(501)) + "\n")
        for seed, h in enumerate(rows):
            f.write(f"{seed}," + ",".join(f"{x:.6f}" for x in h) + "\n")
    print("wrote", out)
