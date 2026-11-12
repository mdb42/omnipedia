"""Worked examples for Zones and Weighted Zone Scoring (/wiki/zones-and-weighted-zone-scoring).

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
    for d, z1, z2, both, s in sorted(zone_score('william', 'shakespeare'), key=lambda x: (-x[4], x[0])):
        print(f'  doc {d}: william {z1}, shakespeare {z2}, both in {both}, score {s:.1f}')

    print('\n## One weight')
    g, n = closed_form()
    print('  counts n10r, n10n, n01r, n01n =', n, ' g =', g, f'= {float(g):.3f}')
    gr, sxy, sxx = regression_one()
    print(f'  regression through origin: sum xy = {sxy}, sum x^2 = {sxx}, g = {gr}')
    for x in [0, 0.25, 0.5, float(g), 0.75, 1]:
        print(f'  eps({x:.3f}) = {error(x):.3f}')
    print(f'  constant part (examples where both or neither zone matches): {error(0) - error(0, [t for t in TRAIN2 if t[0] != t[1]]):.3f}')
    a = sum(nn for sT, sB, r, nn in TRAIN2 if (sT, sB, r) in [(1, 0, 1), (0, 1, 0)])
    b = sum(nn for sT, sB, r, nn in TRAIN2 if (sT, sB, r) in [(1, 0, 0), (0, 1, 1)])
    print(f'  eps(g) = {a}(1-g)^2 + {b} g^2 + const; second derivative 2*({a}+{b}) = {2 * (a + b)} > 0')
    scored = {(sT, sB): float(g) * sT + (1 - float(g)) * sB for sT, sB in [(1, 1), (1, 0), (0, 1), (0, 0)]}
    print('  learned scores by match pattern:', {k: round(v, 3) for k, v in scored.items()})
    # check question: what one more relevant title-only example does to g
    for extra in [(1, 0, 1, 1)]:
        g2, _ = closed_form(TRAIN2 + [extra])
        print(f'  with one more example {extra[:3]}: g = {g2} = {float(g2):.3f}')

    print('\n## Three weights')
    gA, gT, gB, XtX, Xty = fit_three()
    print('  examples:', sum(t[-1] for t in TRAIN3))
    print('  normal equations X^T W X =', XtX.tolist(), ' X^T W y =', Xty.tolist())
    print(f'  gA = {gA:.4f}, gT = {gT:.4f}, gB = {gB:.4f}')
    print(f'  SSE learned {sse3((gA, gT, gB)):.4f}; textbook-style 0.2/0.3/0.5: {sse3((0.2, 0.3, 0.5)):.4f}; '
          f'equal thirds: {sse3((1 / 3, 1 / 3, 1 / 3)):.4f}')
    # brute-force check on a grid of the simplex
    best = min(((sse3((a, b, 1 - a - b)), a, b) for a in np.linspace(0, 1, 201) for b in np.linspace(0, 1, 201)
                if a + b <= 1 + 1e-12))
    print(f'  grid search over the simplex (step 0.005): min SSE {best[0]:.4f} at gA {best[1]:.3f}, gT {best[2]:.3f}')
    for sA, sT, sB, r, n in TRAIN3:
        print(f'   pattern A{sA} T{sT} B{sB} rel {r} x{n}: score {gA * sA + gT * sT + gB * sB:.3f}')


if __name__ == '__main__':
    main()
