"""Every intermediate value of the LSI worked example (Latent Semantic Indexing article).

The five-term, six-document matrix of Manning, Raghavan, and Schuetze (2008, section 18.4).
Signs of singular vectors are arbitrary; this script fixes them so that each column of U has a
positive entry for "voyage" (the first column is then all positive and the second has the sea
terms negative, matching the article). Requires numpy. Run: python lsi_walkthrough.py
"""
import itertools
import numpy as np

np.set_printoptions(precision=3, suppress=True, linewidth=120)
terms = ["ship", "boat", "ocean", "voyage", "trip"]
C = np.array([[1, 0, 1, 0, 0, 0],
              [0, 1, 0, 0, 0, 0],
              [1, 1, 0, 0, 0, 0],
              [1, 0, 0, 1, 1, 0],
              [0, 0, 0, 1, 0, 1]], dtype=float)


def svd_fixed(C):
    U, s, Vt = np.linalg.svd(C, full_matrices=False)
    for k in range(len(s)):
        if U[3, k] < 0 or (abs(U[3, k]) < 1e-12 and U[np.argmax(abs(U[:, k])), k] < 0):
            U[:, k] *= -1; Vt[k] *= -1
    return U, s, Vt


def cos(a, b):
    return float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))


if __name__ == "__main__":
    print("== step 1: C C^T (term co-occurrence) and C^T C (document overlap)")
    print(C @ C.T); print(C.T @ C)
    ev = np.sort(np.linalg.eigvalsh(C @ C.T))[::-1]
    print("eigenvalues of C C^T:", ev, " square roots:", np.sqrt(ev))
    ev2 = np.sort(np.linalg.eigvalsh(C.T @ C))[::-1]
    print("eigenvalues of C^T C (six, one is zero):", ev2)
    print("trace(C C^T) = squared Frobenius norm =", np.trace(C @ C.T), "= number of ones in C")

    U, s, Vt = svd_fixed(C)
    print("\n== step 2: the SVD")
    print("singular values:", s)
    print("U:\n", U); print("V^T:\n", Vt)
    print("check U Sigma V^T == C:", np.allclose(U @ np.diag(s) @ Vt, C))
    print("U^T U = I:", np.allclose(U.T @ U, np.eye(5)), " V^T V = I:", np.allclose(Vt @ Vt.T, np.eye(5)))
    print("share of squared Frobenius norm per dimension:", s ** 2 / (s ** 2).sum())
    print("cumulative:", np.cumsum(s ** 2) / (s ** 2).sum())

    print("\n== step 3: rank-one layers sigma_k u_k v_k^T")
    for k in range(2):
        print(f"layer {k + 1}:\n", s[k] * np.outer(U[:, k], Vt[k]))
    C2 = U[:, :2] @ np.diag(s[:2]) @ Vt[:2]
    print("C_2:\n", C2)
    print("C - C_2:\n", C - C2)
    print("Frobenius error:", np.linalg.norm(C - C2), " sqrt(s3^2+s4^2+s5^2) =", np.sqrt((s[2:] ** 2).sum()))
    print("spectral norm (largest singular value) of C - C_2:", round(float(np.linalg.norm(C - C2, 2)), 4), "= sigma_3", round(float(s[2]), 4))
    for k in range(1, 6):
        Ck = U[:, :k] @ np.diag(s[:k]) @ Vt[:k]
        print(f"rank {k}: error {np.linalg.norm(C - Ck):.3f}")

    print("\n== Eckart-Young checked numerically: other rank-2 approximations")
    for pair in itertools.combinations(range(5), 2):
        A = U[:, pair] @ np.diag(s[list(pair)]) @ Vt[list(pair)]
        print(f"keep dimensions {[p + 1 for p in pair]}: error {np.linalg.norm(C - A):.3f}")
    # gradient descent on rank-2 factorizations A B from 30 random starts
    best = []
    for seed in range(30):
        rng = np.random.default_rng(seed)
        A = rng.normal(size=(5, 2)); B = rng.normal(size=(2, 6))
        for it in range(20000):
            R = A @ B - C
            A, B = A - 0.01 * R @ B.T, B - 0.01 * A.T @ R
        best.append(np.linalg.norm(C - A @ B))
    print(f"gradient descent, 30 random starts: smallest error {min(best):.4f}, median {np.median(best):.4f}, largest {max(best):.4f}")

    print("\n== step 4: coordinates in two dimensions")
    print("documents Sigma_2 V_2^T = U_2^T C:\n", np.diag(s[:2]) @ Vt[:2])
    print("terms U_2 Sigma_2 (rows):\n", U[:, :2] @ np.diag(s[:2]))
    print("terms U_2 (rows):\n", U[:, :2])
    T2 = U[:, :2] @ np.diag(s[:2])
    print("ship-boat: co-occurrence", (C @ C.T)[0, 1], " cosine of term rows in C:", round(cos(C[0], C[1]), 3),
          " in two dimensions:", round(cos(T2[0], T2[1]), 3))
    print("ship-trip: cosine in C:", round(cos(C[0], C[4]), 3), " in two dimensions:", round(cos(T2[0], T2[4]), 3))
    D2 = np.diag(s[:2]) @ Vt[:2]
    print("document cosines, original space:")
    print(np.array([[cos(C[:, i], C[:, j]) for j in range(6)] for i in range(6)]))
    print("document cosines, two dimensions:")
    print(np.array([[cos(D2[:, i], D2[:, j]) for j in range(6)] for i in range(6)]))

    print("\n== step 5: folding in the query 'boat ocean'")
    q = np.array([0, 1, 1, 0, 0], dtype=float)
    uq = U[:, :2].T @ q
    qk = uq / s[:2]
    print("U_2^T q =", uq, " Sigma_2^-1 U_2^T q =", qk)
    print("cosine with V_2^T columns (scaled):", [round(cos(qk, Vt[:2, j]), 3) for j in range(6)])
    print("cosine with Sigma_2 V_2^T columns, U_2^T q (unscaled):", [round(cos(uq, D2[:, j]), 3) for j in range(6)])
    print("cosine original:", [round(cos(q, C[:, j]), 3) for j in range(6)])
    print("query angle (deg), scaled:", np.degrees(np.arctan2(qk[1], qk[0])), " unscaled:", np.degrees(np.arctan2(uq[1], uq[0])))
    # folding in a new document 'boat trip'
    nd = np.array([0, 1, 0, 0, 1], dtype=float)
    print("new document 'boat trip' folded in, U_2^T x =", U[:, :2].T @ nd)
