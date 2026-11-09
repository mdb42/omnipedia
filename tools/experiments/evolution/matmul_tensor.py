"""Matrix multiplication as tensor decomposition: Strassen's rank 7 and AlphaEvolve's rank 48.

Article: alphaevolve-llm-guided-evolution.

1. Strassen's algorithm for 2 x 2 matrices (seven products, as presented in factor form by
   Fawzi et al. 2022, Fig. 1), run on a worked example and checked against the ordinary
   product.
2. The matrix multiplication tensor <n, m, p> and its decompositions. We use the convention
   of the AlphaEvolve results notebook: T[i*m + j, j*p + k, k*n + i] = 1, so the third
   factor indexes the entries of C transposed. A rank-R decomposition is three factor
   matrices U (nm x R), V (mp x R), W (pn x R) with T = sum_r U[:, r] (x) V[:, r] (x) W[:, r].
   It is an algorithm: product r is
       M_r = (sum_ij U[i*m+j, r] A_ij) * (sum_jk V[j*p+k, r] B_jk),
   and C_ik = sum_r W[k*n+i, r] M_r. Only the R products M_r multiply two quantities that
   both depend on the inputs; the coefficients are fixed constants.
3. Recursive Strassen for 4 x 4 (2 x 2 blocks of 2 x 2 blocks), counting scalar
   multiplications: 7 * 7 = 49.
4. The rank-48 decomposition of <4, 4, 4> found by AlphaEvolve, read from
   data/alphaevolve_444_rank48.json (extracted from Google DeepMind's alphaevolve_results
   notebook, CC-BY 4.0), checked two ways: the tensor it reconstructs equals T<4,4,4>
   exactly, and running it as an algorithm on random complex matrices reproduces A @ B.

Run: python matmul_tensor.py
"""
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data" / "alphaevolve_444_rank48.json"


def strassen_products(A, B, count=None):
    """2 x 2 Strassen on scalars or blocks. count: a one-element list incremented per product
    when the entries are scalars."""
    a11, a12, a21, a22 = A[0][0], A[0][1], A[1][0], A[1][1]
    b11, b12, b21, b22 = B[0][0], B[0][1], B[1][0], B[1][1]
    mul = (lambda x, y: strassen(x, y, count)) if np.ndim(a11) == 2 else (lambda x, y: _scalar(x, y, count))
    M = [mul(a11 + a22, b11 + b22),
         mul(a21 + a22, b11),
         mul(a11, b12 - b22),
         mul(a22, b21 - b11),
         mul(a11 + a12, b22),
         mul(a21 - a11, b11 + b12),
         mul(a12 - a22, b21 + b22)]
    C = [[M[0] + M[3] - M[4] + M[6], M[2] + M[4]],
         [M[1] + M[3], M[0] - M[1] + M[2] + M[5]]]
    return M, C


def _scalar(x, y, count):
    if count is not None:
        count[0] += 1
    return x * y


def strassen(A, B, count=None):
    """Recursive Strassen for 2^k x 2^k numpy arrays."""
    n = A.shape[0]
    if n == 1:
        return np.array([[_scalar(A[0, 0], B[0, 0], count)]])
    h = n // 2
    blk = lambda X: [[X[:h, :h], X[:h, h:]], [X[h:, :h], X[h:, h:]]]  # noqa: E731
    _, C = strassen_products(blk(A), blk(B), count)
    return np.block(C)


def matmul_tensor(n, m, p):
    T = np.zeros((n * m, m * p, p * n), dtype=int)
    for i in range(n):
        for j in range(m):
            for k in range(p):
                T[i * m + j, j * p + k, k * n + i] = 1
    return T


def strassen_factors():
    """U, V, W (4 x 7) of Strassen's algorithm in the notebook's convention.
    Rows of U: a11, a12, a21, a22; rows of V: b11, b12, b21, b22;
    rows of W: c11, c21, c12, c22 (C transposed, index k*n + i)."""
    U = np.array([[1, 0, 1, 0, 1, -1, 0],
                  [0, 0, 0, 0, 1, 0, 1],
                  [0, 1, 0, 0, 0, 1, 0],
                  [1, 1, 0, 1, 0, 0, -1]])
    V = np.array([[1, 1, 0, -1, 0, 1, 0],
                  [0, 0, 1, 0, 0, 1, 0],
                  [0, 0, 0, 1, 0, 0, 1],
                  [1, 0, -1, 0, 1, 0, 1]])
    Wc = {  # C entries in terms of M1..M7
        (0, 0): [1, 0, 0, 1, -1, 0, 1], (0, 1): [0, 0, 1, 0, 1, 0, 0],
        (1, 0): [0, 1, 0, 1, 0, 0, 0], (1, 1): [1, -1, 1, 0, 0, 1, 0]}
    W = np.zeros((4, 7), dtype=int)
    for (i, k), row in Wc.items():
        W[k * 2 + i] = row
    return U, V, W


def reconstruct(U, V, W):
    return np.einsum("ir,jr,kr->ijk", U, V, W)


def run_decomposition(U, V, W, A, B, n, m, p):
    a = np.array([A[i, j] for i in range(n) for j in range(m)])
    b = np.array([B[j, k] for j in range(m) for k in range(p)])
    M = (U.T @ a) * (V.T @ b)          # the R products
    c = W @ M                          # c[k*n + i] = C[i, k]
    C = np.empty((n, p), dtype=c.dtype)
    for i in range(n):
        for k in range(p):
            C[i, k] = c[k * n + i]
    return C, len(M)


def main():
    # 1. worked example
    A = np.array([[1, 2], [3, 4]])
    B = np.array([[5, 6], [7, 8]])
    cnt = [0]
    M, C = strassen_products(A.tolist(), B.tolist(), cnt)
    print("Strassen on A = [[1, 2], [3, 4]], B = [[5, 6], [7, 8]]")
    for r, v in enumerate(M, 1):
        print(f"  M{r} = {v}")
    print("  C =", C, " A @ B =", (A @ B).tolist(), " products:", cnt[0])
    # 2. tensors
    T2 = matmul_tensor(2, 2, 2)
    print("\n<2,2,2>: shape", T2.shape, "ones:", int(T2.sum()))
    U, V, W = strassen_factors()
    print("  Strassen factors reconstruct T<2,2,2>:", np.array_equal(reconstruct(U, V, W), T2))
    Cs, R = run_decomposition(U, V, W, A, B, 2, 2, 2)
    print("  run as an algorithm:", Cs.tolist(), f"with {R} products")
    # 3. recursive Strassen on 4 x 4
    rng = np.random.default_rng(0)
    A4 = rng.integers(-9, 10, (4, 4))
    B4 = rng.integers(-9, 10, (4, 4))
    cnt = [0]
    C4 = strassen(A4, B4, cnt)
    print(f"\n4 x 4 recursive Strassen: {cnt[0]} scalar products (naive: 64); "
          f"exact: {np.array_equal(C4, A4 @ B4)}")
    T4 = matmul_tensor(4, 4, 4)
    print("<4,4,4>: shape", T4.shape, "ones:", int(T4.sum()))
    # 4. AlphaEvolve's rank 48
    raw = json.loads(DATA.read_text())["factors"]
    Ux, Vx, Wx = (np.array([[complex(re, im) for re, im in row] for row in f]) for f in raw)
    print("\nAlphaEvolve <4,4,4> factors: shapes", Ux.shape, Vx.shape, Wx.shape)
    vals = sorted({complex(v) for F in (Ux, Vx, Wx) for v in F.ravel()},
                  key=lambda z: (z.real, z.imag))
    print("  distinct entries:", [str(v) for v in vals])
    Tx = reconstruct(Ux, Vx, Wx)
    print("  reconstructs T<4,4,4> exactly:", np.array_equal(Tx, T4.astype(complex)),
          " max |error|:", float(np.abs(Tx - T4).max()))
    worst = 0.0
    for trial in range(1000):
        Ar = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
        Br = rng.normal(size=(4, 4)) + 1j * rng.normal(size=(4, 4))
        Cr, R = run_decomposition(Ux, Vx, Wx, Ar, Br, 4, 4, 4)
        worst = max(worst, float(np.abs(Cr - Ar @ Br).max()))
    print(f"  run as an algorithm on 1,000 random complex pairs: {R} products, "
          f"max |C - A @ B| = {worst:.2e}")
    Cint, _ = run_decomposition(Ux, Vx, Wx, A4.astype(complex), B4.astype(complex), 4, 4, 4)
    print("  on the integer example:", np.allclose(Cint, A4 @ B4))
    nz = [(np.count_nonzero(Ux[:, r]), np.count_nonzero(Vx[:, r])) for r in range(48)]
    print("  nonzero coefficients per product (A side, B side), first five:", nz[:5])
    print("  real-valued columns of U:", sum(np.all(Ux[:, r].imag == 0) for r in range(48)))


if __name__ == "__main__":
    main()
