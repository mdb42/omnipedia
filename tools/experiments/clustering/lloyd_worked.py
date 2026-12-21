"""Small worked examples for the library pages k-means (The k-means Algorithm) and k-means-in-practice
(K-means in Practice), exact arithmetic where possible.

1. The six-point trace in k-means: assignments, distances, centroids and RSS per step,
   and the decomposition RSS(v) = RSS(mean) + n |mean - v|^2 that shows how much each
   update step lowers RSS.
2. The 6-by-2 rectangle: a stable bad clustering (local minimum) and the probability that
   random seeding and k-means++ (D^2) seeding start in it.
3. Spherical versus Euclidean assignment with a short centroid (k-means-in-practice).
The "Part 8 rewrite (Dec 2026)" block at the end asserts the numbers the rewritten pages added or had only
printed: the first trace (seeds A and B) cell by cell with its RSS, drops and centroid moves, the rectangle,
the k-means++ table as printed, the spherical example, the penalty bounds of Problem 2 and the feature-scaling case.
Run: python lloyd_worked.py
"""
from fractions import Fraction as Fr
from itertools import combinations
import math

PTS = {"A": (1, 1), "B": (1.5, 2), "C": (3, 4), "D": (5, 7), "E": (3.5, 5), "F": (4.5, 5)}


def d2(p, q):
    return sum((a - b) ** 2 for a, b in zip(p, q))


def mean(ps):
    return tuple(sum(c) / len(ps) for c in zip(*ps))


def lloyd(points, seeds, verbose=True):
    """Lloyd's algorithm; ties keep the current cluster (or the lower index at the start)."""
    cents = [points[s] for s in seeds]
    assign = {}
    history = []
    for it in range(1, 50):
        changed = False
        rows = []
        for name, p in points.items():
            ds = [d2(p, c) for c in cents]
            best = min(range(len(cents)), key=lambda k: (ds[k], k))
            if name in assign and ds[assign[name]] == ds[best]:
                best = assign[name]
            if assign.get(name) != best:
                changed = True
            assign[name] = best
            rows.append((name, ds, best))
        rss_assign = sum(d2(points[n], cents[assign[n]]) for n in points)
        if verbose:
            print(f"iteration {it}: centroids {[tuple(round(x, 4) for x in c) for c in cents]}")
            for name, ds, best in rows:
                print(f"   {name} squared distances {[round(x, 4) for x in ds]} -> cluster {best + 1}")
            print(f"   RSS after assignment {rss_assign:.4f}")
        if not changed and it > 1:
            history.append((it, cents, dict(assign), rss_assign, rss_assign))
            if verbose:
                print("   no change: converged")
            break
        new = []
        for k in range(len(cents)):
            mem = [points[n] for n in points if assign[n] == k]
            if mem:
                m = mean(mem)
                # decomposition: sum |x - c|^2 = sum |x - m|^2 + n |m - c|^2
                old = sum(d2(x, cents[k]) for x in mem)
                kept = sum(d2(x, m) for x in mem)
                if verbose:
                    print(f"   cluster {k + 1}: n={len(mem)} mean {tuple(round(x, 4) for x in m)}; "
                          f"RSS_k {old:.4f} -> {kept:.4f}, drop n|m-c|^2 = {len(mem) * d2(m, cents[k]):.4f}")
                new.append(m)
            else:
                new.append(cents[k])
        rss_update = sum(d2(points[n], new[assign[n]]) for n in points)
        if verbose:
            print(f"   RSS after update {rss_update:.4f}")
        history.append((it, cents, dict(assign), rss_assign, rss_update))
        cents = new
    return history


if __name__ == "__main__":
    print("== Six-point trace, seeds A and B ==")
    lloyd(PTS, ["A", "B"])
    # every 2-way partition, to see whether the result is the global optimum
    names = list(PTS)
    best = []
    for r in range(1, 6):
        for left in combinations(names, r):
            if "A" not in left:
                continue
            right = [n for n in names if n not in left]
            rss = sum(d2(PTS[n], mean([PTS[m] for m in g])) for g in (left, right) for n in g)
            best.append((rss, left, tuple(right)))
    best.sort()
    print("   lowest-RSS 2-partitions:", [(round(r, 4), l, rt) for r, l, rt in best[:3]])
    for seeds in combinations(names, 2):
        h = lloyd(PTS, list(seeds), verbose=False)
        it, cents, assign, _, rss = h[-1]
        groups = sorted("".join(sorted(n for n in PTS if assign[n] == k)) for k in range(2))
        print(f"   seeds {seeds}: {groups} RSS {rss:.4f} after {it} assignment steps")
    outcome = {}
    for seeds in combinations(names, 2):
        assign = lloyd(PTS, list(seeds), verbose=False)[-1][2]
        outcome[frozenset(seeds)] = "AB" in ["".join(sorted(n for n in PTS if assign[n] == k)) for k in range(2)]
    p_rand = Fr(sum(outcome.values()), len(outcome))
    p_good = Fr(0)
    print("   k-means++ second-seed probabilities (exact) for each first seed:")
    for first in names:
        w = {q: Fr(d2(PTS[first], PTS[q])).limit_denominator(1000) for q in names}
        tot = sum(w.values())
        pg = sum(w[q] / tot for q in names if q != first and outcome[frozenset((first, q))])
        p_good += Fr(1, 6) * pg
        print(f"     first {first}: D^2 {[float(w[q]) for q in names]} total {float(tot)}; "
              f"P(ends at optimum) {float(pg):.4f}")
    print(f"   P(ends at optimum RSS 7.875): random seeds {p_rand} = {float(p_rand):.4f}, "
          f"k-means++ {float(p_good):.4f}")

    print("\n== Rectangle: (0,0), (0,2), (6,0), (6,2), K = 2 ==")
    R = {"P1": (0, 0), "P2": (0, 2), "P3": (6, 0), "P4": (6, 2)}
    for seeds in combinations(R, 2):
        h = lloyd(R, list(seeds), verbose=False)
        it, cents, assign, _, rss = h[-1]
        groups = sorted(sorted(n for n in R if assign[n] == k) for k in range(2))
        print(f"   seeds {seeds}: clusters {groups}, final RSS {rss:.4f}")
    # probabilities: random seeding picks 2 distinct points uniformly; k-means++ uses D^2
    bad = lambda a, b: R[a][0] == R[b][0]   # both seeds in the same column -> top/bottom split
    pairs = list(combinations(R, 2))
    p_rand = Fr(sum(bad(a, b) for a, b in pairs), len(pairs))
    p_pp = Fr(0)
    for first in R:
        w = {q: Fr(d2(R[first], R[q])) for q in R}
        tot = sum(w.values())
        print(f"   k-means++ first seed {first}: D^2 weights {[str(w[q]) for q in R]}, total {tot}, "
              f"P(second) {[str(w[q] / tot) for q in R]}")
        p_pp += Fr(1, 4) * sum(w[q] / tot for q in R if q != first and bad(first, q))
    print(f"   P(bad start): random {p_rand} = {float(p_rand):.3f}; k-means++ {p_pp} = {float(p_pp):.3f}")
    # with ten restarts, probability that every run starts badly
    print(f"   P(all of 10 random restarts bad) = {float(p_rand) ** 10:.2e}")
    for w_ in (6, 20):
        h_ = 2
        print(f"   width {w_}: bad RSS {4 * (w_ / 2) ** 2:.1f}, good RSS {4 * (h_ / 2) ** 2:.1f}, "
              f"k-means++ P(bad) {h_**2 / (2 * h_**2 + 2 * w_**2):.4f}")

    print("\n== Spherical vs Euclidean assignment ==")
    x = (1.0, 0.0)
    c1 = (0.3, 0.0)                                   # short centroid, same direction as x
    a = math.radians(35); c2 = (math.cos(a), math.sin(a))   # unit-length centroid at 35 degrees
    for name, c in (("c1", c1), ("c2", c2)):
        cosv = (x[0] * c[0] + x[1] * c[1]) / math.hypot(*c)
        print(f"   {name} length {math.hypot(*c):.3f}: cosine {cosv:.4f}, squared distance {d2(x, c):.4f}")
    u = mean([(1.0, 0.0), (0.0, 1.0)])
    print(f"   mean of two orthogonal unit vectors {u}, length {math.hypot(*u):.4f}")

    print('\n== Reference pass (Nov 2026)')
    from itertools import permutations, product
    from math import comb, factorial, log, log10

    # -- the number of clusterings: Stirling numbers of the second kind
    def stirling2(n, k):
        return sum((-1) ** j * comb(k, j) * (k - j) ** n for j in range(k + 1)) // factorial(k)
    assert stirling2(6, 2) == 31 == 2 ** 5 - 1
    big = stirling2(7487, 6)
    digits = lambda n: int(log10(n)) + 1               # math.log10 accepts arbitrarily large integers
    print(f"   S(6, 2) = {stirling2(6, 2)}; S(7487, 6) has {digits(big)} digits; 6^7487 / 720 has "
          f"{digits(6 ** 7487 // 720)} digits; log10 S = {log10(big):.2f}")
    assert digits(big) == 5824 == digits(6 ** 7487 // 720)
    assert abs(7487 * log10(6) - log10(720) - 5823.2) < 0.05
    assert stirling2(4, 2) == 7 and stirling2(5, 3) == 25
    # with empty clusters allowed, the partitions a run can pass through number sum_{j <= K} S(N, j), about K^N / K!
    at_most = lambda n, k: sum(stirling2(n, j) for j in range(1, k + 1))
    assert at_most(6, 2) == 32 and at_most(6, 6) == 203
    for n_, k_ in ((40, 3), (60, 4), (7487, 6)):
        ratio = Fr(at_most(n_, k_) * factorial(k_), k_ ** n_)
        assert abs(float(ratio) - 1) < 1e-4, (n_, k_, float(ratio))

    # -- the tie at C: seeds A and D are both at squared distance 13 from C
    assert d2(PTS["C"], PTS["A"]) == d2(PTS["C"], PTS["D"]) == 13
    def groups(assign):
        return sorted("".join(sorted(n for n in PTS if assign[n] == k)) for k in range(2))
    ordered = {}
    for s in permutations(names, 2):
        h = lloyd(PTS, list(s), verbose=False)
        ordered[s] = (groups(h[-1][2]), h[-1][0], h[-1][4])
    print("   the 15 seed pairs (first seed is cluster 1; a tie goes to cluster 1):")
    for a, b in combinations(names, 2):
        g, it, rss = ordered[(a, b)]
        print(f"     {a}, {b}: {g} RSS {rss:.4f}, assignment steps {it}"
              + ("" if ordered[(b, a)][0] == g else f"   (seeds in the order {b}, {a}: {ordered[(b, a)][0]})"))
    differ = [s for s in combinations(names, 2) if ordered[s][0] != ordered[s[::-1]][0]]
    assert differ == [("A", "D")]                       # the only pair whose outcome depends on the tie
    good = lambda s: ordered[s][0] == ["AB", "CDEF"]
    alpha_good = [s for s in combinations(names, 2) if good(s)]
    assert ["".join(s) for s in alpha_good] == ["AB", "AC", "AE", "AF", "BC", "BE", "BF"]
    assert len(alpha_good) == 7 and good(("D", "A")) and not good(("A", "D"))
    assert {ordered[s][1] for s in combinations(names, 2) if not good(s)} == {2, 3, 4}
    assert all(abs(ordered[s][2] - (7.875 if good(s) else 32 / 3)) < 1e-12 for s in ordered)
    # k-means++ exactly, under both conventions
    p_low, p_first, rows = Fr(0), Fr(0), []
    for first in names:
        w = {q: Fr(d2(PTS[first], PTS[q])).limit_denominator(1000) for q in names if q != first}
        tot = sum(w.values())
        pl = sum(w[q] / tot for q in w if good(tuple(sorted((first, q)))))   # tie to the alphabetically first seed
        pf = sum(w[q] / tot for q in w if good((first, q)))                  # tie to the seed drawn first
        rows.append((first, tot, pl, pf))
        p_low += Fr(1, 6) * pl; p_first += Fr(1, 6) * pf
        print(f"     first seed {first}: D^2 {{{', '.join(f'{q}: {w[q]}' for q in w)}}}, total {tot}; "
              f"P(optimum) {pl} = {float(pl):.4f}" + ("" if pl == pf else f" (or {pf} = {float(pf):.4f} if C goes with D)"))
    print(f"   k-means++ P(optimum): {float(p_low):.4f} with the tie to A, {float(p_first):.4f} with the tie to the first-drawn seed, "
          f"{float(p_low + Fr(1, 6) * Fr(208, 467) + Fr(1, 6) * Fr(208, 451)):.4f} with the tie to D")
    assert [str(r[1]) for r in rows] == ["467/4", "303/4", "147/4", "451/4", "175/4", "219/4"]
    assert [round(float(r[2]), 4) for r in rows] == [0.5546, 0.5083, 0.5238, 0.0, 0.8057, 0.8447]
    assert rows[0][2] == Fr(259, 467) and rows[1][2] == Fr(154, 303) and rows[2][2] == Fr(77, 147)
    assert rows[4][2] == Fr(141, 175) and rows[5][2] == Fr(185, 219) and rows[3][3] == Fr(208, 451)
    assert round(float(p_low), 2) == 0.54 and round(float(p_first), 2) == 0.62
    p_d = p_low + Fr(1, 6) * (Fr(208, 467) + Fr(208, 451))
    assert round(float(p_d), 2) == 0.69 and Fr(7, 15) < p_low < p_first < p_d
    assert round(7 / 15, 2) == 0.47 and round(8 / 15, 2) == 0.53

    # -- the second trace (seeds D and E), exact
    h = lloyd(PTS, ["D", "E"], verbose=False)
    assert [(round(x[3], 4), round(x[4], 4)) for x in h] == [(37.5, 21.5), (19.95, 16.375), (13.375, 10.6667), (10.6667, 10.6667)]
    assert [tuple(round(v, 4) for c in x[1] for v in c) for x in h] == [
        (5, 7, 3.5, 5), (5, 7, 2.7, 3.4), (4.75, 6, 2.25, 3), (4.3333, 5.6667, 1.8333, 2.3333)]
    cf = (Fr(13, 3), Fr(17, 3)), (Fr(11, 6), Fr(7, 3))
    dC = [sum((Fr(a) - b) ** 2 for a, b in zip(PTS["C"], c)) for c in cf]
    assert dC == [Fr(41, 9), Fr(149, 36)] and [round(float(v), 4) for v in dC] == [4.5556, 4.1389]
    assert round((32 / 3) / 7.875 - 1, 2) == 0.35
    # every cell of the second trace table in k-means (squared distance to centroid 1 / centroid 2 -> cluster)
    trace2 = {
        1: dict(A=(52, 22.25, 2), B=(37.25, 13, 2), C=(13, 1.25, 2), D=(0, 6.25, 1), E=(6.25, 0, 2), F=(4.25, 1, 2)),
        2: dict(A=(52, 8.65, 2), B=(37.25, 3.4, 2), C=(13, 0.45, 2), D=(0, 18.25, 1), E=(6.25, 3.2, 2), F=(4.25, 5.8, 1)),
        3: dict(A=(39.0625, 5.5625, 2), B=(26.5625, 1.5625, 2), C=(7.0625, 1.5625, 2), D=(1.0625, 23.5625, 1),
                E=(2.5625, 5.5625, 1), F=(1.0625, 9.0625, 1)),
        4: dict(A=(32.89, 2.47, 2), B=(21.47, 0.22, 2), C=(4.56, 4.14, 2), D=(2.22, 31.81, 1), E=(1.14, 9.89, 1), F=(0.47, 14.22, 1))}
    for it, cents, assign, _, _ in h:
        for name, (da, db, cl) in trace2[it].items():
            tol = 1e-9 if it < 4 else 0.005 + 1e-9
            assert abs(d2(PTS[name], cents[0]) - da) <= tol and abs(d2(PTS[name], cents[1]) - db) <= tol, (it, name)
            assert assign[name] + 1 == cl, (it, name)
    # the table of the 15 seed pairs: number of assignment steps
    steps15 = dict(AB=3, AC=2, AD=2, AE=2, AF=2, BC=2, BD=2, BE=2, BF=2, CD=4, CE=2, CF=2, DE=4, DF=4, EF=3)
    assert {"".join(s): ordered[s][1] for s in combinations(names, 2)} == steps15
    assert round(4 / 3 * (40 - 28.75) ** 2, 2) == 168.75

    # -- assignment regions are convex: a point between two points of a region is in the region
    import random
    rnd = random.Random(0)
    for _ in range(2000):
        cents = [(rnd.uniform(0, 6), rnd.uniform(0, 8)) for _ in range(3)]
        near = lambda p: min(range(3), key=lambda k: d2(p, cents[k]))
        x, y = [(rnd.uniform(0, 6), rnd.uniform(0, 8)) for _ in range(2)]
        if near(x) == near(y):
            t = rnd.random(); z = tuple(t * a + (1 - t) * b for a, b in zip(x, y))
            assert near(z) == near(x)
    # the half-plane form: |x - m1|^2 <= |x - m2|^2  iff  2 x.(m2 - m1) <= |m2|^2 - |m1|^2
    m1, m2 = (1.25, 1.5), (4, 5.25)
    for p in PTS.values():
        lhs = d2(p, m1) <= d2(p, m2)
        rhs = 2 * sum(a * (b - c) for a, b, c in zip(p, m2, m1)) <= sum(v * v for v in m2) - sum(v * v for v in m1)
        assert lhs == rhs

    # -- an empty cluster (Exercise 16.11): seven points on a line, three starting centroids
    def lloyd_line(pts, cents):
        cents, a, steps = list(cents), None, []
        for it in range(1, 20):
            na = [min(range(len(cents)), key=lambda k: (abs(p - cents[k]), k)) for p in pts]
            if na == a:
                break
            a = na
            cents = [Fr(sum(p for p, k in zip(pts, a) if k == j), a.count(j)) if a.count(j) else cents[j]
                     for j in range(len(cents))]            # an empty cluster keeps its old centroid
            steps.append((list(a), list(cents)))
        return steps
    line = [0, 4, 9, 24, 25, 26, 40]
    steps = lloyd_line(line, [Fr(0), Fr(9), Fr(40)])
    for a, c in steps:
        print("     assignment", a, "centroids", [str(v) for v in c])
    assert steps[0] == ([0, 0, 1, 1, 2, 2, 2], [Fr(2), Fr(33, 2), Fr(91, 3)])
    assert steps[1][0] == [0, 0, 0, 2, 2, 2, 2] and steps[1][1][0] == Fr(13, 3) and steps[1][1][2] == Fr(115, 4)
    assert len(steps) == 2                                   # the third assignment step changes nothing
    assert abs(9 - 2) == 7 and abs(Fr(33, 2) - 9) == Fr(15, 2) and abs(24 - Fr(33, 2)) == Fr(15, 2) and Fr(91, 3) - 24 == Fr(19, 3)
    rss_line = lambda parts: sum(sum((p - Fr(sum(g), len(g))) ** 2 for p in g) for g in parts)
    r2 = rss_line([[0, 4, 9], [24, 25, 26, 40]]); r3 = rss_line([[0, 4, 9], [24, 25, 26], [40]])
    print(f"     RSS with the empty cluster {float(r2):.4f}; with 40 split off {float(r3):.4f}")
    assert r2 == Fr(122, 3) + Fr(683, 4) and r3 == Fr(122, 3) + 2
    assert round(float(r2), 2) == 211.42 and round(float(r3), 2) == 42.67
    # removing a point x from a cluster of n points with mean m lowers its RSS by n/(n-1) |x - m|^2
    g = [24, 25, 26, 40]; m = Fr(sum(g), 4)
    assert rss_line([g]) - rss_line([g[:3]]) == Fr(4, 3) * (40 - m) ** 2 == Fr(675, 4)
    for _ in range(200):
        pts = [(rnd.randint(0, 9), rnd.randint(0, 9)) for _ in range(rnd.randint(2, 6))]
        mm = mean(pts); x = pts[0]; rest = pts[1:]
        full = sum(d2(p, mm) for p in pts); part = sum(d2(p, mean(rest)) for p in rest)
        assert abs(full - part - len(pts) / (len(pts) - 1) * d2(x, mm)) < 1e-9

    print('\n== Worked problems: k-means')
    # Problem 1 (Exercise 16.5): centroids stop changing exactly when assignments stop changing
    # Run a fixed eight iterations without any stopping test (exact arithmetic), record the assignment g_t made
    # from the centroids m_(t-1) and the centroids m_t, and compare when each first repeats.
    first_rep = []
    for s in permutations(names, 2):
        cents = [tuple(Fr(c).limit_denominator(100) for c in PTS[n]) for n in s]
        gs, ms, assign = [], [cents], {}
        for it in range(8):
            new_assign = {}
            for name, p in PTS.items():
                ds = [sum((Fr(a).limit_denominator(100) - b) ** 2 for a, b in zip(p, c)) for c in cents]
                best = min(range(2), key=lambda k: (ds[k], k))
                if name in assign and ds[assign[name]] == ds[best]:
                    best = assign[name]
                new_assign[name] = best
            assign = new_assign
            cents = [tuple(sum(Fr(PTS[n][d]).limit_denominator(100) for n in PTS if assign[n] == k) / sum(1 for n in PTS if assign[n] == k)
                           for d in range(2)) for k in range(2)]
            gs.append(dict(assign)); ms.append(cents)
        rep_g = next(i for i in range(1, 8) if gs[i] == gs[i - 1]) + 1        # iteration at which the assignment first repeats
        rep_m = next(i for i in range(1, 9) if ms[i] == ms[i - 1])            # iteration whose update first leaves the centroids unchanged
        first_rep.append((rep_g, rep_m))
        assert rep_g == rep_m, (s, rep_g, rep_m)
        h = lloyd(PTS, list(s), verbose=False)
        assert h[-1][0] == rep_g                     # and that is where the page's algorithm stops
    print("   iteration at which assignment and centroids first repeat, 30 ordered seed pairs:", sorted(set(first_rep)))
    # two different clusterings can share their centroids: the diagonals of a square
    assert Fr(-3 + 3, 2) == Fr(-1 + 1, 2) == 0 and Fr(-3 + 1, 2) != Fr(-1 + 3, 2)
    sq = [(0, 0), (2, 0), (0, 2), (2, 2)]
    assert mean([sq[0], sq[3]]) == mean([sq[1], sq[2]]) == (1.0, 1.0)
    # Problem 3 (Exercise 16.20): within-point scatter = sum over clusters of n_k RSS_k
    def scatter(parts):
        return sum(Fr(1, 2) * sum(Fr(d2(x, y)).limit_denominator(1000) for x in g for y in g) for g in parts)
    def rss_parts(parts):
        return [sum(Fr(d2(x, mean(g))).limit_denominator(10 ** 6) for x in g) for g in parts]
    allp = []
    for r in range(1, 6):
        for left in combinations(names, r):
            if "A" in left:
                parts = [[PTS[n] for n in left], [PTS[n] for n in names if n not in left]]
                rk = rss_parts(parts)
                sc = scatter(parts)
                assert abs(float(sc) - sum(len(g) * float(v) for g, v in zip(parts, rk))) < 1e-6
                allp.append((float(sum(rk)), float(sc), "".join(left)))
    by_rss = min(allp); by_sc = min(allp, key=lambda t: t[1])
    print(f"   lowest RSS: {{{by_rss[2]}}} RSS {by_rss[0]:.4f} scatter {by_rss[1]:.4f}; "
          f"lowest scatter: {{{by_sc[2]}}} RSS {by_sc[0]:.4f} scatter {by_sc[1]:.4f}")
    assert by_rss[2] == "AB" == by_sc[2] and round(by_rss[1], 4) == 30.25      # on the six points the two agree
    # eight points on a line where they disagree: 0, 1, ..., 6 and 12
    cand = [0, 1, 2, 3, 4, 5, 6, 12]
    def all_two_way(pts):
        for mask in range(1, 2 ** (len(pts) - 1)):
            yield [[p for i, p in enumerate(pts) if not mask >> i & 1], [p for i, p in enumerate(pts) if mask >> i & 1]]
    sc_line = lambda parts: sum(len(g) * rss_line([g]) for g in parts)
    for parts in all_two_way(cand):                      # the identity, on every two-way split
        assert sc_line(parts) == sum(Fr(1, 2) * sum((x - y) ** 2 for x in g for y in g) for g in parts)
    br = min(all_two_way(cand), key=rss_line); bs = min(all_two_way(cand), key=sc_line)
    print(f"   line {cand}: lowest RSS {br} RSS {float(rss_line(br)):.4f} scatter {float(sc_line(br))}; "
          f"lowest scatter {bs} RSS {float(rss_line(bs)):.4f} scatter {float(sc_line(bs))}")
    assert sorted(br) == [[0, 1, 2, 3, 4, 5, 6], [12]] and rss_line(br) == 28 and sc_line(br) == 196
    assert sorted(bs) == [[0, 1, 2, 3, 4], [5, 6, 12]] and rss_line(bs) == 10 + Fr(86, 3) and sc_line(bs) == 136
    # the size-normalized scatter equals RSS, so it has the same minimizer
    for parts in all_two_way(cand):
        assert sum(Fr(1, 2 * len(g)) * sum((x - y) ** 2 for x in g for y in g) for g in parts) == rss_line(parts)

    print('\n== Worked problems: k-means-in-practice')
    # the D^2 bound for K = 2 and the rectangle's expected seeding cost
    bound = 8 * (log(2) + 2)
    pot = lambda seeds: sum(min(d2(R[p], R[s]) for s in seeds) for p in R)
    e_pot = sum(Fr(1, 4) * Fr(d2(R[f], R[q]), sum(d2(R[f], R[x]) for x in R)) * pot((f, q)) for f in R for q in R if q != f)
    print(f"   8(ln 2 + 2) = {bound:.3f}; rectangle: expected RSS of the k-means++ seeds {float(e_pot)} = {float(e_pot) / 4} times the optimum 4")
    assert round(bound, 1) == 21.5 and e_pot == Fr(56, 5) and pot(("P1", "P2")) == 72 and pot(("P1", "P3")) == 8 == pot(("P1", "P4"))
    for w_ in (6, 20):
        tot = 4 + w_ ** 2 + (w_ ** 2 + 4)
        assert tot == 2 * w_ ** 2 + 8 and Fr(4, tot) == Fr(4, 8 + 2 * w_ ** 2)
    assert round(4 / 80, 2) == 0.05 and round(4 / 808, 3) == 0.005
    # Problem 1 (Exercise 16.13): the lowest RSS for each K on the six points, by exhaustive search
    def partitions(items):
        if not items:
            yield []
            return
        first, rest = items[0], items[1:]
        for part in partitions(rest):
            yield [[first]] + part
            for i in range(len(part)):
                yield part[:i] + [[first] + part[i]] + part[i + 1:]
    best_by_k = {}
    for part in partitions(names):
        rss = sum(sum(d2(PTS[n], mean([PTS[m] for m in g])) for n in g) for g in part)
        k = len(part)
        if k not in best_by_k or rss < best_by_k[k][0] - 1e-12:
            best_by_k[k] = (rss, sorted("".join(g) for g in part))
    for k in sorted(best_by_k):
        print(f"     K = {k}: RSSmin {best_by_k[k][0]:.4f} {best_by_k[k][1]}")
    assert [round(best_by_k[k][0], 4) for k in range(1, 7)] == [36.7083, 7.875, 2.4583, 1.125, 0.5, 0.0]
    assert best_by_k[3][1] == ["AB", "CEF", "D"] and best_by_k[4][1] == ["AB", "C", "D", "EF"] and best_by_k[5][1] == ["A", "B", "C", "D", "EF"]
    assert sum(1 for _ in partitions(names)) == 203 == sum(stirling2(6, k) for k in range(1, 7))
    # splitting D off {C, D, E, F}: the drop n/(n-1) |x - m|^2 with n = 4, m = (4, 5.25)
    drop = 4 / 3 * d2(PTS["D"], (4, 5.25))
    assert abs(drop - 4 / 3 * 4.0625) < 1e-12 and abs(7.875 - drop - (0.625 + 11 / 6)) < 1e-9 and round(drop, 4) == 5.4167
    # Problem 2: the penalty criterion on the published table of RSS by K
    # The table as published: reuters_kmeans.py's best-of-five RSS by K, rounded once to integers (K = 15: 6283.48)
    table = {2: 6848, 3: 6684, 4: 6639, 5: 6591, 6: 6529, 8: 6474, 10: 6399, 12: 6354, 15: 6283, 20: 6199}
    choose = lambda lam: min(table, key=lambda k: table[k] + lam * k)
    upper = min(Fr(table[j] - table[6], 6 - j) for j in table if j < 6)
    lower = max(Fr(table[6] - table[j], j - 6) for j in table if j > 6)
    print(f"   K = 6 minimizes RSS + lambda K on the table for {float(lower)} <= lambda <= {float(upper):.2f}")
    assert lower == Fr(65, 2) and upper == Fr(155, 3) and all(choose(l) == 6 for l in (33, 40, 51))
    assert choose(32) == 10 and choose(52) == 3 and choose(165) == 2 and choose(160) == 3 and choose(10) == 20
    assert [choose(l) for l in (16, 18, 24, 31, 33, 51, 53, 163, 165, 6000)] == [20, 15, 10, 10, 6, 6, 3, 3, 2, 2]
    brk = []
    lam = Fr(0)
    while lam < 200:
        k = choose(lam)
        if not brk or brk[-1][1] != k:
            brk.append((float(lam), k))
        lam += Fr(1, 30)   # every breakpoint (fifths, halves, thirds) lies on this grid
    print("   lambda at which the choice changes:", brk)
    assert [k for _, k in brk] == [20, 15, 10, 6, 3, 2]
    # the exact breakpoints, where neighbours on the lower hull tie: 84/5, 116/5, 65/2, 155/3, 164
    for lam_, a_, b_ in ((Fr(84, 5), 20, 15), (Fr(116, 5), 15, 10), (Fr(65, 2), 10, 6), (Fr(155, 3), 6, 3), (Fr(164), 3, 2)):
        assert table[a_] + lam_ * a_ == table[b_] + lam_ * b_
        assert choose(lam_ - Fr(1, 100)) == a_ and choose(lam_ + Fr(1, 100)) == b_
    assert [round(float(x), 2) for x in (Fr(84, 5), Fr(116, 5))] == [16.8, 23.2]
    # AIC: with unit vectors RSS(1) <= N, so one cluster always wins at lambda = 6000
    assert 7487 + 6000 * 1 < 6848 + 6000 * 2 and 7487 - 6848 < 6000
    # Problem 3: the spherical update. The normalized sum maximizes the total cosine (Cauchy-Schwarz)
    vs = [(1.0, 0.0), (0.0, 1.0), (0.6, 0.8)]
    s = tuple(sum(c) for c in zip(*vs)); ls = math.hypot(*s)
    best_c = (s[0] / ls, s[1] / ls)
    tot = lambda c: sum(a * b for v in vs for a, b in zip(v, c))
    print(f"   sum {s}, length {ls:.4f}, normalized {tuple(round(x, 4) for x in best_c)}, total cosine {tot(best_c):.4f}; "
          f"with (0.6, 0.8): {tot((0.6, 0.8)):.4f}; mean {tuple(round(x / 3, 4) for x in s)} of length {ls / 3:.4f}")
    assert abs(tot(best_c) - ls) < 1e-12 and round(ls, 4) == 2.4083 and round(tot((0.6, 0.8)), 4) == 2.4
    assert tuple(round(x, 4) for x in best_c) == (0.6644, 0.7474) and round(ls / 3, 4) == 0.8028
    for i in range(3600):
        th = math.radians(i / 10)
        assert tot((math.cos(th), math.sin(th))) <= ls + 1e-12
    # Problem 4 (Exercise 16.4): two documents with no content term in common, joined by a centroid
    import math as _m
    unit = lambda v: tuple(x / _m.sqrt(sum(y * y for y in v)) for x in v)
    dot = lambda u, v: sum(a * b for a, b in zip(u, v))
    # terms: car, automobile, engine, wheel, bank
    d_car, d_auto = unit((1, 0, 1, 1, 0)), unit((0, 1, 1, 1, 0))
    d_car2, d_auto2, d_bank = unit((1, 0, 1, 0, 0)), unit((0, 1, 0, 1, 0)), unit((0, 0, 0, 0, 1))
    print(f"   cosines: car/automobile documents {dot(d_car, d_auto):.4f}; the pair with no shared term {dot(d_car2, d_auto2):.4f}")
    cen = mean([d_car, d_auto])
    c_other = d_bank
    for dd in (d_car2, d_auto2):
        assert d2(dd, cen) < d2(dd, c_other)
    print(f"   centroid of the first two {tuple(round(x, 4) for x in cen)}; squared distances of the unrelated pair to it "
          f"{d2(d_car2, cen):.4f}, {d2(d_auto2, cen):.4f}; to the other centroid {d2(d_car2, c_other):.4f}")
    assert round(dot(d_car, d_auto), 4) == 0.6667 and dot(d_car2, d_auto2) == 0
    assert tuple(round(x, 4) for x in cen) == (0.2887, 0.2887, 0.5774, 0.5774, 0.0)
    assert round(d2(d_car2, cen), 4) == 0.6086 == round(d2(d_auto2, cen), 4) and round(d2(d_car2, c_other), 4) == 2.0

    print('\n== Part 8 rewrite (Dec 2026)')
    close = lambda u, v, tol=1e-9: abs(u - v) <= tol
    # -- the first trace, seeds A and B (k-means): every cell of the table, exact
    hab = lloyd(PTS, ["A", "B"], verbose=False)
    trace1 = {
        1: dict(A=(0, 1.25, 1), B=(1.25, 0, 2), C=(13, 6.25, 2), D=(52, 37.25, 2), E=(22.25, 13, 2), F=(28.25, 18, 2)),
        2: dict(A=(0, 19.21, 1), B=(1.25, 10.76, 1), C=(13, 0.61, 2), D=(52, 8.01, 2), E=(22.25, 0.16, 2), F=(28.25, 1.16, 2)),
        3: dict(A=(0.3125, 27.0625, 1), B=(0.3125, 16.8125, 1), C=(9.3125, 2.5625, 2), D=(44.3125, 4.0625, 2),
                E=(17.3125, 0.3125, 2), F=(22.8125, 0.3125, 2))}
    assert [x[0] for x in hab] == [1, 2, 3]
    for it, cents, assign, _, _ in hab:
        for name, (da, db, cl) in trace1[it].items():
            assert close(d2(PTS[name], cents[0]), da) and close(d2(PTS[name], cents[1]), db), (it, name)
            assert assign[name] + 1 == cl, (it, name)
    assert [tuple(round(v, 4) for c in x[1] for v in c) for x in hab] == [(1, 1, 1.5, 2), (1, 1, 3.5, 4.6), (1.25, 1.5, 4, 5.25)]
    # RSS after each half-step: 74.5, 20.7, 11.19, 7.875, 7.875
    seq = [(round(x[3], 4), round(x[4], 4)) for x in hab]
    print(f"   first trace RSS (assignment, update): {seq}")
    assert seq == [(74.5, 20.7), (11.19, 7.875), (7.875, 7.875)]
    assert 0 + 0 + 6.25 + 37.25 + 13 + 18 == 74.5 and mean([PTS[n] for n in "BCDEF"]) == (3.5, 4.6)
    # the drops: the first update 5 x 10.76 = 53.8; B's move 10.76 - 1.25 = 9.51; the second update 0.625 + 2.69 = 3.315
    mv1 = d2(PTS["B"], (3.5, 4.6))
    assert close(mv1, 2 ** 2 + 2.6 ** 2) and round(mv1, 2) == 10.76 and close(5 * mv1, hab[0][3] - hab[0][4]) and round(5 * mv1, 1) == 53.8
    assert close(hab[0][4] - hab[1][3], 10.76 - 1.25) and round(10.76 - 1.25, 2) == 9.51
    mvA, mvB = d2((1, 1), (1.25, 1.5)), d2((3.5, 4.6), (4, 5.25))
    print(f"   second update: centroid moves {mvA:.4f} (2 members) and {mvB:.4f} (4 members); drop {2 * mvA + 4 * mvB:.4f}")
    assert (round(mvA, 4), round(mvB, 4)) == (0.3125, 0.6725) and (round(2 * mvA, 3), round(4 * mvB, 2)) == (0.625, 2.69)
    assert close(2 * mvA + 4 * mvB, hab[1][3] - hab[1][4]) and round(2 * mvA + 4 * mvB, 3) == 3.315
    # the figure: the RSS of {B, C, D, E, F} along the line from B to its mean is 20.7 + 5 |v - mean|^2, 53.8 above at B
    bcdef = [PTS[n] for n in "BCDEF"]
    for t in (0, 0.25, 0.5, 1, 1.5):
        v_ = tuple(b + t * (mm_ - b) for b, mm_ in zip(PTS["B"], (3.5, 4.6)))
        assert close(sum(d2(p_, v_) for p_ in bcdef), 20.7 + 5 * d2(v_, (3.5, 4.6)))
    # of the 31 two-way splits none is below 7.875; the next best is {A, B, C}, {D, E, F} at 10.67
    splits = sorted((sum(d2(PTS[n], mean([PTS[q] for q in g_])) for g_ in (left, [n for n in names if n not in left]) for n in g_), left)
                    for r_ in range(1, 6) for left in combinations(names, r_) if "A" in left)
    assert len(splits) == 31 and round(splits[0][0], 4) == 7.875 and splits[0][1] == ("A", "B")
    assert round(splits[1][0], 2) == 10.67 and splits[1][1] == ("A", "B", "C")
    # seeds B and D: C is at squared distance 6.25 from B and 13 from D, so the first assignment is already the local minimum
    assert d2(PTS["C"], PTS["B"]) == 6.25 and d2(PTS["C"], PTS["D"]) == 13
    assert groups(lloyd(PTS, ["B", "D"], verbose=False)[0][2]) == ["ABC", "DEF"]
    # the farthest pair is A and D
    assert max(combinations(names, 2), key=lambda pq: d2(PTS[pq[0]], PTS[pq[1]])) == ("A", "D")
    # -- the rectangle (both pages): RSS 36 against 4, nine times; sqrt(13) ~ 3.6; width 20: 400 against 4
    hr = lloyd(R, ["P1", "P2"], verbose=False)                     # both seeds on the left side
    assert sorted(sorted(n for n in R if hr[-1][2][n] == k) for k in range(2)) == [["P1", "P3"], ["P2", "P4"]]
    assert sorted(hr[-1][1]) == [(3.0, 0.0), (3.0, 2.0)] and hr[-1][4] == 36
    assert all(d2(R[n], hr[-1][1][hr[-1][2][n]]) == 9 and d2(R[n], hr[-1][1][1 - hr[-1][2][n]]) == 13 for n in R)
    good_r = lloyd(R, ["P1", "P3"], verbose=False)[-1][4]
    assert good_r == 4 and 36 / good_r == 9 and round(math.sqrt(13), 1) == 3.6
    assert 4 * (20 / 2) ** 2 == 400 and 4 * (2 / 2) ** 2 == 4
    # random seeding fails with probability 1/3 (2 of 6 pairs); k-means++ with 4/80 = 1/20; ten random restarts all fail
    assert p_rand == Fr(1, 3) and sum(bad(a_, b_) for a_, b_ in pairs) == 2 and len(pairs) == 6 and p_pp == Fr(1, 20)
    w0 = {q: d2(R["P1"], R[q]) for q in ("P2", "P3", "P4")}
    assert w0 == {"P2": 4, "P3": 36, "P4": 40} and sum(w0.values()) == 80
    assert [w0[q] / 80 for q in ("P2", "P3", "P4")] == [0.05, 0.45, 0.5]
    assert round(0.05 * 72 + 0.95 * 8, 10) == 11.2 and e_pot / 4 == Fr(14, 5) and float(e_pot / 4) == 2.8
    print(f"   (1/3)^10 = {(1 / 3) ** 10:.4e}")
    assert f"{(1 / 3) ** 10:.1e}" == "1.7e-05" and round((1 / 3) ** 10, 7) == 1.69e-05
    # -- the six points under k-means++ (k-means-in-practice table, rounded to three places as printed)
    assert [round(float(r[2]), 3) for r in rows] == [0.555, 0.508, 0.524, 0.0, 0.806, 0.845]
    assert [float(r[1]) for r in rows] == [116.75, 75.75, 36.75, 112.75, 43.75, 54.75]
    assert 1.25 + 13 + 22.25 + 28.25 == 64.75 and rows[0][2] == Fr(6475, 11675)
    assert round(52 / 112.75, 3) == 0.461 and rows[3][3] == Fr(52 * 4, 451)
    assert round(float(sum(r[2] for r in rows) / 6), 2) == 0.54 and p_rand == Fr(1, 3)
    assert round((32 / 3) / 7.875, 2) == 1.35                         # "a third more than the optimum"
    # -- the spherical example: x = (1, 0), a short centroid (0.3, 0) and a unit centroid at 35 degrees
    xs, c_short, c_unit = (1.0, 0.0), (0.3, 0.0), (math.cos(math.radians(35)), math.sin(math.radians(35)))
    cos35 = (xs[0] * c_unit[0] + xs[1] * c_unit[1]) / math.hypot(*c_unit)
    assert round(cos35, 4) == 0.8192 and round(cos35, 3) == 0.819 and close(math.hypot(*c_unit), 1)
    assert round(d2(xs, c_unit), 4) == 0.3617 and round(d2(xs, c_unit), 3) == 0.362
    assert close(d2(xs, c_short), 0.49) and round(d2(xs, c_short), 3) == 0.490 and d2(xs, c_unit) < d2(xs, c_short)
    # the squared distance minus 1 is |mu|^2 - 2 |mu| cos(theta): 0.490 - 1 and 0.362 - 1
    f_ = lambda L, th: L * L - 2 * L * math.cos(th)
    assert close(f_(0.3, 0), d2(xs, c_short) - 1) and close(f_(1, math.radians(35)), d2(xs, c_unit) - 1)
    assert all(f_(L1, 0.6) > f_(L2, 0.6) for L1, L2 in ((0.1, 0.3), (0.3, 0.5), (0.5, 0.8)))   # falls toward cos(theta)
    assert round(math.hypot(*u), 4) == 0.7071 and round(math.hypot(*u), 3) == 0.707 and u == (0.5, 0.5)
    # -- Problem 2's bounds for each j (k-means-in-practice)
    bounds_small = {j: Fr(table[j] - table[6], 6 - j) for j in (5, 4, 3, 2)}
    bounds_large = {j: Fr(table[6] - table[j], j - 6) for j in (8, 10, 12, 15, 20)}
    assert bounds_small == {5: 62, 4: Fr(110, 2), 3: Fr(155, 3), 2: Fr(319, 4)}
    assert [round(float(v), 2) for v in bounds_small.values()] == [62, 55, 51.67, 79.75]
    assert bounds_large == {8: Fr(55, 2), 10: Fr(130, 4), 12: Fr(175, 6), 15: Fr(246, 9), 20: Fr(330, 14)}
    assert [round(float(v), 2) for v in bounds_large.values()] == [27.5, 32.5, 29.17, 27.33, 23.57]
    assert {choose(Fr(l, 4)) for l in range(0, 4 * 400)} == {20, 15, 10, 6, 3, 2}   # 4, 5, 8 and 12 never selected
    # -- feature scaling: four points, the second coordinate in meters or in centimeters
    def best_split(pts):
        out_ = []
        for mask in range(1, 2 ** (len(pts) - 1)):
            parts = [[p_ for i, p_ in enumerate(pts) if not mask >> i & 1], [p_ for i, p_ in enumerate(pts) if mask >> i & 1]]
            out_.append((sum(d2(p_, mean(g_)) for g_ in parts for p_ in g_), sorted(parts)))
        return sorted(out_)
    meters = best_split([(0, 0), (0, 1), (10, 0), (10, 1)])
    cm = best_split([(0, 0), (0, 100), (10, 0), (10, 100)])
    by_parts = lambda res, parts: next(r_ for r_, pp in res if pp == sorted(parts))
    assert meters[0] == (1, [[(0, 0), (0, 1)], [(10, 0), (10, 1)]])
    assert by_parts(meters, [[(0, 0), (10, 0)], [(0, 1), (10, 1)]]) == 100
    assert cm[0] == (100, [[(0, 0), (10, 0)], [(0, 100), (10, 100)]])
    assert by_parts(cm, [[(0, 0), (0, 100)], [(10, 0), (10, 100)]]) == 10000
    # -- values the k-means page prints at fewer places than the asserts above check them
    assert [round(best_by_k[k][0], d_) for k, d_ in zip(range(1, 7), (2, 3, 3, 3, 1, 0))] == [36.71, 7.875, 2.458, 1.125, 0.5, 0]
    assert round(drop, 3) == 5.417 and close(d2(PTS["D"], (4, 5.25)), 1 ** 2 + 1.75 ** 2) and d2(PTS["D"], (4, 5.25)) == 4.0625
    assert round(float(rss_line(bs)), 2) == 38.67 and round(91 / 3, 2) == 30.33 and round(19 / 3, 2) == 6.33
    assert (abs(24 - 9), abs(40 - 24), abs(Fr(33, 2) - 9)) == (15, 16, Fr(15, 2))   # Problem 2(a): 24 is 15 from 9, 16 from 40
    assert (round(149 / 36, 2), round(41 / 9, 2)) == (4.14, 4.56)
    hde = lloyd(PTS, ["D", "E"], verbose=False)
    assert [round(v, 2) for c in hde[-1][1] for v in c] == [4.33, 5.67, 1.83, 2.33]
    # the fourth iteration of the second trace, rounded to two decimals as printed
    for name, (da, db, cl_) in trace2[4].items():
        assert (round(d2(PTS[name], hde[3][1][0]), 2), round(d2(PTS[name], hde[3][1][1]), 2)) == (da, db), name
    # -- what an iteration costs (k-means): 7,487 x 3,000 x 6 multiply-adds, about 135 million
    assert 7487 * 3000 * 6 == 134_766_000 and round(7487 * 3000 * 6 / 1e6) == 135
    print("   part 8 asserts passed")
