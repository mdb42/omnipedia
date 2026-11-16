"""Program trees: worked examples for the article program-trees-in-genetic-programming.

Uses gp.py (same directory). Deterministic: the only sampling (Part 5) uses
random.Random(742).

Part 1. One program, (+ (* x x) (+ x 1)), in prefix, linear prefix and infix form, with its
        size, depth and the depth of every node.
Part 2. Fitness cases: four programs evaluated against x^2 + x + 1 at
        x = -1, -0.5, 0, 0.5, 1; fitness = sum of absolute errors.
Part 3. Protected division: (% x (- x x)) and (% 1 (- x 0.3)) near x = 0.3.
Part 4. Closure and types: every subtree crossover between
        P1 = (if (> x 0) x (- 0 x)) and P2 = (+ x 1), in both directions, checked against
        the types num and bool. Counts how many children are ill-typed, and how many
        crossover-point pairs a strongly typed system (points must return the same type)
        would allow. Also the four-argument IFLTE version of |x|.
Part 5. Node-count bounds by depth: maximum size for largest arity 2 and 3, minimum size of a
        tree of depth exactly d for smallest arity 1 and 2; and sizes of 10,000 full trees of
        depth 4 over {+, -, *, %, sin, cos} (mixed arity).
Part 6. Size of the search space: number of distinct trees of depth <= d over {+, -, *, %}
        and {x, 1}.
Part 7. GP vs GA: crossing a tree with itself. All point pairs of
        (+ (* x x) (+ x 1)) with itself: how many distinct children, and their sizes.
Part 8. Running a tree at x = 2: the recursive interpreter's order of evaluation (each node
        after its arguments, children left to right), and the flat preorder sequence
        + * x x + x 1 executed with a stack, scanning from right to left.
Part 9. Trees against functions: the number of distinct trees of depth <= d over
        {+, -, *, %} and {x, 1}, and the number of distinct functions they compute, for
        d = 0..3. Two trees compute the same function here when their values at eight fixed
        points (x = -2.7, -1.3, -0.6, 0.35, 0.8, 1.9, 2.6, 3.3) are equal, computed
        exactly with rational arithmetic (twelve points give the same counts). A function is determined by the functions of its children, so the depth-d
        functions are built from the distinct depth-(d-1) functions, not from all trees.

Run: python tools/experiments/evolution/gp_trees.py
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gp  # noqa: E402


def part1(ps):
    print("Part 1. One program in three notations")
    t = gp.parse("(+ (* x x) (+ x 1))", ps)
    print("  prefix:       ", gp.to_prefix(t))
    print("  linear prefix:", " ".join(n.prim.name for n in gp.nodes(t)))
    print("  infix:        ", gp.to_infix(t))
    print("  size", t.size(), " depth", t.depth())
    print("  preorder nodes with depths:",
          ", ".join(f"{n.prim.name}@{d}" for n, d in zip(gp.nodes(t), gp.node_depths(t))))
    print()


def part2(ps):
    print("Part 2. Fitness cases for the target x^2 + x + 1")
    xs = [-1.0, -0.5, 0.0, 0.5, 1.0]
    target = [x * x + x + 1 for x in xs]
    print("  x       :", "  ".join(f"{x:6.2f}" for x in xs))
    print("  target  :", "  ".join(f"{y:6.2f}" for y in target))
    for s in ["(+ x 1)", "(* x (+ x 1))", "(+ (* x x) 1)", "(+ (% x x) (* x (+ x 1)))"]:
        t = gp.parse(s, ps)
        out = [gp.evaluate(t, {"x": x}) for x in xs]
        err = sum(abs(o - y) for o, y in zip(out, target))
        print(f"  {s:28s}", "  ".join(f"{o:6.2f}" for o in out), f"  error {err:.2f}")
    print()


def part3(ps):
    print("Part 3. Protected division")
    t = gp.parse("(% x (- x x))", ps)
    print("  (% x (- x x)) at x = -2, 0, 3.5:",
          [gp.evaluate(t, {"x": x}) for x in (-2.0, 0.0, 3.5)])
    try:
        x = 3.5
        x / (x - x)
    except ZeroDivisionError as e:
        print("  unprotected x / (x - x):", type(e).__name__, e)
    t = gp.parse("(% 1 (- x 0.3))", ps)
    for x in (0.29, 0.2999, 0.3, 0.3001, 0.31):
        print(f"  (% 1 (- x 0.3)) at x = {x}: {gp.evaluate(t, {'x': x}):.6g}")
    print()


def typed_set():
    num_fns = [
        gp.Function("+", 2, lambda a, b: a + b, "+"),
        gp.Function("-", 2, lambda a, b: a - b, "-"),
        gp.Function(">", 2, lambda a, b: a > b, ">"),
        gp.Function("if", 3, lambda c, a, b: a if c else b),
    ]
    return gp.PrimitiveSet(num_fns, [gp.Variable("x"), gp.Constant(0.0), gp.Constant(1.0)])


RET = {"+": "num", "-": "num", ">": "bool", "if": "num"}
ARGS = {"+": ["num", "num"], "-": ["num", "num"], ">": ["num", "num"],
        "if": ["bool", "num", "num"]}


def rtype(n):
    return RET.get(n.prim.name, "num")


def well_typed(n, want="num"):
    if rtype(n) != want:
        return False
    return all(well_typed(c, a) for c, a in zip(n.children, ARGS.get(n.prim.name, [])))


def slot_types(t):
    """Required type at each preorder position (root must be num)."""
    out = []

    def walk(n, want):
        out.append(want)
        for c, a in zip(n.children, ARGS.get(n.prim.name, [])):
            walk(c, a)
    walk(t, "num")
    return out


def part4():
    print("Part 4. Closure: untyped crossover with a Boolean-valued function")
    ps = typed_set()
    p1 = gp.parse("(if (> x 0) x (- 0 x))", ps)
    p2 = gp.parse("(+ x 1)", ps)
    print("  P1 =", gp.to_prefix(p1), " evaluates |x|:",
          [gp.evaluate(p1, {"x": x}) for x in (-2.0, 0.0, 3.0)])
    total = bad = typed_ok = 0
    examples = []
    for a, b in ((p1, p2), (p2, p1)):
        slots = slot_types(a)
        bn = gp.nodes(b)
        for i in range(a.size()):
            for j in range(b.size()):
                child = gp.replace_at(a, i, bn[j])
                total += 1
                ok = well_typed(child)
                if not ok:
                    bad += 1
                    examples.append(gp.to_prefix(child))
                if rtype(bn[j]) == slots[i]:
                    typed_ok += 1
                    assert ok
    print(f"  crossover-point pairs (both directions): {total}; ill-typed children: {bad}"
          f" ({bad / total:.0%})")
    print(f"  pairs a strongly typed system allows: {typed_ok}; all of them give "
          f"well-typed children")
    print("  ill-typed children:", "; ".join(examples))
    iflte = gp.Function("iflte", 4, lambda a, b, c, d: c if a < b else d)
    ps4 = gp.PrimitiveSet([iflte, gp.Function("-", 2, lambda a, b: a - b)],
                          [gp.Variable("x"), gp.Constant(0.0)])
    t = gp.parse("(iflte x 0 (- 0 x) x)", ps4)
    print("  numeric-only alternative", gp.to_prefix(t), "at x = -2, 0, 3:",
          [gp.evaluate(t, {"x": x}) for x in (-2.0, 0.0, 3.0)])
    print()


def part5():
    print("Part 5. Node counts by depth")
    print("  d   max(a=2)  max(a=3)  min exact d (m=2)  min exact d (m=1)")
    for d in range(7):
        print(f"  {d}   {gp.max_nodes([2], d):8d}  {gp.max_nodes([3], d):8d}"
              f"  {1 + 2 * d:17d}  {1 + d:17d}")
    fns = [gp.Function(n, 2, f) for n, f in
           (("+", lambda a, b: a + b), ("-", lambda a, b: a - b),
            ("*", lambda a, b: a * b), ("%", gp.pdiv))]
    fns += [gp.Function("sin", 1, math.sin), gp.Function("cos", 1, math.cos)]
    ps = gp.PrimitiveSet(fns, [gp.Variable("x")])
    rng = random.Random(742)
    sizes = [gp.full(ps, 4, rng).size() for _ in range(10000)]
    q = statistics.quantiles(sizes, n=4)
    print(f"  10,000 full trees of depth 4 over {{+,-,*,%,sin,cos}}: size min {min(sizes)}, "
          f"Q1 {q[0]:.0f}, median {statistics.median(sizes):.0f}, Q3 {q[2]:.0f}, "
          f"max {max(sizes)}, mean {statistics.mean(sizes):.2f}; "
          f"bounds for depth 4: {1 + 4} to {gp.max_nodes([2], 4)}")
    # expected size of a full tree: each function node has expected arity 10/6
    b = (4 * 2 + 2 * 1) / 6
    print(f"  expected size from mean arity b = {b:.4f}: "
          f"sum b^i, i=0..4 = {sum(b ** i for i in range(5)):.2f}")
    print()


def part6():
    print("Part 6. Distinct trees of depth <= d over {+,-,*,%} and {x, 1}")
    for d in range(5):
        n = gp.count_trees([2, 2, 2, 2], 2, d)
        print(f"  d = {d}: {n:,}" + (f"  (about 10^{math.log10(n):.1f})" if n > 1e6 else ""))
    print()


def part7(ps):
    print("Part 7. Crossing a tree with itself")
    t = gp.parse("(+ (* x x) (+ x 1))", ps)
    ns = gp.nodes(t)
    kids = [gp.to_prefix(gp.replace_at(t, i, ns[j]))
            for i in range(len(ns)) for j in range(len(ns))]
    sizes = sorted({gp.parse(k, ps).size() for k in kids})
    distinct = set(kids)
    print(f"  {len(kids)} point pairs, {len(distinct)} distinct children "
          f"(the parent itself is {sum(k == gp.to_prefix(t) for k in kids)} of them); "
          f"child sizes {sizes}")
    rng = random.Random(742)
    for _ in range(3):
        i, j = rng.randrange(len(ns)), rng.randrange(len(ns))
        print(f"  points {i},{j}: {gp.to_prefix(gp.replace_at(t, i, ns[j]))}")
    a = "11010011"
    print(f"  GA one-point crossover of {a} with itself gives {a} at every cut point")
    print()


def part8(ps):
    print("Part 8. Running (+ (* x x) (+ x 1)) at x = 2")
    t = gp.parse("(+ (* x x) (+ x 1))", ps)
    order = []

    def ev(n, idx):
        vals = []
        nxt = idx + 1
        for c in n.children:
            v, nxt = ev(c, nxt)
            vals.append(v)
        v = gp.evaluate(n, {"x": 2.0})
        order.append((idx, n.prim.name, vals, v))
        return v, nxt
    ev(t, 0)
    print("  recursive interpreter, in the order nodes finish (preorder index, symbol, args, value):")
    for k, (idx, name, vals, v) in enumerate(order, 1):
        print(f"    {k}: node {idx} {name} args {vals} -> {v:g}")
    seq = [n.prim for n in gp.nodes(t)]
    stack = []
    print("  flat preorder, scanned right to left with a stack (top at the right):")
    for p in reversed(seq):
        if p.arity == 0:
            stack.append(gp.evaluate(gp.Node(p), {"x": 2.0}))
        else:
            args = [stack.pop() for _ in range(p.arity)]
            stack.append(p.fn(*args))
        print(f"    read {p.name:>2}: stack {[f'{v:g}' for v in stack]}")
    print()


def part9():
    print("Part 9. Distinct trees and distinct functions, {+,-,*,%} and {x, 1}")
    # Exact rational arithmetic: with floats, rounding residues such as (x+1)*x - (x*x + x)
    # = 1e-16 instead of 0 would count as extra functions (14,505 instead of 14,494).
    from fractions import Fraction
    xs = tuple(Fraction(s) for s in ("-2.7", "-1.3", "-0.6", "0.35", "0.8", "1.9", "2.6", "3.3"))

    def pdiv(a, b):
        return Fraction(1) if b == 0 else a / b
    ops = [lambda a, b: a + b, lambda a, b: a - b, lambda a, b: a * b, pdiv]
    funcs = {xs, tuple(Fraction(1) for _ in xs)}
    for d in range(4):
        n = gp.count_trees([2, 2, 2, 2], 2, d)
        print(f"  depth <= {d}: {n:,} trees, {len(funcs):,} distinct functions")
        if d == 3:
            break
        vals = list(funcs)
        new = set(funcs)
        for op in ops:
            for u in vals:
                for v in vals:
                    new.add(tuple(op(a, b) for a, b in zip(u, v)))
        funcs = new
    print(f"  trees per function at depth <= 3: {n / len(funcs):.1f}")
    print()


def reference_pass(ps):
    print('\n== Reference pass (Nov 2026)')
    import itertools
    # 1. The six ill-typed children of P1 x P2, listed in full on the page.
    tps = typed_set()
    p1 = gp.parse("(if (> x 0) x (- 0 x))", tps)
    p2 = gp.parse("(+ x 1)", tps)
    assert p1.size() == 8 and p2.size() == 3 and 2 * p1.size() * p2.size() == 48
    bad = []
    for a, b in ((p1, p2), (p2, p1)):
        for i in range(a.size()):
            for n in gp.nodes(b):
                child = gp.replace_at(a, i, n)
                if not well_typed(child):
                    bad.append(gp.to_prefix(child))
    assert bad == ["(if (+ x 1) x (- 0 x))", "(if x x (- 0 x))", "(if 1 x (- 0 x))",
                   "(> x 0)", "(+ (> x 0) 1)", "(+ x (> x 0))"], bad
    print("  ill-typed children:", "; ".join(bad))
    # 2. Right-to-left stack scan of the flat preorder sequence: one value left, equal to the
    #    recursive interpreter's (the induction on the page), on 2,000 random trees.
    six = gp.PrimitiveSet(
        list(ps.functions) + [gp.Function("sin", 1, math.sin), gp.Function("cos", 1, math.cos)],
        list(ps.terminals))
    rng = random.Random(11)
    for k in range(2000):
        t = gp.grow(six, 5, rng) if k % 2 else gp.full(six, 1 + k % 4, rng)
        x = rng.uniform(-2, 2)
        stack = []
        for p in reversed([n.prim for n in gp.nodes(t)]):
            if p.arity == 0:
                stack.append(gp.evaluate(gp.Node(p), {"x": x}))
            else:
                stack.append(p.fn(*[stack.pop() for _ in range(p.arity)]))
        assert len(stack) == 1 and stack[0] == gp.evaluate(t, {"x": x})
    print("  stack scan = recursive evaluation on 2,000 random trees (arities 1 and 2)")
    # 3. Expected size of a full tree of depth 4 with b = 5/3 children per function node.
    b = (4 * 2 + 2 * 1) / 6
    terms = [b ** i for i in range(5)]
    assert [round(v, 3) for v in terms] == [1.0, 1.667, 2.778, 4.63, 7.716]
    assert round(sum(terms), 2) == 17.79
    print("  full trees, depth 4: terms", [round(v, 3) for v in terms], "sum", round(sum(terms), 2))
    # 4. Size bounds: every sampled tree of depth d lies between 1 + m d and (a^(d+1) - 1)/(a - 1).
    for k in range(2000):
        t = gp.grow(six, 6, rng)
        d = t.depth()
        assert 1 + 1 * d <= t.size() <= 2 ** (d + 1) - 1
        t = gp.grow(ps, 6, rng)
        d = t.depth()
        assert 1 + 2 * d <= t.size() <= 2 ** (d + 1) - 1
    print("  size bounds 1 + m d <= size <= 2^(d+1) - 1 hold on 4,000 grow trees")
    # 5. Disjunctive normal form: every Boolean function of 3 variables from AND, OR, NOT.
    rows = list(itertools.product([False, True], repeat=3))
    for table in itertools.product([False, True], repeat=8):
        true_rows = [r for r, v in zip(rows, table) if v]

        def dnf(xs):
            if not true_rows:
                return xs[0] and (not xs[0])
            return any(all(x if want else (not x) for x, want in zip(xs, r)) for r in true_rows)
        assert all(dnf(r) == v for r, v in zip(rows, table))
    print("  DNF reproduces all 256 Boolean functions of 3 variables")
    # 6. The induction under protected division, on every tree of depth <= 2 over {+, -, *, %}
    #    and {x, 1} (1,298 trees), in exact rational arithmetic. For each tree the induction's
    #    rules give a rational function P/Q and a bound on the number of points where the tree
    #    can differ from it (or where P/Q is undefined): 0 for a terminal, the sum of the
    #    arguments' bounds for +, -, *, that sum plus the degree of the divisor's numerator for
    #    a division whose divisor is not the zero function, and the divisor's bound when it is
    #    (the node is then the constant 1). The tree is run at 61 points and the number of
    #    points where it differs from P/Q must not exceed the bound.
    from fractions import Fraction as Fr

    def padd(p, q, sign=1):
        n = max(len(p), len(q))
        r = [(p[i] if i < len(p) else 0) + sign * (q[i] if i < len(q) else 0) for i in range(n)]
        while r and r[-1] == 0:
            r.pop()
        return r

    def pmul(p, q):
        r = [Fr(0)] * (len(p) + len(q) - 1) if p and q else []
        for i, a in enumerate(p):
            for j, c in enumerate(q):
                r[i + j] += a * c
        return r

    def pval(p, x):
        return sum(c * x ** i for i, c in enumerate(p))

    def model(n):
        """(P, Q, bound) by the rules of the induction; a polynomial is a coefficient list."""
        if not n.children:
            return ([Fr(0), Fr(1)] if isinstance(n.prim, gp.Variable) else [Fr(1)]), [Fr(1)], 0
        (p1, q1, e1), (p2, q2, e2) = (model(c) for c in n.children)
        op = n.prim.name
        if op in "+-":
            return padd(pmul(p1, q2), pmul(p2, q1), 1 if op == "+" else -1), pmul(q1, q2), e1 + e2
        if op == "*":
            return pmul(p1, p2), pmul(q1, q2), e1 + e2
        if not p2:  # the divisor's rational function is zero: the node is the constant 1
            return [Fr(1)], [Fr(1)], e2
        return pmul(p1, q2), pmul(q1, p2), e1 + e2 + len(p2) - 1

    def run(n, x):
        if not n.children:
            return x if isinstance(n.prim, gp.Variable) else Fr(1)
        a, c = (run(ch, x) for ch in n.children)
        op = n.prim.name
        return a + c if op == "+" else a - c if op == "-" else a * c if op == "*" else (
            Fr(1) if c == 0 else a / c)

    points = [Fr(k, 6) for k in range(-30, 31)]

    def differs(t):
        p, q, bound = model(t)
        bad = [x for x in points if pval(q, x) == 0 or run(t, x) != pval(p, x) / pval(q, x)]
        return bad, bound, p

    level = ["x", "1"]
    for _ in range(2):
        level = ["x", "1"] + [f"({op} {a} {c})" for op in "+-*%" for a in level for c in level]
    assert len(level) == 1298
    worst = with_exceptions = zero_divisor = 0
    for s in level:
        t = gp.parse(s, ps)
        bad, bound, _ = differs(t)
        assert len(bad) <= bound, (s, bad, bound)
        worst = max(worst, len(bad))
        with_exceptions += bool(bad)
        zero_divisor += s.startswith("(%") and not model(t.children[1])[0]
    print(f"  rational-function induction: 1,298 trees of depth <= 2; {with_exceptions} differ from "
          f"their rational function somewhere, at most at {worst} of 61 points, never beyond the "
          f"bound; {zero_divisor} divide by a divisor whose rational function is zero")
    # The reviewer's divisor: rational function 0, yet nonzero at x = 0.
    t = gp.parse("(- (% (* x x) x) x)", ps)
    bad, bound, p = differs(t)
    assert p == [] and bad == [Fr(0)] and run(t, Fr(0)) == 1 and bound == 1
    t = gp.parse("(% x (- (% (* x x) x) x))", ps)
    bad, bound, p = differs(t)
    assert p == [Fr(1)] and bad == [Fr(0)] and run(t, Fr(0)) == 0 and run(t, Fr(2)) == 1
    print("  (- (% (* x x) x) x) is 1 at x = 0 and 0 elsewhere; x divided by it is the constant 1 "
          "except at x = 0, where it is 0")


def main():
    ps = gp.arithmetic_set(("x",))
    part1(ps)
    part2(ps)
    part3(ps)
    part4()
    part5()
    part6()
    part7(ps)
    part8(ps)
    part9()
    reference_pass(ps)


if __name__ == "__main__":
    main()
