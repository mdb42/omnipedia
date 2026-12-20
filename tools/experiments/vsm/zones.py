"""Worked examples for Zones and Weighted Zone Scoring (/library/zones-and-weighted-zone-scoring).

1. ZoneScore: two-term query over postings that record zones (Manning, Raghavan and Schutze
   2008, Figure 6.4), weights author 0.2, title 0.3, body 0.5.
2. Learning one weight g from ten judged examples: the closed form, the error curve, and the
   same answer as a regression through the origin.
3. Learning three zone weights (summing to 1) by least squares.

No randomness. Run:  python zones.py
"""
from fractions import Fraction

import numpy as np

ZONES = ['author', 'title', 'body']
G = {'author': 0.2, 'title': 0.3, 'body': 0.5}

# postings: term -> [(doc, set of zones)], sorted by doc
POST = {
    'william': [(1, {'author', 'title'}), (2, {'author'}), (3, {'title', 'body'}), (4, {'body'}),
                (5, {'author', 'body'})],
    'shakespeare': [(1, {'title', 'body'}), (2, {'author', 'body'}), (3, {'title', 'body'}), (5, {'body'}),
                    (6, {'title'})],
}


def zone_score(t1, t2):
    """Intersect the two postings lists; a zone matches when both terms occur in it."""
    p1, p2 = POST[t1], POST[t2]
    i = j = 0
    rows = []
    while i < len(p1) and j < len(p2):
        (d1, z1), (d2, z2) = p1[i], p2[j]
        if d1 == d2:
            both = z1 & z2
            rows.append((d1, sorted(z1), sorted(z2), [z for z in ZONES if z in both],
                         sum(G[z] for z in both)))
            i += 1
            j += 1
        elif d1 < d2:
            i += 1
        else:
            j += 1
    return rows


# Ten training examples for one weight (s_T, s_B, relevant, count), as in the article.
TRAIN2 = [(1, 1, 1, 2), (1, 0, 1, 2), (1, 0, 0, 1), (0, 1, 1, 1), (0, 1, 0, 3), (0, 0, 0, 1)]


def error(g, train=TRAIN2):
    return sum(n * (r - (g * sT + (1 - g) * sB)) ** 2 for sT, sB, r, n in train)


def closed_form(train=TRAIN2):
    n10r = sum(n for sT, sB, r, n in train if (sT, sB, r) == (1, 0, 1))
    n10n = sum(n for sT, sB, r, n in train if (sT, sB, r) == (1, 0, 0))
    n01r = sum(n for sT, sB, r, n in train if (sT, sB, r) == (0, 1, 1))
    n01n = sum(n for sT, sB, r, n in train if (sT, sB, r) == (0, 1, 0))
    return Fraction(n10r + n01n, n10r + n10n + n01r + n01n), (n10r, n10n, n01r, n01n)


def regression_one(train=TRAIN2):
    """Fit y = g x through the origin, with x = s_T - s_B and y = r - s_B."""
    sxy = sum(n * (sT - sB) * (r - sB) for sT, sB, r, n in train)
    sxx = sum(n * (sT - sB) ** 2 for sT, sB, r, n in train)
    return Fraction(sxy, sxx), sxy, sxx


# Three zones: (s_author, s_title, s_body, relevant, count)
TRAIN3 = [
    (1, 1, 1, 1, 2),
    (0, 1, 1, 1, 3),
    (0, 1, 0, 1, 2),
    (0, 1, 0, 0, 1),
    (0, 0, 1, 1, 2),
    (0, 0, 1, 0, 4),
    (1, 0, 0, 1, 1),
    (1, 0, 0, 0, 2),
    (1, 0, 1, 0, 1),
    (0, 0, 0, 0, 2),
]


def fit_three(train=TRAIN3):
    """Minimize sum (r - gA sA - gT sT - (1 - gA - gT) sB)^2: regression of r - sB on (sA - sB, sT - sB)."""
    X, y, w = [], [], []
    for sA, sT, sB, r, n in train:
        X.append([sA - sB, sT - sB])
        y.append(r - sB)
        w.append(n)
    X, y, w = np.array(X, float), np.array(y, float), np.array(w, float)
    XtX = X.T @ (w[:, None] * X)
    Xty = X.T @ (w * y)
    gA, gT = np.linalg.solve(XtX, Xty)
    return gA, gT, 1 - gA - gT, XtX, Xty


def sse3(g, train=TRAIN3):
    return sum(n * (r - g[0] * sA - g[1] * sT - g[2] * sB) ** 2 for sA, sT, sB, r, n in train)


def main():
    print('## ZoneScore, query william shakespeare')
    ranked = sorted(zone_score('william', 'shakespeare'), key=lambda x: (-x[4], x[0]))
    for d, z1, z2, both, s in ranked:
        print(f'  doc {d}: william {z1}, shakespeare {z2}, both in {both}, score {s:.1f}')
    assert [d for d, *_ in ranked] == [3, 5, 1, 2]
    assert {d: round(s, 10) for d, _, _, _, s in ranked} == {3: 0.8, 5: 0.5, 1: 0.3, 2: 0.2}
    assert {d: b for d, _, _, b, _ in ranked} == {1: ['title'], 2: ['author'], 3: ['title', 'body'], 5: ['body']}

    print('\n## One weight')
    g, n = closed_form()
    print('  counts n10r, n10n, n01r, n01n =', n, ' g =', g, f'= {float(g):.3f}')
    assert n == (2, 1, 1, 3) and g == Fraction(5, 7)
    gr, sxy, sxx = regression_one()
    assert (gr, sxy, sxx) == (Fraction(5, 7), 5, 7)
    assert [f'{error(x):.3f}' for x in [0, 0.25, 0.5, float(g), 0.75, 1]] == \
        ['5.000', '2.938', '1.750', '1.429', '1.438', '2.000']
    assert error(g) == Fraction(10, 7)
    print(f'  regression through origin: sum xy = {sxy}, sum x^2 = {sxx}, g = {gr}')
    for x in [0, 0.25, 0.5, float(g), 0.75, 1]:
        print(f'  eps({x:.3f}) = {error(x):.3f}')
    print(f'  constant part (examples where both or neither zone matches): {error(0) - error(0, [t for t in TRAIN2 if t[0] != t[1]]):.3f}')
    a = sum(nn for sT, sB, r, nn in TRAIN2 if (sT, sB, r) in [(1, 0, 1), (0, 1, 0)])
    b = sum(nn for sT, sB, r, nn in TRAIN2 if (sT, sB, r) in [(1, 0, 0), (0, 1, 1)])
    print(f'  eps(g) = {a}(1-g)^2 + {b} g^2 + const; second derivative 2*({a}+{b}) = {2 * (a + b)} > 0')
    assert error(0) - error(0, [t for t in TRAIN2 if t[0] != t[1]]) == 0 and (a, b) == (5, 2) and 2 * (a + b) == 14
    scored = {(sT, sB): float(g) * sT + (1 - float(g)) * sB for sT, sB in [(1, 1), (1, 0), (0, 1), (0, 0)]}
    print('  learned scores by match pattern:', {k: round(v, 3) for k, v in scored.items()})
    # check question: what one more relevant title-only example does to g
    for extra in [(1, 0, 1, 1)]:
        g2, _ = closed_form(TRAIN2 + [extra])
        print(f'  with one more example {extra[:3]}: g = {g2} = {float(g2):.3f}')
        assert g2 == Fraction(3, 4)

    print('\n## Three weights')
    gA, gT, gB, XtX, Xty = fit_three()
    print('  examples:', sum(t[-1] for t in TRAIN3))
    print('  normal equations X^T W X =', XtX.tolist(), ' X^T W y =', Xty.tolist())
    print(f'  gA = {gA:.4f}, gT = {gT:.4f}, gB = {gB:.4f}')
    print(f'  SSE learned {sse3((gA, gT, gB)):.4f}; Example 6.1 weights 0.2/0.3/0.5: {sse3((0.2, 0.3, 0.5)):.4f}; '
          f'equal thirds: {sse3((1 / 3, 1 / 3, 1 / 3)):.4f}')
    assert [f'{sse3(w):.3f}' for w in ((gA, gT, gB), (0.2, 0.3, 0.5), (1 / 3, 1 / 3, 1 / 3))] == \
        ['3.024', '3.900', '3.778']
    # brute-force check on a grid of the simplex
    best = min(((sse3((a, b, 1 - a - b)), a, b) for a in np.linspace(0, 1, 201) for b in np.linspace(0, 1, 201)
                if a + b <= 1 + 1e-12))
    print(f'  grid search over the simplex (step 0.005): min SSE {best[0]:.4f} at gA {best[1]:.3f}, gT {best[2]:.3f}')
    assert f'{best[0]:.3f}' == '3.024'
    for sA, sT, sB, r, n in TRAIN3:
        print(f'   pattern A{sA} T{sT} B{sB} rel {r} x{n}: score {gA * sA + gT * sT + gB * sB:.3f}')


# Thirteen examples (s_author, s_title, s_body, relevant, count) for which unconstrained least
# squares gives the author zone a negative weight.
TRAIN_NEG = [(1, 0, 0, 0, 3), (0, 1, 0, 1, 3), (0, 1, 0, 0, 1), (0, 0, 1, 1, 1), (0, 0, 1, 0, 2),
             (1, 0, 1, 0, 2), (1, 1, 0, 1, 1)]

# Fifteen examples (s_T, s_B, relevant, count) for the worked problem on one weight.
TRAIN_WP = [(1, 1, 1, 3), (1, 1, 0, 1), (1, 0, 1, 1), (1, 0, 0, 3), (0, 1, 1, 4), (0, 1, 0, 1), (0, 0, 0, 2)]


def reference_pass():
    print('\n== Reference pass')
    print('# the normal equations of the three-zone example, row by row')
    tot = [0, 0, 0, 0, 0]
    for sA, sT, sB, r, n in TRAIN3:
        x1, x2, y = sA - sB, sT - sB, r - sB
        parts = [n * x1 * x1, n * x1 * x2, n * x2 * x2, n * x1 * y, n * x2 * y]
        tot = [a + b for a, b in zip(tot, parts)]
        print(f'  A{sA} T{sT} B{sB} rel {r} x{n}: x1 {x1:2d} x2 {x2:2d} y {y:2d} | n x1^2 {parts[0]}, n x1 x2 {parts[1]}, '
              f'n x2^2 {parts[2]}, n x1 y {parts[3]}, n x2 y {parts[4]}')
    print('  column sums:', tot)
    assert tot == [12, 6, 10, 5, 7]
    # Cramer's rule on the sums just built, against the article's fractions and the numpy fit
    a11, a12, a22, b1, b2 = tot
    det = a11 * a22 - a12 * a12
    cA, cT = Fraction(b1 * a22 - a12 * b2, det), Fraction(a11 * b2 - a12 * b1, det)
    assert det == 84 and (cA, cT, 1 - cA - cT) == (Fraction(2, 21), Fraction(9, 14), Fraction(11, 42))
    nA, nT, nB, _, _ = fit_three()
    assert abs(nA - cA) < 1e-12 and abs(nT - cT) < 1e-12 and abs(nB - (1 - cA - cT)) < 1e-12

    print('# a group given one score c: sum (r - c)^2 is smallest at the fraction relevant')
    for k, m in ((2, 3), (1, 4)):                     # k relevant of m, as in the two-zone example
        p = Fraction(k, m)
        err = lambda c: k * (1 - c) ** 2 + (m - k) * c ** 2          # noqa: E731
        # err(c) = m (c - p)^2 + m p (1 - p), so the minimum is at c = p
        for c in (Fraction(0), Fraction(1, 4), Fraction(1, 2), Fraction(3, 4), Fraction(1)):
            assert err(c) == m * (c - p) ** 2 + m * p * (1 - p)
        print(f'  {k} of {m}: minimum at c = {p}, error there {err(p)} = {float(err(p)):.3f}')
    # the learned g is the average of the two groups' wishes (g = 2/3 and 1 - g = 1/4), weighted
    # by group size, computed here from the ten training examples
    t_only = [(r, n) for sT, sB, r, n in TRAIN2 if (sT, sB) == (1, 0)]
    b_only = [(r, n) for sT, sB, r, n in TRAIN2 if (sT, sB) == (0, 1)]
    mt, mb = sum(n for _, n in t_only), sum(n for _, n in b_only)
    wish_t = Fraction(sum(r * n for r, n in t_only), mt)
    wish_b = 1 - Fraction(sum(r * n for r, n in b_only), mb)
    assert (mt, mb, wish_t, wish_b) == (3, 4, Fraction(2, 3), Fraction(3, 4))
    assert (mt * wish_t + mb * wish_b) / (mt + mb) == closed_form()[0] == Fraction(5, 7)

    print('# thirteen examples where unconstrained least squares gives a negative weight')
    assert sum(t[-1] for t in TRAIN_NEG) == 13
    gA, gT, gB, XtX, Xty = fit_three(TRAIN_NEG)
    print('  normal equations', XtX.tolist(), Xty.tolist(), f'-> gA {gA:.4f}, gT {gT:.4f}, gB {gB:.4f}, '
          f'SSE {sse3((gA, gT, gB), TRAIN_NEG):.4f}')
    assert XtX.tolist() == [[7.0, 4.0], [4.0, 10.0]] and Xty.tolist() == [3.0, 8.0]
    (m11, m12), (_, m22) = [[int(v) for v in row] for row in XtX.tolist()]
    v1, v2 = [int(v) for v in Xty.tolist()]
    detn = m11 * m22 - m12 * m12
    assert detn == 54 and Fraction(v1 * m22 - m12 * v2, detn) == Fraction(-1, 27)
    assert Fraction(m11 * v2 - m12 * v1, detn) == Fraction(22, 27)
    assert sse3((Fraction(-1, 27), Fraction(22, 27), Fraction(6, 27)), TRAIN_NEG) == Fraction(43, 27)
    assert abs(gA + 1 / 27) < 1e-12 and abs(gT - 22 / 27) < 1e-12 and abs(gB - 6 / 27) < 1e-12
    assert f'{sse3((gA, gT, gB), TRAIN_NEG):.3f}' == '1.593'
    # each edge of the triangle gA, gT, gB >= 0, gA + gT + gB = 1 is a two-zone problem
    def edge(i, j):
        """Weights on zones i and j only (the third is 0): g on zone i, 1 - g on zone j."""
        sxy = sum(n * (e[i] - e[j]) * (e[3] - e[j]) for e in TRAIN_NEG for n in [e[4]])
        sxx = sum(n * (e[i] - e[j]) ** 2 for e in TRAIN_NEG for n in [e[4]])
        g = min(Fraction(1), max(Fraction(0), Fraction(sxy, sxx)))
        w = [Fraction(0)] * 3
        w[i], w[j] = g, 1 - g
        return w, sse3(w, TRAIN_NEG)
    edges = {'author = 0': edge(1, 2), 'title = 0': edge(0, 2), 'body = 0': edge(0, 1)}
    for name, (w, e) in edges.items():
        print(f'  edge {name}: weights (author, title, body) = {[str(x) for x in w]}, SSE {e} = {float(e):.3f}')
    assert edges['author = 0'] == ([Fraction(0), Fraction(4, 5), Fraction(1, 5)], Fraction(8, 5))
    assert edges['title = 0'] == ([Fraction(3, 7), Fraction(0), Fraction(4, 7)], Fraction(47, 7))
    assert edges['body = 0'] == ([Fraction(1, 9), Fraction(8, 9), Fraction(0)], Fraction(17, 9))

    # the derivation of each edge error printed in the article: counts of the disagreements
    # between the two remaining zones and the constant from the examples where they agree
    def edge_counts(i, j):
        """(n10r, n10n, n01r, n01n, constant) for zones i and j of TRAIN_NEG."""
        c = [0, 0, 0, 0, 0]
        for e in TRAIN_NEG:
            si, sj, r, n = e[i], e[j], e[3], e[4]
            if (si, sj) == (1, 0):
                c[0 if r else 1] += n
            elif (si, sj) == (0, 1):
                c[2 if r else 3] += n
            else:
                c[4] += n * (r - si) ** 2          # both match: score 1; neither: score 0
        return tuple(c)
    expected = {(1, 2): (4, 1, 1, 4, 0), (0, 2): (1, 3, 1, 2, 5), (0, 1): (0, 5, 3, 1, 1)}
    for (i, j), name in (((1, 2), 'author = 0'), ((0, 2), 'title = 0'), ((0, 1), 'body = 0')):
        n10r, n10n, n01r, n01n, const = edge_counts(i, j)
        assert (n10r, n10n, n01r, n01n, const) == expected[(i, j)], (name, edge_counts(i, j))
        g = Fraction(n10r + n01n, n10r + n10n + n01r + n01n)
        err = (n10r + n01n) * (1 - g) ** 2 + (n10n + n01r) * g ** 2 + const
        print(f'  edge {name}: g = ({n10r} + {n01n})/{n10r + n10n + n01r + n01n} = {g}, '
              f'error {n10r + n01n}(1 - g)^2 + {n10n + n01r} g^2 + {const} = {err}')
        assert g == edges[name][0][i] and err == edges[name][1]
    best = min(((sse3((a, b, 1 - a - b), TRAIN_NEG), a, b) for a in np.linspace(0, 1, 201) for b in np.linspace(0, 1, 201)
                if a + b <= 1 + 1e-12))
    print(f'  grid search over the triangle (step 0.005): min SSE {best[0]:.4f} at gA {best[1]:.3f}, gT {best[2]:.3f}')
    assert abs(best[0] - 1.6) < 1e-9 and best[1] == 0 and abs(best[2] - 0.8) < 1e-9

    print('\n## Worked problems')
    print('# 1. every score a document can receive with weights author 0.1, title 0.4, body 0.5')
    import itertools
    pats = {}
    for sA, sT, sB in itertools.product((0, 1), repeat=3):
        pats.setdefault(round(0.1 * sA + 0.4 * sT + 0.5 * sB, 10), []).append((sA, sT, sB))
    for v in sorted(pats):
        print(f'  {v:.1f}: {pats[v]}')
    assert sorted(pats) == [0, 0.1, 0.4, 0.5, 0.6, 0.9, 1.0] and pats[0.5] == [(0, 0, 1), (1, 1, 0)]
    # the traced example's weights 0.2, 0.3, 0.5 also tie (0.2 + 0.3 = 0.5)
    old = {}
    for sA, sT, sB in itertools.product((0, 1), repeat=3):
        old.setdefault(round(0.2 * sA + 0.3 * sT + 0.5 * sB, 10), []).append((sA, sT, sB))
    assert len(old) == 7 and old[0.5] == [(0, 0, 1), (1, 1, 0)]

    print('# 2. the same postings when a zone matches if it holds either term')
    sc = {}
    for t in POST:
        for d, z in POST[t]:
            sc.setdefault(d, set()).update(z)
    any_scores = {d: round(sum(G[z] for z in zs), 10) for d, zs in sc.items()}
    for d in sorted(any_scores, key=lambda d: (-any_scores[d], d)):
        print(f'  doc {d}: zones {[z for z in ZONES if z in sc[d]]}, score {any_scores[d]:.1f}')
    assert any_scores == {1: 1.0, 2: 0.7, 3: 0.8, 4: 0.5, 5: 0.7, 6: 0.3}

    print('# 3. one weight from fifteen examples')
    assert sum(t[-1] for t in TRAIN_WP) == 15
    g, n = closed_form(TRAIN_WP)
    print('  counts n10r, n10n, n01r, n01n =', n, ' g =', g, f'= {float(g):.3f}')
    assert n == (1, 3, 4, 1) and g == Fraction(2, 9)
    for x in (Fraction(0), g, Fraction(1, 2), Fraction(1)):
        print(f'  eps({float(x):.3f}) = {error(x, TRAIN_WP)} = {float(error(x, TRAIN_WP)):.3f}')
    assert [error(x, TRAIN_WP) for x in (Fraction(0), g, Fraction(1, 2), Fraction(1))] == \
        [3, Fraction(23, 9), Fraction(13, 4), 8]
    assert regression_one(TRAIN_WP)[0] == g


if __name__ == '__main__':
    main()
    reference_pass()
