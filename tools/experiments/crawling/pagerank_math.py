"""Every number in the PageRank wiki article (/wiki/pagerank). Requires numpy.

The running example is a five-page web:
    A -> B, C    B -> C, E    C -> A    D -> C    E (no out-links: dangling)
Pages are numbered in the order A, B, C, D, E. Rows of every matrix are the linking page.

Run:  python pagerank_math.py
"""
import math
from fractions import Fraction as F

import numpy as np

np.set_printoptions(precision=4, suppress=True)

NAMES = "ABCDE"
LINKS = {"A": "BC", "B": "CE", "C": "A", "D": "C", "E": ""}
D_DEFAULT = 0.85


def link_matrix(links, names, exact=False):
    """H: row q has 1/L(q) in the columns q links to; a dangling row is all zeros."""
    n = len(names)
    one = F(1) if exact else 1.0
    H = [[0 * one] * n for _ in range(n)]
    for q, targets in links.items():
        for p in targets:
            H[names.index(q)][names.index(p)] = one / len(targets)
    return H if exact else np.array(H)


def stochastic(H):
    """S = H + a (1/N) 1^T: dangling rows replaced by the uniform row."""
    n = H.shape[0]
    a = (H.sum(axis=1) == 0).astype(float)
    return H + np.outer(a, np.ones(n) / n), a


def google(S, d, v=None):
    n = S.shape[0]
    v = np.ones(n) / n if v is None else v
    return d * S + (1 - d) * np.outer(np.ones(n), v)


def solve_exact(Sf, d):
    """Solve pi (I - d S) = (1-d)/N 1^T in exact fractions (Gauss-Jordan on the transpose)."""
    n = len(Sf)
    M = [[(1 if i == j else 0) - d * Sf[j][i] for j in range(n)] + [(1 - d) / n] for i in range(n)]
    for c in range(n):
        p = next(r for r in range(c, n) if M[r][c] != 0)
        M[c], M[p] = M[p], M[c]
        M[c] = [x / M[c][c] for x in M[c]]
        for r in range(n):
            if r != c:
                M[r] = [x - M[r][c] * y for x, y in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]


def stationary_exact(Sf):
    """Stationary distribution of an irreducible stochastic matrix, exactly:
    replace one equation of pi (S - I) = 0 with sum(pi) = 1."""
    n = len(Sf)
    M = [[Sf[j][i] - (1 if i == j else 0) for j in range(n)] + [F(0)] for i in range(n - 1)]
    M.append([F(1)] * n + [F(1)])
    for c in range(n):
        p = next(r for r in range(c, n) if M[r][c] != 0)
        M[c], M[p] = M[p], M[c]
        M[c] = [x / M[c][c] for x in M[c]]
        for r in range(n):
            if r != c:
                M[r] = [x - M[r][c] * y for x, y in zip(M[r], M[c])]
    return [M[i][n] for i in range(n)]


def charpoly_exact(Mf):
    """Coefficients of det(lambda I - M), highest power first (Faddeev-LeVerrier)."""
    n = len(Mf)
    I = [[F(int(i == j)) for j in range(n)] for i in range(n)]
    mul = lambda X, Y: [[sum(X[i][k] * Y[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
    coeffs, Mk = [F(1)], [[F(0)] * n for _ in range(n)]
    for k in range(1, n + 1):
        AM = mul(Mf, Mk)
        Mk = [[AM[i][j] + coeffs[-1] * I[i][j] for j in range(n)] for i in range(n)]
        AM = mul(Mf, Mk)
        coeffs.append(-sum(AM[i][i] for i in range(n)) / k)
    return coeffs


def by_modulus(values):
    return sorted(values, key=lambda z: (-round(abs(z), 9), -z.real, -z.imag))


def fmt(v, p=4):
    return "(" + ", ".join(f"{x:.{p}f}" for x in v) + ")"


def section(title):
    print("\n== " + title)


H = link_matrix(LINKS, NAMES)
S, a = stochastic(H)
N, d = len(NAMES), D_DEFAULT
G = google(S, d)

section("Matrices H, S, G (d = 0.85)")
print("H =\n", H)
print("dangling indicator a =", a)
print("S =\n", S)
print("G =\n", G)
print("row sums of H:", H.sum(1), " of S:", S.sum(1), " of G:", G.sum(1))

section("The PageRank equations, one per page (common term t = 0.03 + 0.17 pi_E)")
for j, p in enumerate(NAMES):
    terms = [f"{d * H[i, j]:.3f} pi_{NAMES[i]}" for i in range(N) if H[i, j] > 0]
    print(f"pi_{p} = t + " + " + ".join(terms) if terms else f"pi_{p} = t")

Hf = link_matrix(LINKS, NAMES, exact=True)
Sf = [[Hf[i][j] + (F(1, N) if a[i] else 0) for j in range(N)] for i in range(N)]
pi_exact = solve_exact(Sf, F(17, 20))
pi = np.array([float(x) for x in pi_exact])
section("PageRank, exact (linear system) and rounded")
print("exact:", [str(x) for x in pi_exact])
print("pi =", fmt(pi), " sum =", sum(pi_exact))
print("ranking:", "".join(NAMES[i] for i in np.argsort(-pi)))
print("check pi = pi G:", np.abs(pi @ G - pi).max())
print("D's share: teleport 0.15/5 =", 0.15 / 5, "+ dangling 0.85 pi_E/5 =", round(0.85 * pi[4] / 5, 4))

nt = stationary_exact(Sf)
section("Without teleportation (d = 1): stationary distribution of S")
print("exact:", [str(x) for x in nt], " =", fmt([float(x) for x in nt]))

section("Eigenvalues (sorted by modulus)")
for nm, M in (("H", H), ("S", S), ("G", G)):
    ev = by_modulus(np.linalg.eigvals(M.T))
    print(f"{nm}:", np.round(ev, 4), " moduli", np.round(np.abs(ev), 4))
evS = by_modulus(np.linalg.eigvals(S.T))
evG = by_modulus(np.linalg.eigvals(G.T))
print("d * eigenvalues of S (except the first):", np.round([d * z for z in evS[1:]], 4))
print("charpoly of S, highest power first:", [str(c) for c in charpoly_exact(Sf)])
cp = charpoly_exact(Sf)
# divide by (lambda - 1)
q = [cp[0]]
for c in cp[1:-1]:
    q.append(c + q[-1])
print("charpoly of S / (lambda - 1):", [str(c) for c in q], " remainder", cp[-1] + q[-1])
print("charpoly of H:", [str(c) for c in charpoly_exact(Hf)])
print("spectral radius of H:", round(abs(by_modulus(np.linalg.eigvals(H))[0]), 4))
for dd in (0.5, 0.85, 0.95):
    e = by_modulus(np.linalg.eigvals(google(S, dd).T))
    print(f"d = {dd}: |lambda2(G)| = {abs(e[1]):.4f} = d * {abs(e[1]) / dd:.4f}")
w, V = np.linalg.eig(G.T)
i = int(np.argmin(np.abs(w - 1)))
x = np.real(V[:, i])
print("numpy eigenvector for eigenvalue 1 (unit length):", fmt(x))
print(f"sum of entries {x.sum():.4f}; divided by its sum:", fmt(x / x.sum()))
print("scaled so pi_D = 1:", fmt(x / x[3], 3))
# right eigenvector of S and G for eigenvalue 1 is the ones vector
print("S @ 1 =", S @ np.ones(N), " G @ 1 =", G @ np.ones(N))

section("Power iteration from the uniform start (d = 0.85)")
x = np.ones(N) / N
err0 = np.abs(x - pi).sum()
print("k   " + "  ".join(f"{n:>6}" for n in NAMES) + "   L1 error   ratio")
prev = err0
for k in range(0, 9):
    err = np.abs(x - pi).sum()
    ratio = "" if k == 0 else f"{err / prev:.3f}"
    print(f"{k:<3} " + "  ".join(f"{v:6.4f}" for v in x) + f"   {err:.5f}   {ratio}")
    prev = err
    x = x @ G
x, it = np.ones(N) / N, 0
while True:
    y = x @ G
    it += 1
    if np.abs(y - x).sum() < 1e-10:
        break
    x = y
print(f"stopping rule (L1 change < 1e-10) met at iteration {it}:", fmt(y))
l2 = abs(evG[1])
print(f"iterations for a 1e10 reduction at |lambda2| = {l2:.4f}: {math.log(1e-10) / math.log(l2):.1f}; "
      f"at d = 0.85: {math.log(1e-10) / math.log(d):.1f}")
# the d^k bound holds at every step, for several d
for dd in (0.5, 0.85, 0.95, 0.99):
    Gd = google(S, dd)
    pid = np.linalg.solve((np.eye(N) - dd * S).T, (1 - dd) / N * np.ones(N))
    x = np.ones(N) / N
    e0 = np.abs(x - pid).sum()
    ok = True
    for k in range(1, 200):
        x = x @ Gd
        ok &= np.abs(x - pid).sum() <= dd ** k * e0 + 1e-15
    print(f"d = {dd}: error_k <= d^k error_0 for k = 1..199: {ok}")

section("Sparse iteration with H equals iteration with G")
x = np.ones(N) / N
for _ in range(5):
    y1 = x @ G
    y2 = d * x @ H + (d * x @ a + 1 - d) / N
    assert np.allclose(y1, y2)
    x = y1
print("five steps agree")

section("Iterating with H alone: rank leaks out through the dangling page")
x = np.ones(N) / N
for k in range(0, 31):
    if k in (0, 1, 2, 3, 5, 10, 20, 30):
        print(f"k = {k}: total = {x.sum():.4f}  ", fmt(x))
    x = x @ H

section("Toy web 1: dangling page Z (X -> Y, Z; Y -> Z; Z none), no fixes")
toy1 = {"X": "YZ", "Y": "Z", "Z": ""}
H1 = link_matrix(toy1, "XYZ")
x = np.ones(3) / 3
for k in range(4):
    print(f"k = {k}:", fmt(x, 3), " total", round(x.sum(), 3))
    x = x @ H1
S1, _ = stochastic(H1)
print("with the dangling fix, S stationary:", fmt(np.linalg.solve(np.vstack([(S1.T - np.eye(3))[:2], np.ones(3)]), [0, 0, 1])))
pi1 = np.linalg.solve((np.eye(3) - d * S1).T, (1 - d) / 3 * np.ones(3))
print("with teleportation, d = 0.85:", fmt(pi1))

section("Toy web 2: spider trap {Z, W} (X -> Y; Y -> X, Z; Z -> W; W -> Z), no teleportation")
toy2 = {"X": "Y", "Y": "XZ", "Z": "W", "W": "Z"}
H2 = link_matrix(toy2, "XYZW")
x = np.ones(4) / 4
for k in range(0, 21):
    if k in (0, 1, 2, 3, 4, 5, 10, 20, 21):
        print(f"k = {k}:", fmt(x, 3), " trap total", round(x[2] + x[3], 4))
    x = x @ H2
print("k = 21:", fmt(x, 3))
pi2 = np.linalg.solve((np.eye(4) - d * H2).T, (1 - d) / 4 * np.ones(4))
print("with teleportation, d = 0.85:", fmt(pi2), " trap total", round(pi2[2] + pi2[3], 4))
print("eigenvalues of H2:", np.round(by_modulus(np.linalg.eigvals(H2.T)), 4))

section("Toy web 3: two traps (X -> Y, Z; Y <-> W; Z <-> V), the bound is attained")
toy3 = {"X": "YZ", "Y": "W", "W": "Y", "Z": "V", "V": "Z"}
H3 = link_matrix(toy3, "XYWZV")
for dd in (0.5, 0.85, 0.95):
    e = by_modulus(np.linalg.eigvals(google(H3, dd).T))
    print(f"d = {dd}: eigenvalues of G", np.round(e, 4))
print("eigenvalues of S:", np.round(by_modulus(np.linalg.eigvals(H3.T)), 4))
for start in ("uniform", "Y", "Z"):
    x = np.ones(5) / 5 if start == "uniform" else np.eye(5)["XYWZV".index(start)]
    for _ in range(400):
        x = 0.5 * (x + x @ H3)  # lazy walk, to average out the oscillation
    print(f"without teleportation, long-run share starting from {start}:", fmt(x, 3))

section("Two-page cycle without teleportation")
Cy = np.array([[0, 1], [1, 0.]])
x = np.array([1, 0.])
print([tuple(x := x @ Cy) for _ in range(4)])

section("Random surfer simulation: 30 runs of 100,000 steps, d = 0.85")
out = [[NAMES.index(p) for p in LINKS[q]] for q in NAMES]
shares = []
for seed in range(30):
    rng = np.random.default_rng(seed)
    page, visits = rng.integers(N), np.zeros(N)
    jumps = rng.random(100_000)
    picks = rng.random(100_000)
    tele = rng.integers(N, size=100_000)
    for s in range(100_000):
        visits[page] += 1
        if jumps[s] < d and out[page]:
            page = out[page][int(picks[s] * len(out[page]))]
        else:
            page = tele[s]
    shares.append(visits / visits.sum())
shares = np.array(shares)
med = np.median(shares, 0)
q1, q3 = np.percentile(shares, 25, 0), np.percentile(shares, 75, 0)
for i, n in enumerate(NAMES):
    print(f"{n}: median {med[i]:.4f}  IQR {q1[i]:.4f}-{q3[i]:.4f}  PageRank {pi[i]:.4f}")

section("Rank flow at the PageRank vector (d * pi_q / L(q) along each link)")
for q in NAMES:
    i = NAMES.index(q)
    if LINKS[q]:
        print(f"{q} sends {d * pi[i] / len(LINKS[q]):.4f} along each of {len(LINKS[q])} links")
    else:
        print(f"{q} (dangling) sends {d * pi[i] / N:.4f} to every page")
print("teleportation sends", (1 - d) / N, "to every page")

section("Linear system and its series")
direct = np.linalg.solve((np.eye(N) - d * S).T, (1 - d) / N * np.ones(N))
print("linear-system solution:", fmt(direct))
acc, term = np.zeros(N), (1 - d) / N * np.ones(N)
for k in range(400):
    acc += term
    term = d * term @ S
print("series sum:", fmt(acc))
y = np.linalg.solve((np.eye(N) - d * H).T, np.ones(N) / N)
print("x (I - dH) = (1/N) 1^T, normalized:", fmt(y / y.sum()))

section("Personalized PageRank (jumps and dangling pages both follow v)")
for target in "AD":
    v = np.array([1.0 if n == target else 0.0 for n in NAMES])
    y = np.linalg.solve((np.eye(N) - d * H).T, v)
    p = y / y.sum()
    Gv = d * (H + np.outer(a, v)) + (1 - d) * np.outer(np.ones(N), v)
    assert np.allclose(p @ Gv, p)
    print(f"teleporting only to {target}:", fmt(p, 3))

section("HITS on the same graph")
Adj = (H > 0).astype(float)
h = np.ones(N)
for _ in range(500):
    au = Adj.T @ h
    au /= au.sum()
    h = Adj @ au
    h /= h.sum()
print("authority:", fmt(au), " hub:", fmt(h))
print("exact: authority C = 1/sqrt3 =", 1 / math.sqrt(3), ", B = E = (3 - sqrt3)/6 =", (3 - math.sqrt(3)) / 6)
print("       hub A = B = (sqrt3 - 1)/2 =", (math.sqrt(3) - 1) / 2, ", D = 2 - sqrt3 =", 2 - math.sqrt(3))
print("A^T A =\n", Adj.T @ Adj)
print("eigenvalues of A^T A:", np.round(sorted(np.linalg.eigvals(Adj.T @ Adj).real, reverse=True), 4))

section("Markov chain: rows of G^k approach pi")
Gk = np.eye(N)
for k in range(1, 21):
    Gk = Gk @ G
    if k in (1, 2, 5, 10, 20):
        print(f"k = {k}: largest |(G^k)_qp - pi_p| = {np.abs(Gk - pi).max():.2e}; row D of G^k:", fmt(Gk[3]))
print("expected links followed between jumps, d/(1-d) =", round(d / (1 - d), 3))

section("Solving the five equations by hand, in units of t (= pi_D)")
# pi_B = t + .425 A; pi_E = t + .425 pi_B; pi_C = t + .425 A + .425 pi_B + .85 t; pi_A = t + .85 pi_C
B = (1, 0.425)                     # (coefficient of t, coefficient of pi_A)
E = (1 + 0.425 * B[0], 0.425 * B[1])
Cc = (1 + 0.425 * B[0] + 0.85, 0.425 + 0.425 * B[1])
print("pi_B =", B, " pi_E =", E, " pi_C =", Cc)
A_over_t = (1 + 0.85 * Cc[0]) / (1 - 0.85 * Cc[1])
print(f"pi_A = {1 + 0.85 * Cc[0]} t + {0.85 * Cc[1]} pi_A  ->  pi_A = {A_over_t:.4f} t")
vec = [A_over_t, B[0] + B[1] * A_over_t, Cc[0] + Cc[1] * A_over_t, 1.0, E[0] + E[1] * A_over_t]
print("in units of t:", fmt(vec), " sum", round(sum(vec), 4))
t = 1 / sum(vec)
print(f"t = 1 / {sum(vec):.4f} = {t:.4f};  check t = 0.03 + 0.17 pi_E = {0.03 + 0.17 * vec[4] * t:.4f}")
print("pi =", fmt([v * t for v in vec]))
