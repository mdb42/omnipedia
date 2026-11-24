"""Initialization and variation in tree-based GP: measurements for the article
gp-initialization-and-variation.

Uses gp.py (same directory); conventions (depth of root = 0, grow's terminal probability
|T|/(|T|+|F|), ramped half-and-half round robin) are documented there.

Primitive sets
  A: F = {+, -, *, %}, T = {x, R}, R an ephemeral constant uniform on [-1, 1).
  B: F = {+, -, *, %}, T = {x1, ..., x8, R}  (many terminals).

Part 1. Shape distributions over 10,000 trees each (seed 1 for every method):
        full with depth limits ramped 2..6 (2,000 per depth), grow with limit 6,
        ramped half-and-half 2..6, all on set A; grow with limit 6 on set B.
        Depth histogram, size quantiles and mean, a binned size histogram, the share of
        single-node trees and the share of structural duplicates (constants ignored).
        Also ramped half-and-half with grow's root forced to be a function (a common
        variant).
        For grow, the expected size without a depth limit (Luke 2000, Theorem 1):
        g = p * b, where p = |F|/(|F|+|T|) and b = mean arity; E = 1/(1-g) if g < 1.
Part 2. Crossover-point bias on the ramped half-and-half population of Part 1:
        share of leaves, and the expected size of the subtree a crossover point selects,
        exactly (averaged over trees), under uniform selection and under the 90/10 rule.
Part 3. Worked examples of each operator on two fixed parents.
Part 4. Effect on size: 10,000 applications of each operator to parents drawn uniformly
        from the Part 1 ramped population (the same 10,000 pairs for every operator, drawn
        with seed 2; operator randomness from seed 3): mean parent and child size, mean
        change, share of children larger / smaller than their (first) parent, and share
        identical to it.
Part 5. Expected sizes under a depth limit, derived and checked. In grow, every node above
        the limit is a function with probability p = |F|/(|F|+|T|) and then has b children,
        so the expected number of nodes at depth i is g^i with g = p b, for i <= D, and every
        node at depth D is a terminal; the expected size is sum_{i=0}^{D} g^i. Printed for
        D = 2..6 on set A against the mean of 10,000 grow trees per depth (random.Random(5)),
        for D = 6 on set B, and combined into the expected mean size of the ramped
        half-and-half population (half full trees of size 2^(D+1) - 1, half grow).

Run: python tools/experiments/evolution/gp_init.py   (about half a minute)
"""
import math
import random
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gp  # noqa: E402

N = 10000


def set_a():
    return gp.arithmetic_set(("x",), erc=(-1.0, 1.0))


def set_b():
    return gp.arithmetic_set(tuple(f"x{i}" for i in range(1, 9)), erc=(-1.0, 1.0))


def shape(t):
    """Prefix string with every constant replaced by R."""
    if not t.children:
        return "R" if isinstance(t.prim, gp.Constant) else t.prim.name
    return "(" + " ".join([t.prim.name] + [shape(c) for c in t.children]) + ")"


BINS = [(1, 1), (3, 3), (5, 7), (9, 15), (17, 31), (33, 63), (65, 127)]


def describe(name, trees):
    depths = Counter(t.depth() for t in trees)
    sizes = [t.size() for t in trees]
    q = statistics.quantiles(sizes, n=4)
    shapes = Counter(shape(t) for t in trees)
    dup = len(trees) - len(shapes)
    print(f"  {name}")
    print("    depth:", "  ".join(f"{d}:{depths.get(d, 0)}" for d in range(7)))
    print(f"    size: min {min(sizes)}  Q1 {q[0]:g}  median {statistics.median(sizes):g}  "
          f"Q3 {q[2]:g}  max {max(sizes)}  mean {statistics.mean(sizes):.2f}")
    hist = [sum(lo <= s <= hi for s in sizes) for lo, hi in BINS]
    print("    size bins:", "  ".join(f"{lo}-{hi}:{h}" if lo != hi else f"{lo}:{h}"
                                      for (lo, hi), h in zip(BINS, hist)))
    print(f"    single-node trees {sizes.count(1) / len(trees):.1%};  structural duplicates "
          f"{dup / len(trees):.1%} ({len(shapes)} distinct shapes)")
    return sizes


def part1():
    print("Part 1. Shape distributions (10,000 trees each)")
    a, b = set_a(), set_b()
    rng = random.Random(1)
    full = [gp.full(a, 2 + i % 5, rng) for i in range(N)]
    describe("full, depth limits 2..6, set A", full)
    rng = random.Random(1)
    grow = [gp.grow(a, 6, rng) for _ in range(N)]
    describe("grow, limit 6, set A", grow)
    rng = random.Random(1)
    rhh = gp.ramped_half_and_half(a, N, rng, 2, 6)
    describe("ramped half-and-half 2..6, set A", rhh)
    rng = random.Random(1)
    k = 5
    rootf = []
    for i in range(N):
        d = 2 + i % k
        if (i // k) % 2 == 0:
            rootf.append(gp.full(a, d, rng))
        else:  # grow below a root that is always a function
            f = rng.choice(a.functions)
            rootf.append(gp.Node(f, [gp.grow(a, d - 1, rng) for _ in range(f.arity)]))
    describe("ramped half-and-half 2..6, set A, grow root always a function", rootf)
    rng = random.Random(1)
    growb = [gp.grow(b, 6, rng) for _ in range(N)]
    describe("grow, limit 6, set B (9 terminals)", growb)
    for name, ps in (("A", a), ("B", b)):
        nF, nT = len(ps.functions), len(ps.terminals)
        p = nF / (nF + nT)
        g = p * 2
        e = f"{1 / (1 - g):.3f}" if g < 1 else "infinite"
        print(f"  unbounded grow, set {name}: p = {nF}/{nF + nT} = {p:.4f}, g = {g:.4f}, "
              f"expected size {e}")
    print()
    return rhh


def part2(rhh):
    print("Part 2. Crossover-point bias (ramped half-and-half population)")
    leaf_share, uni, koza = [], [], []
    total_nodes = total_leaves = 0
    for t in rhh:
        ns = gp.nodes(t)
        sizes = [n.size() for n in ns]
        leaves = [s for n, s in zip(ns, sizes) if not n.children]
        internal = [s for n, s in zip(ns, sizes) if n.children]
        total_nodes += len(ns)
        total_leaves += len(leaves)
        leaf_share.append(len(leaves) / len(ns))
        uni.append(statistics.mean(sizes))
        koza.append(0.9 * statistics.mean(internal) + 0.1 * 1 if internal else 1.0)
    pl = statistics.mean(leaf_share)
    print(f"  leaves: {total_leaves / total_nodes:.1%} of all nodes; mean per-tree share "
          f"{pl:.1%}")
    print(f"  uniform selection: P(point is a leaf) = {pl:.3f} on average; "
          f"P(both points leaves) for two independent parents = {pl ** 2:.3f}")
    print(f"  90/10 rule: P(point is a leaf) = 0.100; both leaves = 0.010")
    print(f"  expected size of the selected subtree, averaged over trees: uniform "
          f"{statistics.mean(uni):.2f}, 90/10 {statistics.mean(koza):.2f}")
    print()


def part3():
    print("Part 3. Worked examples")
    ps = set_a()
    p1 = gp.parse("(+ (* x x) (- x 1))", ps)
    p2 = gp.parse("(* (+ x 0.5) (% x 2))", ps)
    print("  P1 =", gp.to_prefix(p1), "  nodes:",
          ", ".join(f"{i}:{gp.to_prefix(n)}" for i, n in enumerate(gp.nodes(p1))))
    print("  P2 =", gp.to_prefix(p2), "  nodes:",
          ", ".join(f"{i}:{gp.to_prefix(n)}" for i, n in enumerate(gp.nodes(p2))))
    print("  crossover, P1 point 4, P2 point 1:",
          gp.to_prefix(gp.replace_at(p1, 4, gp.subtree_at(p2, 1))))
    print("  crossover, P2 point 1, P1 point 4:",
          gp.to_prefix(gp.replace_at(p2, 1, gp.subtree_at(p1, 4))))
    print("  crossover, P1 point 2 (leaf), P2 point 6 (leaf):",
          gp.to_prefix(gp.replace_at(p1, 2, gp.subtree_at(p2, 6))))
    big = gp.replace_at(p1, 2, p2)
    print(f"  crossover, P1 point 2 (leaf), P2 point 0 (root): {gp.to_prefix(big)}, "
          f"size {big.size()}, depth {big.depth()}")
    new = gp.parse("(% x (+ x x))", ps)
    print("  subtree mutation, P1 point 1, new subtree", gp.to_prefix(new), ":",
          gp.to_prefix(gp.replace_at(p1, 1, new)))
    pm = p1.copy()
    pm.children[0].prim = ps.by_name["%"]
    print("  point mutation, P1 node 1 * -> %:", gp.to_prefix(pm))
    print("  hoist, P1 point 4:", gp.to_prefix(gp.subtree_at(p1, 4)))
    print("  shrink, P1 point 1 -> x:", gp.to_prefix(gp.replace_at(p1, 1, gp.parse("x", ps))))
    # the library's random versions, seeded, for the record
    rng = random.Random(3)
    print("  seeded library calls (seed 3): crossover",
          gp.to_prefix(gp.crossover(p1, p2, rng)), "| subtree mutation",
          gp.to_prefix(gp.subtree_mutation(p1, ps, rng)), "| point mutation (rate 0.3)",
          gp.to_prefix(gp.point_mutation(p1, ps, rng, 0.3)), "| hoist",
          gp.to_prefix(gp.hoist_mutation(p1, rng)), "| shrink",
          gp.to_prefix(gp.shrink_mutation(p1, ps, rng)))
    print()


def part4(rhh):
    print("Part 4. Effect of each operator on size (10,000 applications each)")
    ps = set_a()
    ops = {
        "subtree crossover, 90/10": lambda a, b, r: gp.crossover(a, b, r, 0.9),
        "subtree crossover, uniform": lambda a, b, r: gp.crossover(a, b, r, None),
        "subtree mutation (grow, depth 4)": lambda a, b, r: gp.subtree_mutation(a, ps, r),
        "point mutation (rate 0.1)": lambda a, b, r: gp.point_mutation(a, ps, r, 0.1),
        "hoist mutation": lambda a, b, r: gp.hoist_mutation(a, r),
        "shrink mutation": lambda a, b, r: gp.shrink_mutation(a, ps, r),
    }
    pick = random.Random(2)
    pairs = [(rhh[pick.randrange(N)], rhh[pick.randrange(N)]) for _ in range(N)]
    print("  operator                           parent  child  change  larger smaller same")
    for name, op in ops.items():
        rng = random.Random(3)
        ps_, cs, larger, smaller, same = [], [], 0, 0, 0
        for a, b in pairs:
            c = op(a, b, rng)
            ps_.append(a.size())
            cs.append(c.size())
            larger += c.size() > a.size()
            smaller += c.size() < a.size()
            same += gp.to_prefix(c, 17) == gp.to_prefix(a, 17)
        mp, mc = statistics.mean(ps_), statistics.mean(cs)
        print(f"  {name:34s} {mp:6.2f} {mc:6.2f} {mc - mp:+7.2f}  {larger / N:6.1%} "
              f"{smaller / N:6.1%} {same / N:5.1%}")
    print()


def part5():
    print("Part 5. Expected sizes under a depth limit")
    full_sizes, grow_exp = [], []
    for name, ps in (("A", set_a()), ("B", set_b())):
        nF, nT = len(ps.functions), len(ps.terminals)
        g = nF / (nF + nT) * 2
        depths = range(2, 7) if name == "A" else (6,)
        for D in depths:
            e = sum(g ** i for i in range(D + 1))
            # A separate stream per limit and set (Nov 2026 review): with one seed for all,
            # the samples shared their random numbers and erred in the same direction.
            rng = random.Random(500 + 10 * (name == "B") + D)
            sizes = [gp.grow(ps, D, rng).size() for _ in range(N)]
            m = statistics.mean(sizes)
            se = statistics.stdev(sizes) / math.sqrt(N)
            assert abs(m - e) < 3 * se, (name, D, m, e, se)
            print(f"  set {name}, grow, limit {D}: g = {g:.4f}, expected size {e:.3f}, "
                  f"measured mean {m:.3f} (standard error {se:.3f})")
            if name == "A":
                grow_exp.append(e)
                full_sizes.append(2 ** (D + 1) - 1)
    fm, gm = statistics.mean(full_sizes), statistics.mean(grow_exp)
    print(f"  ramped 2..6, set A: full mean {fm:.3f}, grow expected mean {gm:.3f}, "
          f"ramped expected mean {(fm + gm) / 2:.3f}")
    print()


def fisher_two_sided(a, b, n):
    """Two-sided Fisher exact test for a of n against b of n successes."""
    from math import comb
    k = a + b

    def prob(i):
        return comb(n, i) * comb(n, k - i) / comb(2 * n, k)
    lo, hi = max(0, k - n), min(n, k)
    obs = prob(a)
    return sum(prob(i) for i in range(lo, hi + 1) if prob(i) <= obs * (1 + 1e-9))


def reference_pass(rhh):
    print('\n== Reference pass (Nov 2026)')
    # 1. Sizes of full trees with binary functions: sum of 2^i = 2^(d+1) - 1.
    assert [sum(2 ** i for i in range(d + 1)) for d in range(2, 7)] == [7, 15, 31, 63, 127]
    # 2. E[n_i] = g^i, so the expected grow size is the partial geometric sum; unlimited
    #    size 1/(1 - g); PTC1 with E = 20 and four binary functions.
    g = (4 / 6) * 2
    assert round(sum(g ** i for i in range(7)), 2) == 19.47
    assert abs(sum(g ** i for i in range(7)) - (g ** 7 - 1) / (g - 1)) < 1e-12
    gb = (4 / 13) * 2
    assert round(1 / (1 - gb), 1) == 2.6
    p = (1 - 1 / 20) / 2
    assert p == 0.475 and abs(1 / (1 - p * 2) - 20) < 1e-9
    assert 1 - 1 / 20 <= 2  # the condition for p <= 1 with four binary functions
    assert round(0.1 * 0.1, 2) == 0.01  # leaf-for-leaf share under the 90/10 rule
    print("  geometric sums: grow limit 6 = 19.47; nine terminals unlimited = 2.6; PTC1 p = 0.475")
    # 3. Leaf-for-leaf swaps under uniform points.
    assert round(0.615 ** 2, 2) == 0.38
    # 4. Crossover leaves the expected size unchanged: the mean of (child - first parent)
    #    over the 10,000 pairs of Part 4 is within three standard errors of zero.
    pick = random.Random(2)
    pairs = [(rhh[pick.randrange(N)], rhh[pick.randrange(N)]) for _ in range(N)]
    for name, p_int, shown, shown_se in (("90/10", 0.9, 0.03, 0.12), ("uniform", None, 0.11, 0.09)):
        rng = random.Random(3)
        diffs = [gp.crossover(a, b, rng, p_int).size() - a.size() for a, b in pairs]
        m = statistics.mean(diffs)
        se = statistics.stdev(diffs) / math.sqrt(N)
        print(f"  crossover, {name}: mean change {m:+.3f}, standard error {se:.3f}")
        assert abs(m - shown) < 0.011, m
        assert round(se, 2) == shown_se
        assert abs(m) < 3 * se
    # 5. Hits in the crossover-versus-mutation table (gp_xo_vs_mut.py): 19 against 17 of 30 at
    #    population 50, and 30 against 28 of 30 at population 500. Two-sided Fisher exact test.
    p50, p500 = fisher_two_sided(19, 17, 30), fisher_two_sided(30, 28, 30)
    print(f"  Fisher exact, 19/30 vs 17/30: p = {p50:.3f}; 30/30 vs 28/30: p = {p500:.3f}")
    assert round(p50, 2) == 0.79 and round(p500, 2) == 0.49
    assert abs(p500 - 2 * math.comb(30, 2) / math.comb(60, 2)) < 1e-12

    # 6. Second-opinion pass (Nov 2026). Branching-process prediction for grow without a limit:
    #    q_{n+1} = 1/3 + 2/3 q_n^2, q_0 = 0; P(depth >= 6) = 1 - q_6 = 0.515, extinction probability 1/2.
    q = 0.0
    for _ in range(6):
        q = 1 / 3 + 2 / 3 * q * q
    assert round(1 - q, 3) == 0.515
    assert round(1 - q - 0.5, 3) == 0.015  # finite trees that still reach depth 6
    qq = 0.0
    for _ in range(2000):
        qq = 1 / 3 + 2 / 3 * qq * qq
    assert abs(qq - 0.5) < 1e-3
    rng = random.Random(1)
    grow6 = [gp.grow(set_a(), 6, rng) for _ in range(N)]  # the Part 1 grow trees (same seed)
    reach = sum(t.depth() == 6 for t in grow6)
    assert reach == 5107
    print(f"  branching process: P(reach depth 6) = {1 - q:.4f}; measured {reach / N:.4f}")
    #    Subtree mutation: predicted change E[new grow tree, limit 4] - E[removed subtree, uniform point].
    e_new = sum((4 / 3) ** i for i in range(5))
    uni = statistics.mean(statistics.mean(n.size() for n in gp.nodes(t)) for t in rhh)
    assert round(e_new, 2) == 9.64 and round(uni, 2) == 3.39 and round(e_new - uni, 2) == 6.25
    pick = random.Random(2)
    pairs = [(rhh[pick.randrange(N)], rhh[pick.randrange(N)]) for _ in range(N)]
    rng = random.Random(3)
    diffs = [gp.subtree_mutation(a, set_a(), rng).size() - a.size() for a, b in pairs]
    assert round(statistics.mean(diffs), 2) == 6.33  # the Part 4 measurement, same pairs and seed
    print(f"  subtree mutation predicted change {e_new:.2f} - {uni:.2f} = {e_new - uni:.2f} "
          f"(measured {statistics.mean(diffs):+.2f})")


def main():
    rhh = part1()
    part2(rhh)
    part3()
    part4(rhh)
    part5()
    reference_pass(rhh)


if __name__ == "__main__":
    main()
