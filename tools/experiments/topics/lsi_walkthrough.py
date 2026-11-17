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

    print('\n== Reference pass (Nov 2026)')
    G = C @ C.T
    # one eigenpair by hand, and the characteristic polynomial
    cp = np.poly(G)
    print("characteristic polynomial of C C^T, highest power first:", np.round(cp, 6))
    assert np.allclose(cp, [1, -10, 34, -48, 26, -3])
    assert np.allclose(np.polymul([1, -1], [1, -9, 25, -23, 3]), cp)
    x4 = np.array([-1, 0, 0, 1, -1.0])
    assert np.allclose(G @ x4, x4)                              # eigenvalue exactly 1
    assert np.allclose(U[:, 3], x4 / np.sqrt(3))                # the fourth column of U
    y4 = C.T @ x4
    assert np.allclose(y4, [0, 0, -1, 0, 1, -1]) and np.allclose(Vt[3], y4 / np.sqrt(3))
    assert np.allclose(np.sort(np.roots([1, -9, 25, -23, 3]).real)[::-1], np.delete(s ** 2, 3))
    assert [f"{v:.3f}" for v in s ** 2] == ["4.676", "2.542", "1.626", "1.000", "0.155"]
    # the first dimension is of one sign (Perron-Frobenius); every later one has both signs
    assert (U[:, 0] > 0).all() and (Vt[0] > 0).all()
    for k in range(1, 5):
        assert (U[:, k] > 1e-9).any() and (U[:, k] < -1e-9).any()
        assert (Vt[k] > 1e-9).any() and (Vt[k] < -1e-9).any()
    # C C^T is irreducible: its graph on the five terms is connected
    reach = np.linalg.matrix_power((G > 0).astype(int), 5)
    assert (reach > 0).all()
    assert (np.linalg.matrix_power(G, 3) > 0).all() and not (np.linalg.matrix_power(G, 2) > 0).all()
    # the quartic factor has no rational root: its values at 1, -1, 3, -3
    assert [int(round(np.polyval([1, -9, 25, -23, 3], t))) for t in (1, -1, 3, -3)] == [-3, 61, -3, 621]
    assert f"{U[:, 0].min():.2f}" == "0.13" and f"{U[:, 0].max():.2f}" == "0.70"

    # Eckart-Young in both norms: the error of C_k is the tail of the singular values
    sp = np.append(s, 0.0)                                      # sigma_6 = 0
    for k in range(0, 6):
        Ck = U[:, :k] @ np.diag(s[:k]) @ Vt[:k]
        assert abs(np.linalg.norm(C - Ck) - np.sqrt((s[k:] ** 2).sum())) < 1e-12
        assert abs(np.linalg.norm(C - Ck, 2) - sp[k]) < 1e-12
    # no rank-k matrix does better: random ones, and small perturbations of C_k that keep rank k
    rng = np.random.default_rng(2026)
    closest = {}
    for k in range(1, 5):
        fro_k, spec_k = np.sqrt((s[k:] ** 2).sum()), s[k]
        best_f, best_s = np.inf, np.inf
        for trial in range(3000):
            if trial % 2 == 0:
                Z = rng.normal(size=(5, k)) @ rng.normal(size=(k, 6)) * rng.uniform(0.05, 1.0)
            else:
                eps = 10 ** rng.uniform(-4, -0.5)
                Z = (U[:, :k] * s[:k] + eps * rng.normal(size=(5, k))) @ (Vt[:k] + eps * rng.normal(size=(k, 6)))
            assert np.linalg.matrix_rank(Z) <= k
            E = C - Z
            sE = np.linalg.svd(E, compute_uv=False)
            # the inequality of the Frobenius proof: sigma_i(C - Z) >= sigma_{k+i}(C) for every i
            for i in range(1, 6):
                if k + i <= 5:
                    assert sE[i - 1] >= s[k + i - 1] - 1e-10
            assert np.linalg.norm(E) >= fro_k - 1e-10 and sE[0] >= spec_k - 1e-10
            best_f, best_s = min(best_f, np.linalg.norm(E)), min(best_s, sE[0])
            if trial < 50:
                # the vector of the spectral proof: a unit x in null(Z) and in span(v_1 .. v_{k+1})
                Vk1 = Vt[:k + 1].T                              # 6 x (k+1)
                c = np.linalg.svd(Z @ Vk1)[2][-1]               # Z Vk1 c = 0, since Z Vk1 has rank <= k
                x = Vk1 @ c
                assert abs(np.linalg.norm(x) - 1) < 1e-10 and np.linalg.norm(Z @ x) < 1e-8
                assert np.linalg.norm(E @ x) >= spec_k - 1e-8
        closest[k] = (best_f, best_s)
        print(f"rank {k}: 3,000 other rank-{k} matrices; smallest Frobenius error {best_f:.4f} (C_k: {fro_k:.4f}), "
              f"smallest spectral error {best_s:.4f} (C_k: {spec_k:.4f})")
    assert f"{np.sqrt((s[2:] ** 2).sum()):.3f}" == "1.668" and f"{s[2]:.3f}" == "1.275"
    # the gradient-descent runs above: all 30 ended at the bound, to four decimals, and none below it
    assert min(best) >= np.sqrt((s[2:] ** 2).sum()) - 1e-6
    assert all(f"{b:.3f}" == "1.668" for b in best) and max(best) - np.sqrt((s[2:] ** 2).sum()) < 1e-4

    print("-- Worked problems")
    # Problem 1: errors at k = 1 and k = 3 in both norms
    e1, e3 = np.sqrt((s[1:] ** 2).sum()), np.sqrt((s[3:] ** 2).sum())
    print(f"k=1: Frobenius {e1:.3f}, spectral {s[1]:.3f}; k=3: Frobenius {e3:.3f}, spectral {s[3]:.3f}")
    assert f"{e1:.3f}" == "2.307" and f"{s[1]:.3f}" == "1.594" and f"{e3:.3f}" == "1.075" and f"{s[3]:.3f}" == "1.000"
    assert abs(e1 ** 2 - (10 - s[0] ** 2)) < 1e-12 and f"{10 - s[0] ** 2:.3f}" == "5.324"
    assert abs(e3 ** 2 - (1 + s[4] ** 2)) < 1e-12 and f"{1 + s[4] ** 2:.3f}" == "1.155"
    # Problem 2: 'ship trip' and 'voyage' fold in to the same point, because their difference is u_4 (times -sqrt 3)
    U2 = U[:, :2]
    q_st, q_v = np.array([1, 0, 0, 0, 1.0]), np.array([0, 0, 0, 1, 0.0])
    assert np.allclose(q_v - q_st, x4) and np.allclose(U2.T @ x4, 0)
    assert np.allclose(U2.T @ q_st, U2.T @ q_v)
    print("U_2^T q for 'ship trip' and for 'voyage':", U2.T @ q_st, U2.T @ q_v)
    assert [f"{v:.3f}" for v in U2.T @ q_st] == ["0.703", "0.351"]
    assert [f"{v:.3f}" for v in U2[0]] == ["0.440", "-0.296"] and [f"{v:.3f}" for v in U2[4]] == ["0.263", "0.647"]
    assert [f"{v:.2f}" for v in D2[:, 4]] == ["0.70", "0.35"]
    assert np.argsort(-np.array(cos_plane_st := [cos(U2.T @ q_st, D2[:, j]) for j in range(6)])).tolist() == [4, 3, 5, 0, 2, 1]
    assert cos(U2[1], U2[2]) > 0.9                              # 'boat' and 'ocean' point nearly the same way
    cos_plane = [cos(U2.T @ q_st, D2[:, j]) for j in range(6)]
    cos_orig_st = [cos(q_st, C[:, j]) for j in range(6)]
    cos_orig_v = [cos(q_v, C[:, j]) for j in range(6)]
    print("cosines in the plane:", np.round(cos_plane, 3), " original, 'ship trip':", np.round(cos_orig_st, 3),
          " original, 'voyage':", np.round(cos_orig_v, 3))
    assert [f"{v:.2f}" for v in cos_plane] == ["0.74", "0.16", "0.49", "0.94", "1.00", "0.75"]
    assert [f"{v:.2f}" for v in cos_orig_st] == ["0.41", "0.00", "0.71", "0.50", "0.00", "0.71"]
    assert [f"{v:.2f}" for v in cos_orig_v] == ["0.58", "0.00", "0.00", "0.71", "1.00", "0.00"]
    # Problem 3: the one-word query 'boat'
    q_b = np.array([0, 1, 0, 0, 0.0])
    ub = U2.T @ q_b
    cb = [cos(ub, D2[:, j]) for j in range(6)]
    print("'boat': U_2^T q =", ub, " cosines:", np.round(cb, 3), " original:", [round(cos(q_b, C[:, j]), 3) for j in range(6)])
    assert [f"{v:.3f}" for v in ub] == ["0.129", "-0.331"]
    assert [f"{v:.2f}" for v in cb] == ["0.60", "0.97", "0.82", "-0.42", "-0.09", "-0.73"]
    assert f"{cos(q_b, C[:, 1]):.2f}" == "0.71" and all(cos(q_b, C[:, j]) == 0 for j in (0, 2, 3, 4, 5))
    # hand arithmetic shown in Problem 3 (three-decimal inputs)
    dot3 = 0.129 * 0.440 + (-0.331) * (-0.296)
    n_q, n_3 = np.hypot(0.129, 0.331), np.hypot(0.440, 0.296)
    print(f"hand: dot {dot3:.4f}, lengths {n_q:.4f} {n_3:.4f}, cosine {dot3 / (n_q * n_3):.3f}")
    assert f"{dot3:.4f}" == "0.1547" and f"{n_q:.4f}" == "0.3552" and f"{n_3:.4f}" == "0.5303" and f"{dot3 / (n_q * n_3):.2f}" == "0.82"
    assert [f"{v:.3f}" for v in D2[:, 2]] == ["0.440", "-0.296"]
    print("all reference-pass checks passed")
