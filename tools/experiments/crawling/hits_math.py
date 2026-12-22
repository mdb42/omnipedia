"""Every number the site computes on the library page "HITS: Hubs and Authorities" (slug hits). Requires numpy.

The running example is the five-page web of the page "PageRank" (slug pagerank):
    A -> B, C    B -> C, E    C -> A    D -> C    E (no out-links)
Pages are numbered in the order A, B, C, D, E. M is the adjacency matrix: M[q, p] = 1 if q links to p.
Authority scores are a column vector x, hub scores y; one round is x <- M^T y, y <- M x, each rescaled.

Sections:
  1. the matrices M, M^T M (authority matrix) and M M^T (hub matrix), and their eigenvalues.
  2. the iteration from all ones, traced to convergence, against numpy's eigenvectors and the exact values.
  3. the rate of convergence, other starting vectors (seeded), and a start with no component along the
     principal eigenvector.
  4. the singular value decomposition of M.
  5. a repeated largest eigenvalue: two separate links.
  6. a tightly knit community against a larger, looser one; in-degree and SALSA on the same graph.
  7. SALSA on the five-page web.
  8. the worked problems.
  9. Worked problem 4: PageRank, hubs and authorities on a four-page graph (adapted from Manning, Raghavan and
     Schutze (2008), Exercise 21.22, with a new graph and teleport probability).

Run:  python hits_math.py
"""
import math

import numpy as np

np.set_printoptions(precision=4, suppress=True)

NAMES = "ABCDE"
LINKS = {"A": "BC", "B": "CE", "C": "A", "D": "C", "E": ""}
SEED = 0


def adjacency(links, names):
    M = np.zeros((len(names), len(names)))
    for q, targets in links.items():
        for p in targets:
            M[names.index(q), names.index(p)] = 1
    return M


def hits(M, rounds, y0=None, scale=np.sum):
    """Kleinberg's Iterate: authorities from hubs, then hubs from the new authorities, rescaled each time.
    Returns the list of (x, y) after each round. scale: np.sum (scores sum to 1) or np.linalg.norm (unit length)."""
    y = np.ones(M.shape[0]) if y0 is None else np.array(y0, float)
    out = []
    for _ in range(rounds):
        x = M.T @ y
        x = x / scale(x)
        y = M @ x
        y = y / scale(y)
        out.append((x, y))
    return out


def hits_hub_first(M, rounds):
    """The order of Manning, Raghavan and Schutze (2008, Equation 21.8): hubs from the authorities (all ones at the
    start), then authorities from the new hubs, each scaled to sum to 1. Returns the list of (x, y) after each round."""
    x = np.ones(M.shape[0])
    out = []
    for _ in range(rounds):
        y = M @ x
        y = y / y.sum()
        x = M.T @ y
        x = x / x.sum()
        out.append((x, y))
    return out


def top_eigvec(B):
    """Eigenvalues (descending) and the unit eigenvector of the largest one, made nonnegative, for symmetric B."""
    w, V = np.linalg.eigh(B)
    v = V[:, -1]
    v = v if v.sum() >= 0 else -v
    return w[::-1], v


def salsa_authority(M, steps=2000):
    """SALSA's authority chain started from the uniform distribution over pages with at least one in-link.
    One step: back along a random in-link to a hub, then forward along a random out-link of that hub."""
    indeg, outdeg = M.sum(0), M.sum(1)
    auth = indeg > 0
    Wr = np.divide(M, outdeg[:, None], out=np.zeros_like(M), where=outdeg[:, None] > 0)   # rows of M sum to 1
    Wc = np.divide(M, indeg[None, :], out=np.zeros_like(M), where=indeg[None, :] > 0)     # columns sum to 1
    P = (Wc.T @ Wr)[np.ix_(auth, auth)]                                                    # authority to authority
    assert np.allclose(P.sum(1), 1)
    x = np.ones(auth.sum()) / auth.sum()
    for _ in range(steps):
        x = x @ P
    full = np.zeros(M.shape[0])
    full[auth] = x
    return full, P


def fmt(v, p=4):
    return "(" + ", ".join(f"{x:.{p}f}" for x in v) + ")"


def section(title):
    print("\n== " + title)


if __name__ == "__main__":
    M = adjacency(LINKS, NAMES)
    N = len(NAMES)
    r3 = math.sqrt(3)

    section("1. Matrices")
    AtA, AAt = M.T @ M, M @ M.T
    print("M =\n", M)
    print("M^T M (entry p, p': pages linking to both) =\n", AtA)
    print("M M^T (entry q, q': pages both link to) =\n", AAt)
    wa, va = top_eigvec(AtA)
    wh, vh = top_eigvec(AAt)
    print("eigenvalues of M^T M:", np.round(wa, 4))
    print("eigenvalues of M M^T:", np.round(wh, 4))
    assert np.allclose(wa, [2 + r3, 1, 1, 2 - r3, 0]) and np.allclose(wh, [2 + r3, 1, 1, 2 - r3, 0])
    assert np.allclose(np.diag(AtA), M.sum(0)) and np.allclose(np.diag(AAt), M.sum(1))    # in- and out-degrees
    assert AtA.tolist() == [[1, 0, 0, 0, 0], [0, 1, 1, 0, 0], [0, 1, 3, 0, 1], [0, 0, 0, 0, 0], [0, 0, 1, 0, 1]]
    assert AAt.tolist() == [[2, 1, 0, 1, 0], [1, 2, 0, 1, 0], [0, 0, 1, 0, 0], [1, 1, 0, 1, 0], [0, 0, 0, 0, 0]]

    section("2. The iteration from all ones (scores scaled to sum to 1)")
    trace = hits(M, 30)
    exact_x = np.array([0, (3 - r3) / 6, 1 / r3, 0, (3 - r3) / 6])
    exact_y = np.array([(r3 - 1) / 2, (r3 - 1) / 2, 0, 2 - r3, 0])
    # the first round, unscaled: authorities are in-degrees, hubs are sums of the in-degrees of the pages linked to
    x1 = M.T @ np.ones(N)
    y1 = M @ x1
    print("round 1 before scaling: authority", x1, " hub", y1)
    assert x1.tolist() == [1, 1, 3, 0, 1] and y1.tolist() == [4, 4, 1, 3, 0]
    print("k   authority A..E                               hub A..E                                     L1 error (auth)")
    for k in (1, 2, 3, 4, 5, 6, 8, 10, 20):
        x, y = trace[k - 1]
        print(f"{k:<3} {fmt(x)}  {fmt(y)}  {np.abs(x - exact_x).sum():.2e}")
    print("exact:", fmt(exact_x), fmt(exact_y))
    print("numpy eigenvectors scaled to sum 1:", fmt(va / va.sum()), fmt(vh / vh.sum()))
    assert np.allclose(va / va.sum(), exact_x) and np.allclose(vh / vh.sum(), exact_y)
    assert np.allclose(trace[-1][0], exact_x, atol=1e-12) and np.allclose(trace[-1][1], exact_y, atol=1e-12)
    assert [round(v, 4) for v in exact_x] == [0, 0.2113, 0.5774, 0, 0.2113]
    assert [round(v, 4) for v in exact_y] == [0.366, 0.366, 0, 0.2679, 0]
    rows = {k: ([round(v, 4) for v in trace[k - 1][0]], [round(v, 4) for v in trace[k - 1][1]]) for k in (1, 2, 3, 4, 5, 6, 20)}
    assert rows[1] == ([0.1667, 0.1667, 0.5, 0.0, 0.1667], [0.3333, 0.3333, 0.0833, 0.25, 0.0])
    assert rows[2] == ([0.05, 0.2, 0.55, 0.0, 0.2], [0.3571, 0.3571, 0.0238, 0.2619, 0.0])
    assert rows[3] == ([0.0139, 0.2083, 0.5694, 0.0, 0.2083], [0.3636, 0.3636, 0.0065, 0.2662, 0.0])
    assert rows[4] == ([0.0038, 0.2105, 0.5752, 0.0, 0.2105], [0.3654, 0.3654, 0.0017, 0.2675, 0.0])
    assert rows[5] == ([0.001, 0.2111, 0.5768, 0.0, 0.2111], [0.3659, 0.3659, 0.0005, 0.2678, 0.0])
    assert rows[6] == ([0.0003, 0.2113, 0.5772, 0.0, 0.2113], [0.366, 0.366, 0.0001, 0.2679, 0.0])
    assert rows[20] == ([0.0, 0.2113, 0.5774, 0.0, 0.2113], [0.366, 0.366, 0.0, 0.2679, 0.0])
    # the error column of the page's table, as printed there
    err = {k: float(np.abs(trace[k - 1][0] - exact_x).sum()) for k in (1, 2, 3, 4, 5, 6, 20)}
    assert (round(err[1], 2), round(err[2], 2), round(err[3], 3), round(err[4], 4), round(err[5], 4), round(err[6], 5)) == (0.33, 0.1, 0.028, 0.0075, 0.002, 0.00054)
    assert round(err[20] * 1e12) == 5
    # the opening's headline: C's authority 0.5774 with scores summing to 1, 0.8881 at unit length
    assert round(exact_x[2], 4) == 0.5774 and round(float(va[2]), 4) == 0.8881
    # unit-length scaling gives the same directions
    tn = hits(M, 30, scale=np.linalg.norm)
    assert np.allclose(tn[-1][0], va) and np.allclose(tn[-1][1], vh)
    print("unit-length authority vector:", fmt(va), " hub vector:", fmt(vh))

    section("3. Rate of convergence and other starting vectors")
    errs = [np.abs(x - exact_x).sum() for x, _ in trace[:12]]
    ratios = [errs[i + 1] / errs[i] for i in range(8)]
    print("ratio of successive authority errors:", np.round(ratios, 4), " lambda_2/lambda_1 =", round(1 / (2 + r3), 4))
    assert [round(float(r), 3) for r in ratios[:5]] == [0.3, 0.278, 0.271, 0.269, 0.268]
    assert abs(ratios[-1] - 1 / (2 + r3)) < 2e-3 and round(1 / (2 + r3), 4) == 0.2679 and abs(1 / (2 + r3) - (2 - r3)) < 1e-12
    rng = np.random.default_rng(SEED)
    for _ in range(30):                                   # 30 random positive starting hub vectors
        y0 = rng.random(N) + 0.01
        x, y = hits(M, 60, y0=y0)[-1]
        assert np.allclose(x, exact_x, atol=1e-10) and np.allclose(y, exact_y, atol=1e-10)
    print("30 random positive starts all reach the same limit")
    # a start with no component along the principal hub vector: the hub vector (0, 0, 1, 0, 0), page C alone
    x, y = hits(M, 60, y0=[0, 0, 1, 0, 0])[-1]
    print("start with hub weight on C only: authority", fmt(x), " hub", fmt(y))
    assert np.allclose(x, [1, 0, 0, 0, 0]) and np.allclose(y, [0, 0, 1, 0, 0])
    assert abs(np.dot([0, 0, 1, 0, 0], vh)) < 1e-12

    section("4. Singular value decomposition of M")
    U, s, Vt = np.linalg.svd(M)
    print("singular values:", np.round(s, 4), " squares:", np.round(s ** 2, 4))
    assert np.allclose(s ** 2, [2 + r3, 1, 1, 2 - r3, 0])
    u1 = U[:, 0] * np.sign(U[:, 0].sum()); v1 = Vt[0] * np.sign(Vt[0].sum())
    assert np.allclose(u1, vh) and np.allclose(v1, va)
    assert np.allclose(M @ va, s[0] * vh) and np.allclose(M.T @ vh, s[0] * va)
    print(f"sigma_1 = {s[0]:.4f} = sqrt(2 + sqrt 3); M v1 = sigma_1 u1 and M^T u1 = sigma_1 v1 hold")
    assert [round(float(v), 4) for v in s] == [1.9319, 1, 1, 0.5176, 0]

    section("5. A repeated largest eigenvalue: X -> Y and Z -> W")
    M2 = adjacency({"X": "Y", "Y": "", "Z": "W", "W": ""}, "XYZW")
    print("eigenvalues of M^T M:", np.round(top_eigvec(M2.T @ M2)[0], 4))
    for y0 in ([1, 1, 1, 1], [3, 1, 1, 1], [1, 0, 9, 0]):
        x, y = hits(M2, 50, y0=y0)[-1]
        print(f"  start hub {y0}: authority {fmt(x, 3)}, hub {fmt(y, 3)}")
    assert np.allclose(hits(M2, 50)[-1][0], [0, 0.5, 0, 0.5])
    assert np.allclose(hits(M2, 50, y0=[3, 1, 1, 1])[-1][0], [0, 0.75, 0, 0.25])
    assert np.allclose(hits(M2, 50, y0=[1, 0, 9, 0])[-1][0], [0, 0.1, 0, 0.9])

    section("6. A tightly knit community against a larger, looser one")
    # community y: hubs h1..h3 each link to all of a1..a3 (9 links)
    # community z: hubs g1..g6 all link to b1, and g1,g2 -> b2, g3,g4 -> b3, g5,g6 -> b4 (12 links)
    names = ["h1", "h2", "h3", "g1", "g2", "g3", "g4", "g5", "g6", "a1", "a2", "a3", "b1", "b2", "b3", "b4"]
    links = {h: ["a1", "a2", "a3"] for h in ("h1", "h2", "h3")}
    for i, g in enumerate(["g1", "g2", "g3", "g4", "g5", "g6"]):
        links[g] = ["b1", f"b{2 + i // 2}"]
    Mt = np.zeros((16, 16))
    for q, ts in links.items():
        for p in ts:
            Mt[names.index(q), names.index(p)] = 1
    wt, _ = top_eigvec(Mt.T @ Mt)
    print("largest eigenvalues of M^T M:", np.round(wt[:4], 4))
    assert np.allclose(wt[:2], [9, 8])
    xt, yt = hits(Mt, 400)[-1]
    indeg = Mt.sum(0)
    sal, _ = salsa_authority(Mt)
    print("page   in-degree  HITS authority  SALSA authority")
    for nm in names[9:]:
        i = names.index(nm)
        print(f"  {nm}      {indeg[i]:.0f}        {xt[i]:.4f}          {sal[i]:.4f}")
    assert np.allclose(xt[9:12], 1 / 3, atol=1e-9) and np.allclose(xt[12:], 0, atol=1e-9)
    assert np.allclose(sal[9:12], 1 / 7) and np.allclose(sal[12], 2 / 7) and np.allclose(sal[13:], 2 / 21)
    assert indeg[9:].tolist() == [3, 3, 3, 6, 2, 2, 2]
    for k in (1, 5, 20, 50):
        x, _ = hits(Mt, k)[-1]
        print(f"  after {k:2d} rounds: authority of a1 {x[9]:.4f}, of b1 {x[12]:.4f}; community z holds {x[12:].sum():.4f}")
    x1t = hits(Mt, 1)[-1][0]
    assert round(x1t[12], 4) == 0.2857 and round(x1t[9], 4) == 0.1429 and round(hits(Mt, 20)[-1][0][12:].sum(), 3) == 0.125
    x5t, x50t = hits(Mt, 5)[-1][0], hits(Mt, 50)[-1][0]
    assert (round(x5t[9], 3), round(x5t[12], 3), round(x5t[12:].sum(), 3)) == (0.182, 0.227, 0.454)
    assert (round(x50t[9], 3), round(x50t[12], 3), round(x50t[12:].sum(), 3)) == (0.332, 0.002, 0.004)
    # the leader under each update order: authority first (this page and Kleinberg) and hub first (Equation 21.8)
    af = [x for x, _ in hits(Mt, 12)]
    hf = [x for x, _ in hits_hub_first(Mt, 12)]
    lead_af = next(k + 1 for k in range(12) if all(af[j][9] > af[j][12] for j in range(k, 12)))
    lead_hf = next(k + 1 for k in range(12) if all(hf[j][9] > hf[j][12] for j in range(k, 12)))
    print(f"  a1 leads b1 from round {lead_af} (authority first) and from round {lead_hf} (hub first)")
    print(f"  round 5, hub first: a1 {hf[4][9]:.4f}, b1 {hf[4][12]:.4f}; round 4, hub first: a1 {hf[3][9]:.4f}, b1 {hf[3][12]:.4f}")
    print(f"  round 6, authority first: a1 {af[5][9]:.4f}, b1 {af[5][12]:.4f}; round 7: a1 {af[6][9]:.4f}, b1 {af[6][12]:.4f}")
    assert lead_af == 7 and lead_hf == 4
    assert (round(hf[4][9], 3), round(hf[4][12], 3)) == (0.214, 0.178)
    assert af[5][12] > af[5][9]
    # the share of community 2 relative to community 1 falls by the eigenvalue ratio 8/9 each round
    rel = [hits(Mt, k)[-1][0][12:].sum() / hits(Mt, k)[-1][0][9:12].sum() for k in (1, 5, 6, 30, 31)]
    print('  share of community 2 / share of community 1 after rounds 1, 5:', round(rel[0], 4), round(rel[1], 4))
    assert abs(rel[1] / rel[0] - (8 / 9) ** 4) < 1e-9 and abs(rel[2] / rel[1] - 8 / 9) < 1e-9 and abs(rel[4] / rel[3] - 8 / 9) < 1e-9

    section("7. SALSA on the five-page web")
    s5, P5 = salsa_authority(M)
    print("authority chain over the pages with in-links (A, B, C, E):\n", P5)
    print("SALSA authority:", fmt(s5), " in-degrees:", M.sum(0))
    assert np.allclose(s5, [0.25, 0.15, 0.45, 0, 0.15])
    assert np.allclose(P5, [[1, 0, 0, 0], [0, 1 / 2, 1 / 2, 0], [0, 1 / 6, 2 / 3, 1 / 6], [0, 0, 1 / 2, 1 / 2]])

    section("8. Worked problems")
    # Exercise 21.19: one iteration from all ones
    print("in-degrees", M.sum(0), "out-degrees", M.sum(1), "; hubs after a sequential round", M @ (M.T @ np.ones(N)))
    # the order of Manning, Raghavan and Schutze (2008, Equation 21.8): hubs first, then authorities from the new hub scores
    y_first = M @ np.ones(N); x_after = M.T @ y_first
    print("hub-first round: hubs", y_first, " authorities", x_after)
    assert y_first.tolist() == [2, 2, 1, 1, 0] and x_after.tolist() == [1, 2, 5, 0, 2]
    # and that order reaches the same limits
    yy = np.ones(N)
    for _ in range(60):
        yy = M @ np.ones(N) if _ == 0 else M @ xx
        yy = yy / yy.sum(); xx = M.T @ yy; xx = xx / xx.sum()
    assert np.allclose(xx, exact_x, atol=1e-10) and np.allclose(yy, exact_y, atol=1e-10)
    assert M.sum(0).tolist() == [1, 1, 3, 0, 1] and M.sum(1).tolist() == [2, 2, 1, 1, 0]
    # Exercise 21.21: the principal eigenvalues of M M^T and M^T M are equal (random 0/1 matrices, seeded)
    for _ in range(200):
        R = (rng.random((6, 6)) < 0.3).astype(float)
        e1 = np.linalg.eigvalsh(R.T @ R); e2 = np.linalg.eigvalsh(R @ R.T)
        assert np.allclose(e1, e2) and abs(e1[-1] - np.linalg.svd(R, compute_uv=False)[0] ** 2) < 1e-9
    print("200 random 6 x 6 link matrices: M^T M and M M^T have the same eigenvalues, the largest being sigma_1^2")
    # a three-link graph by hand: P -> R, Q -> R, Q -> S
    M3 = adjacency({"P": "R", "Q": "RS", "R": "", "S": ""}, "PQRS")
    w3, v3 = top_eigvec(M3.T @ M3)
    _, u3 = top_eigvec(M3 @ M3.T)
    phi = (1 + math.sqrt(5)) / 2
    print("three-link graph: eigenvalues of M^T M", np.round(w3, 4), " authority", fmt(v3 / v3.sum()), " hub", fmt(u3 / u3.sum()))
    assert np.allclose(w3[:2], [phi ** 2, 2 - phi]) and round(phi ** 2, 4) == 2.618 and round(2 - phi, 4) == 0.382
    assert np.allclose(v3 / v3.sum(), [0, 0, phi / (1 + phi), 1 / (1 + phi)])
    assert np.allclose(u3 / u3.sum(), [1 / (1 + phi), phi / (1 + phi), 0, 0])
    assert [round(v, 3) for v in v3 / v3.sum()] == [0, 0, 0.618, 0.382]
    t3 = hits(M3, 6)
    for k in (1, 2, 3, 4):
        print(f"  round {k}: authority (R, S) = ({t3[k - 1][0][2]:.4f}, {t3[k - 1][0][3]:.4f}), hub (P, Q) = ({t3[k - 1][1][0]:.4f}, {t3[k - 1][1][1]:.4f})")
    assert [round(t3[k][0][2], 4) for k in range(4)] == [0.6667, 0.625, 0.619, 0.6182]
    assert [round(t3[k][1][1], 4) for k in range(4)] == [0.6, 0.6154, 0.6176, 0.618]
    e3 = [abs(t3[k][0][2] - phi / (1 + phi)) for k in range(6)]
    print('  ratios of successive errors of x_R:', [round(float(e3[k + 1] / e3[k]), 4) for k in range(5)], ' lambda_2/lambda_1 =', round(w3[1] / w3[0], 4))
    assert all(abs(e3[k + 1] / e3[k] - w3[1] / w3[0]) < 5e-3 for k in range(4)) and abs(e3[5] / e3[4] - w3[1] / w3[0]) < 1e-4 and round(w3[1] / w3[0], 3) == 0.146
    # PageRank of the five-page web, for the comparison table (d = 0.85, dangling page repaired)
    H = M / np.where(M.sum(1, keepdims=True) == 0, 1, M.sum(1, keepdims=True))
    S = H + np.outer(M.sum(1) == 0, np.ones(N) / N)
    pr = np.linalg.solve((np.eye(N) - 0.85 * S).T, 0.15 / N * np.ones(N))
    print("PageRank:", fmt(pr), " HITS authority:", fmt(exact_x), " SALSA authority:", fmt(s5))
    assert [round(v, 4) for v in pr] == [0.3171, 0.1872, 0.3113, 0.0524, 0.132]

    section("9. Worked problem 4: d4 -> d1, d1 -> d2, d1 -> d3, d2 -> d3, d3 -> d2, teleport probability 0.2")
    from fractions import Fraction as Fr
    Mx = adjacency({"1": "23", "2": "3", "3": "2", "4": "1"}, "1234")
    al = 0.2                                    # teleport probability; damping factor d = 0.8; no page is dangling
    Px = (1 - al) * Mx / Mx.sum(1, keepdims=True) + al / 4
    prx = np.linalg.solve(np.vstack([(Px.T - np.eye(4))[:3], np.ones(4)]), [0, 0, 0, 1])
    print("PageRank (d1..d4):", fmt(prx))
    assert np.allclose(prx, [0.09, 0.43, 0.43, 0.05]) and np.allclose(prx @ Px, prx)
    p4 = Fr(1, 20); p1 = Fr(1, 20) + Fr(4, 5) * p4; p2 = (1 - p4 - p1) / 2
    assert (p4, p1, p2) == (Fr(1, 20), Fr(9, 100), Fr(43, 100))
    assert Fr(1, 20) + Fr(4, 5) * (p1 / 2 + p2) == p2 and p1 / 2 + p2 == Fr(475, 1000)       # the balance at d2
    AtAx, AAtx = Mx.T @ Mx, Mx @ Mx.T
    print("M^T M =", AtAx.tolist(), " M M^T =", AAtx.tolist())
    assert AtAx.tolist() == [[1, 0, 0, 0], [0, 2, 1, 0], [0, 1, 2, 0], [0, 0, 0, 0]]
    assert AAtx.tolist() == [[2, 1, 1, 0], [1, 1, 0, 0], [1, 0, 1, 0], [0, 0, 0, 1]]
    wxa, vxa = top_eigvec(AtAx)
    wxh, vxh = top_eigvec(AAtx)
    print("eigenvalues:", np.round(wxa, 4), np.round(wxh, 4))
    assert np.allclose(wxa, [3, 1, 1, 0]) and np.allclose(wxh, [3, 1, 1, 0])
    print("authority, largest = 1:", fmt(vxa / vxa.max()), " hub, largest = 1:", fmt(vxh / vxh.max()))
    print("authority, sum = 1:", fmt(vxa / vxa.sum()), " hub, sum = 1:", fmt(vxh / vxh.sum()))
    assert np.allclose(vxa / vxa.max(), [0, 1, 1, 0]) and np.allclose(vxh / vxh.max(), [1, 0.5, 0.5, 0])
    assert np.allclose(vxa / vxa.sum(), [0, 0.5, 0.5, 0]) and np.allclose(vxh / vxh.sum(), [0.5, 0.25, 0.25, 0])
    assert np.allclose(Mx @ (vxa / vxa.max()), [2, 1, 1, 0])
    tx = hits(Mx, 40, scale=np.max)
    assert np.allclose(tx[-1][0], [0, 1, 1, 0]) and np.allclose(tx[-1][1], [1, 0.5, 0.5, 0])
    print("round 1, largest = 1:", fmt(tx[0][0]), fmt(tx[0][1]))
    assert np.allclose(tx[0][0], [0.5, 1, 1, 0]) and np.allclose(tx[0][1], [1, 0.5, 0.5, 0.25])
    d1 = [float(tx[k][0][0]) for k in range(4)]
    print("authority of d1 after rounds 1-4:", [round(v, 4) for v in d1])
    assert [round(v, 4) for v in d1[1:]] == [0.1667, 0.0556, 0.0185]
    assert all(abs(d1[k + 1] / d1[k] - 1 / 3) < 1e-12 for k in range(3))
    print("\nall asserts passed")
