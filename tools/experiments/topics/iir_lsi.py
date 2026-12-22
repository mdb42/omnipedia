"""The latent semantic indexing example of Manning, Raghavan, and Schuetze (2008, section 18.4). Requires numpy."""
import numpy as np

np.set_printoptions(precision=2, suppress=True)
terms = ["ship", "boat", "ocean", "voyage", "trip"]
C = np.array([[1, 0, 1, 0, 0, 0],
              [0, 1, 0, 0, 0, 0],
              [1, 1, 0, 0, 0, 0],
              [1, 0, 0, 1, 1, 0],
              [0, 0, 0, 1, 0, 1]], dtype=float)
U, s, Vt = np.linalg.svd(C, full_matrices=False)
print("singular values:", s)
print("U (terms x dimensions):\n", U)
print("V^T (dimensions x documents):\n", Vt)
k = 2
C2 = U[:, :k] @ np.diag(s[:k]) @ Vt[:k]
print("rank-2 approximation C2:\n", C2)
print("Frobenius error of C2:", round(float(np.linalg.norm(C - C2)), 3), "= sqrt of sum of discarded s^2:", round(float(np.sqrt((s[k:] ** 2).sum())), 3))
docs2 = np.diag(s[:k]) @ Vt[:k]   # documents in the 2-dimensional space, scaled by singular values
print("documents in 2 dimensions (Sigma_2 V_2^T):\n", docs2)


def cos(a, b): return float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))


print("cosine d2,d3 original:", round(cos(C[:, 1], C[:, 2]), 3), " in 2 dimensions:", round(cos(docs2[:, 1], docs2[:, 2]), 3))
print("cosine d1,d2 original:", round(cos(C[:, 0], C[:, 1]), 3), " in 2 dimensions:", round(cos(docs2[:, 0], docs2[:, 1]), 3))
print("cosine d2,d5 original:", round(cos(C[:, 1], C[:, 4]), 3), " in 2 dimensions:", round(cos(docs2[:, 1], docs2[:, 4]), 3))
# fold in a query "boat ocean" with q_k = Sigma_k^{-1} U_k^T q, compared with the columns of V_k^T
q = np.array([0, 1, 1, 0, 0], dtype=float)
qk = np.diag(1 / s[:k]) @ U[:, :k].T @ q
print("query 'boat ocean' folded in:", qk)
print("cosines with documents (V_2^T columns):", [round(cos(qk, Vt[:k, j]), 2) for j in range(6)])
print("cosines with documents, original space:", [round(cos(q, C[:, j]), 2) for j in range(6)])

# Article numbers (fix round, 21 December 2026), from unrounded values rounded as the page prints them.
# Signs of singular vectors depend on the LAPACK build, so only sign-free quantities are checked.
assert [f"{v:.2f}" for v in s] == ["2.16", "1.59", "1.28", "1.00", "0.39"]
assert f"{np.linalg.norm(C - C2):.3f}" == "1.668" == f"{np.sqrt((s[k:] ** 2).sum()):.3f}"
assert f"{cos(C[:, 1], C[:, 2]):.2f}" == "0.00" and f"{cos(docs2[:, 1], docs2[:, 2]):.2f}" == "0.94"
assert f"{cos(C[:, 0], C[:, 1]):.2f}" == "0.41" and f"{cos(docs2[:, 0], docs2[:, 1]):.2f}" == "0.78"
assert [f"{abs(v):.2f}" for v in qk] == ["0.28", "0.53"]
assert [f"{cos(qk, Vt[:k, j]):.2f}" for j in range(6)] == ["0.75", "1.00", "0.94", "-0.45", "-0.11", "-0.71"]
assert [f"{cos(q, C[:, j]):.2f}" for j in range(6)] == ["0.41", "1.00", "0.00", "0.00", "0.00", "0.00"]
