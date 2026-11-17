"""Cap sets in small dimensions, and the FunSearch-style skeleton: a fixed greedy loop driven by
a priority function.

Article: alphaevolve-llm-guided-evolution.

A cap set in Z_3^n is a set of vectors with no three distinct members on a line; equivalently
no three distinct members x, y, z with x + y + z = 0 (mod 3). The script
  1. checks that equivalence on Z_3^2 and Z_3^3 (three distinct points are collinear exactly
     when they sum to zero);
  2. finds the largest cap in Z_3^2 and Z_3^3 by exhaustive search (with symmetry: a largest
     cap can be translated to contain 0, and in n = 3 we branch on the remaining points in
     order);
  3. runs the greedy skeleton in Z_3^4: visit vectors in decreasing priority, add a vector if
     it forms no line with two members already chosen. Three priority functions are
     compared: lexicographic order, "number of nonzero coordinates" (ties lexicographic), and
     1,000 random priorities (seeded), to show that the cap size depends entirely on the
     priority function while the loop stays fixed;
  4. reruns the published n = 8 result: FunSearch's discovered priority function
     (Romera-Paredes et al. 2024, Fig. 4b, transcribed) in its skeleton (Fig. 2a: score all
     elements of Z_3^n in itertools.product order, sort with np.argsort(scores,
     kind='stable')[::-1], add greedily), and checks that it yields a cap set of size 512.

Run: python cap_sets.py
"""
import itertools

import numpy as np


def vectors(n):
    return [tuple(v) for v in itertools.product(range(3), repeat=n)]


def third(x, y):
    """The unique z with x + y + z = 0 mod 3."""
    return tuple((-a - b) % 3 for a, b in zip(x, y))


def collinear(x, y, z):
    """Distinct points of Z_3^n lie on a line {a + t d : t in Z_3} (d != 0)."""
    d = tuple((b - a) % 3 for a, b in zip(x, y))
    return z == tuple((a + 2 * e) % 3 for a, e in zip(x, d))


def check_equivalence(n):
    V = vectors(n)
    bad = 0
    for x, y, z in itertools.combinations(V, 3):
        s0 = all((a + b + c) % 3 == 0 for a, b, c in zip(x, y, z))
        if s0 != collinear(x, y, z):
            bad += 1
    lines = sum(1 for x, y, z in itertools.combinations(V, 3) if collinear(x, y, z))
    return bad, lines


def is_cap(S):
    S = set(S)
    for x, y in itertools.combinations(S, 2):
        if third(x, y) in S:
            return False
    return True


def max_cap(n):
    V = vectors(n)
    zero = V[0]
    best = [zero]

    def extend(S, start):
        nonlocal best
        if len(S) > len(best):
            best = list(S)
        if len(S) + (len(V) - start) <= len(best):
            return
        for i in range(start, len(V)):
            v = V[i]
            if all(third(v, s) not in S for s in S):
                S.append(v)
                extend(S, i + 1)
                S.pop()

    extend([zero], 1)
    return best


def greedy(n, priority):
    V = sorted(vectors(n), key=priority, reverse=True)
    cap, forbidden = [], set()
    for v in V:
        if v in forbidden:
            continue
        for s in cap:
            forbidden.add(third(v, s))
        cap.append(v)
    return cap


def funsearch_priority_n8(el, n):
    """Transcribed from Romera-Paredes et al. (2024), Fig. 4b."""
    score = n
    in_el = 0
    el_count = el.count(0)
    if el_count == 0:
        score += n ** 2
        if el[1] == el[-1]:
            score *= 1.5
        if el[2] == el[-2]:
            score *= 1.5
        if el[3] == el[-3]:
            score *= 1.5
    else:
        if el[1] == el[-1]:
            score *= 0.5
        if el[2] == el[-2]:
            score *= 0.5
    for e in el:
        if e == 0:
            if in_el == 0:
                score *= n * 0.5
            elif in_el == el_count - 1:
                score *= 0.5
            else:
                score *= n * 0.5 ** in_el
            in_el += 1
        else:
            score += 1
    if el[1] == el[-1]:
        score *= 1.5
    if el[2] == el[-2]:
        score *= 1.5
    return score


def funsearch_skeleton(n, priority):
    """The solve() skeleton of Romera-Paredes et al. (2024), Fig. 2a."""
    elements = np.array(list(itertools.product(range(3), repeat=n)))
    scores = [priority(tuple(int(x) for x in e), n) for e in elements]
    elements = elements[np.argsort(scores, kind="stable")[::-1]]
    cap, forbidden = [], set()
    for e in elements:
        v = tuple(int(x) for x in e)
        if v in forbidden:
            continue
        for s in cap:
            forbidden.add(third(v, s))
        cap.append(v)
    return cap


def main():
    for n in (2, 3):
        bad, lines = check_equivalence(n)
        print(f"Z_3^{n}: {3 ** n} points, {lines} lines; sum-to-zero test disagrees with "
              f"collinearity in {bad} triples")
    for n in (2, 3):
        c = max_cap(n)
        print(f"largest cap in Z_3^{n}: size {len(c)}, e.g. {c}; is cap: {is_cap(c)}")
    n = 4
    V = vectors(n)
    order = {v: i for i, v in enumerate(V)}
    lex = greedy(n, lambda v: -order[v])
    nz = greedy(n, lambda v: (sum(1 for a in v if a), -order[v]))
    print(f"\ngreedy in Z_3^4, lexicographic priority: size {len(lex)} (is cap {is_cap(lex)})")
    print(f"greedy in Z_3^4, priority = nonzero coordinates: size {len(nz)} (is cap {is_cap(nz)})")
    rng = np.random.default_rng(0)
    sizes = []
    for _ in range(1000):
        r = {v: x for v, x in zip(V, rng.random(len(V)))}
        sizes.append(len(greedy(n, lambda v: r[v])))
    vals, counts = np.unique(sizes, return_counts=True)
    print("greedy in Z_3^4, 1,000 random priorities: sizes", dict(zip(vals.tolist(), counts.tolist())),
          f"median {np.median(sizes):.0f}")
    c8 = funsearch_skeleton(8, funsearch_priority_n8)
    print(f"\nFunSearch's published priority in its skeleton, n = 8: size {len(c8)}, "
          f"is cap {is_cap(c8)}; constant priority: size "
          f"{len(funsearch_skeleton(8, lambda el, n: 0.0))}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # 1. Collinear exactly when the sum is zero, with collinearity defined independently of
    #    third() and collinear() above, in two ways.
    #    (a) By the definition of a line, {p, p + d, p + 2d} with d != 0: enumerate every line
    #        of Z_3^2 and Z_3^3 and compare the set of lines with the set of zero-sum triples.
    def sums_to_zero(x, y, z):
        return all((a + b + c) % 3 == 0 for a, b, c in zip(x, y, z))

    for n, n_lines in ((2, 12), (3, 117)):
        V = vectors(n)
        lines = set()
        for p in V:
            for d in V:
                if any(d):
                    lines.add(frozenset(tuple((a + t * e) % 3 for a, e in zip(p, d))
                                        for t in range(3)))
        assert all(len(line) == 3 for line in lines) and len(lines) == n_lines
        zero_sum = {frozenset(t) for t in itertools.combinations(V, 3) if sums_to_zero(*t)}
        assert zero_sum == lines
        print(f"Z_3^{n}: {len(lines)} lines, and they are exactly the zero-sum triples "
              f"(of {len(list(itertools.combinations(V, 3)))} triples)")

    #    (b) Three distinct points are collinear when p2 - p1 and p3 - p1 are parallel over
    #        F_3 (one is a nonzero multiple of the other): random triples of Z_3^4, and all
    #        the triples that complete a pair to a zero sum.
    def parallel(u, v):
        return any(u) and any(v) and any(all((c * a - b) % 3 == 0 for a, b in zip(u, v))
                                         for c in (1, 2))

    def collinear_by_directions(x, y, z):
        u = tuple((b - a) % 3 for a, b in zip(x, y))
        v = tuple((b - a) % 3 for a, b in zip(x, z))
        return len({x, y, z}) == 3 and parallel(u, v)

    V4 = vectors(4)
    rng = np.random.default_rng(0)
    n_col = 0
    for _ in range(200000):
        x, y, z = (V4[i] for i in rng.choice(len(V4), 3, replace=False))
        col = collinear_by_directions(x, y, z)
        assert col == sums_to_zero(x, y, z)
        n_col += col
    for p, q in itertools.combinations(V4, 2):
        r = tuple((-a - b) % 3 for a, b in zip(p, q))
        assert collinear_by_directions(p, q, r)
        assert r == tuple((a + 2 * (b - a)) % 3 for a, b in zip(p, q))
    assert n_col > 0
    print(f"Z_3^4: collinear (parallel directions) == zero sum on 200,000 random triples "
          f"({n_col} collinear) and on every pair completed by -(p + q) = p + 2(q - p)")
    # 2. The worked cap: six pairs and their third points, each with a coordinate equal to 2.
    cap = [(0, 0), (0, 1), (1, 0), (1, 1)]
    thirds = {(p, q): third(p, q) for p, q in itertools.combinations(cap, 2)}
    assert thirds == {((0, 0), (0, 1)): (0, 2), ((0, 0), (1, 0)): (2, 0),
                      ((0, 0), (1, 1)): (2, 2), ((0, 1), (1, 0)): (2, 2),
                      ((0, 1), (1, 1)): (2, 1), ((1, 0), (1, 1)): (1, 2)}
    assert all(2 in r for r in thirds.values()) and is_cap(cap)
    print("worked cap, pair -> third point:", thirds)
    # 3. Adding (0, 2) completes the first column; no five points of Z_3^2 form a cap.
    assert not is_cap(cap + [(0, 2)]) and third((0, 0), (0, 1)) == (0, 2)
    fives = list(itertools.combinations(vectors(2), 5))
    assert not any(is_cap(s) for s in fives)
    assert len(max_cap(2)) == 4 and len(max_cap(3)) == 9
    print(f"none of the {len(fives)} five-point subsets of Z_3^2 is a cap; largest caps 4 and 9")


if __name__ == "__main__":
    main()
    reference_pass()
