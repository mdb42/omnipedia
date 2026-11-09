"""Small worked examples for the K-means articles (exact arithmetic where possible).

1. The six-point trace in k-means.md: assignments, distances, centroids and RSS per step,
   and the decomposition RSS(v) = RSS(mean) + n |mean - v|^2 that shows how much each
   update step lowers RSS.
2. The 6-by-2 rectangle: a stable bad clustering (local minimum) and the probability that
   random seeding and k-means++ (D^2) seeding start in it.
3. Spherical versus Euclidean assignment with a short centroid (k-means-in-practice.md).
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
