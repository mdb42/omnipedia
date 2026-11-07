"""Matrix form of the four-page PageRank example in the PageRank wiki article. Requires numpy."""
import math
import numpy as np

np.set_printoptions(precision=4, suppress=True)
names = "ABCD"
# A -> B, C;  B -> C;  C -> A;  D -> C   (rows are the linking page)
P = np.array([[0, .5, .5, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 1, 0]])
d, N = 0.85, 4
G = d * P + (1 - d) / N
print("G =\n", G)

x = np.full(N, 1 / N)
print("iteration 0", x)
for k in range(1, 4):
    x = x @ G
    print("iteration", k, x)
x, it = np.full(N, 1 / N), 0
while True:
    y = x @ G; it += 1
    if np.abs(y - x).sum() < 1e-10: break
    x = y
print(f"converged after {it} iterations:", y)

lam = sorted(np.linalg.eigvals(G.T), key=lambda v: -abs(v))
print("eigenvalues of G:", np.round(lam, 4), "moduli", np.round(np.abs(lam), 4))
print("eigenvalues of P:", np.round(sorted(np.linalg.eigvals(P.T), key=lambda v: -abs(v)), 4))
l2 = abs(lam[1])
print(f"iterations for a 1e-10 reduction at rate |lambda2| = {l2:.3f}: {math.log(1e-10) / math.log(l2):.0f}; at rate d: {math.log(1e-10) / math.log(d):.0f}")

direct = (1 - d) / N * np.ones(N) @ np.linalg.inv(np.eye(N) - d * P)
print("linear-system solution:", direct)
for target in "AD":
    v = np.array([1.0 if n == target else 0.0 for n in names])
    print(f"personalized, teleporting only to {target}:", (1 - d) * v @ np.linalg.inv(np.eye(N) - d * P))

# Without teleportation, a two-page cycle never settles.
C = np.array([[0, 1], [1, 0.]]); x = np.array([1, 0.])
print("two-page cycle, no teleportation:", [tuple(x := x @ C) for _ in range(4)])

# HITS on the same graph: A is the adjacency matrix, rows link to columns.
Adj = (P > 0).astype(float); h = np.ones(N)
for _ in range(100):
    a = Adj.T @ h; a /= a.sum()
    h = Adj @ a; h /= h.sum()
print("HITS authority:", a, "hub:", h)
