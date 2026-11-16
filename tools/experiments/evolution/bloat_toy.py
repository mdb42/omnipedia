"""A four-program population worked by hand, for the article bloat-in-genetic-programming.

The population (trees over {+, *} and x; errors chosen for the example, lower is better):
    A = (+ x (* x x))                 size 5, error 1
    B = (+ (* x x) (* x (+ x x)))     size 9, error 2
    C = (* x x)                       size 3, error 3
    D = x                             size 1, error 4

1. Tournament selection of size 2, with replacement: the probability that each program wins
   (rank r of N: ((N - r + 1)^2 - (N - r)^2) / N^2), and the predicted mean size of the next
   generation, sum over programs of size * P(selected).
2. Exact enumeration of subtree crossover: both parents drawn by that tournament, a crossover
   point in each (uniformly over nodes, and with Koza's 90/10 rule), all with exact fractions.
   The expected child size equals the prediction of part 1 for both node-selection rules.
   Also the probability that a child is a single node, and the expected size of the child
   when it is produced from the population at random (no selection): the current mean.
3. Fitness-proportionate selection with fitness f = 5 - error: E[mu'] = mu + Cov(l, f) / mean(f);
   the covariant parsimony coefficient c = Cov(l, f) / Var(l) (Poli and McPhee 2008), the
   penalized fitness f - c l, and the predicted mean size under it.

Run: python tools/experiments/evolution/bloat_toy.py
"""
import os
import sys
from fractions import Fraction as F

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gp  # noqa: E402

PS = gp.PrimitiveSet([gp.Function("+", 2, lambda a, b: a + b), gp.Function("*", 2, lambda a, b: a * b)],
                     [gp.Variable("x")])
POP = [("A", "(+ x (* x x))", 1), ("B", "(+ (* x x) (* x (+ x x)))", 2),
       ("C", "(* x x)", 3), ("D", "x", 4)]


def point_probs(tree, rule):
    ns = gp.nodes(tree)
    if rule == "uniform" or len(ns) == 1:
        return [F(1, len(ns))] * len(ns)
    internal = [i for i, n in enumerate(ns) if n.children]
    leaves = [i for i, n in enumerate(ns) if not n.children]
    return [F(9, 10) / len(internal) if n.children else F(1, 10) / len(leaves) for n in ns]


def main():
    trees = {name: gp.parse(t, PS) for name, t, _ in POP}
    sizes = {name: trees[name].size() for name, _, _ in POP}
    errors = {name: e for name, _, e in POP}
    n = len(POP)
    ranked = sorted(errors, key=errors.get)
    p = {name: F((n - r) ** 2 - (n - r - 1) ** 2, n * n) for r, name in enumerate(ranked)}
    mu = F(sum(sizes.values()), n)
    pred = sum(sizes[k] * p[k] for k in p)
    print("1. Tournament of 2")
    for name, t, e in POP:
        print(f"  {name}: {t:30s} size {sizes[name]}, error {e}, P(selected) = {p[name]} = {float(p[name]):.4f}")
    print(f"  mean size mu = {mu} = {float(mu):.3f}; sum l p(l) = {pred} = {float(pred):.4f}")

    print("2. Exact expected child size under subtree crossover")
    for rule in ("uniform", "90/10"):
        exp_size = F(0)
        single = F(0)
        for a in p:
            for b in p:
                ta, tb = trees[a], trees[b]
                pa, pb = point_probs(ta, rule), point_probs(tb, rule)
                na, nb = gp.nodes(ta), gp.nodes(tb)
                for i, qi in enumerate(pa):
                    for j, qj in enumerate(pb):
                        w = p[a] * p[b] * qi * qj
                        s = ta.size() - na[i].size() + nb[j].size()
                        exp_size += w * s
                        single += w * (s == 1)
        print(f"  {rule:7s}: E[child size] = {exp_size} = {float(exp_size):.4f}; "
              f"P(child is a single node) = {float(single):.4f}")
    exp_rand = F(0)
    for a in p:
        for b in p:
            ta, tb = trees[a], trees[b]
            na, nb = gp.nodes(ta), gp.nodes(tb)
            for i in range(len(na)):
                for j in range(len(nb)):
                    exp_rand += F(1, n * n * len(na) * len(nb)) * (ta.size() - na[i].size() + nb[j].size())
    print(f"  parents drawn uniformly (no selection), uniform points: E[child size] = {exp_rand}")

    print("3. Fitness-proportionate selection, f = 5 - error")
    f = {k: 5 - errors[k] for k in errors}
    fbar = F(sum(f.values()), n)
    cov = sum((sizes[k] - mu) * (f[k] - fbar) for k in f) / n
    var = sum((sizes[k] - mu) ** 2 for k in f) / n
    pp = {k: F(f[k]) / sum(f.values()) for k in f}
    pred_p = sum(sizes[k] * pp[k] for k in f)
    print(f"  f = {[f[k] for k, _, _ in POP]}, mean f = {fbar}, Cov(l, f) = {cov} = {float(cov):.4f}, "
          f"Var(l) = {var} = {float(var):.4f}")
    print(f"  selection probabilities {[str(pp[k]) for k, _, _ in POP]}; predicted mean size {pred_p} = "
          f"{float(pred_p):.4f} = mu + Cov/mean f = {float(mu + cov / fbar):.4f}")
    c = cov / var
    g = {k: f[k] - c * sizes[k] for k in f}
    print(f"  c = Cov/Var = {c} = {float(c):.4f}; penalized fitness "
          f"{[f'{float(g[k]):.4f}' for k, _, _ in POP]}")
    gbar = sum(g.values()) / n
    pg = {k: g[k] / sum(g.values()) for k in g}
    pred_g = sum(sizes[k] * pg[k] for k in g)
    cov_g = sum((sizes[k] - mu) * (g[k] - gbar) for k in g) / n
    print(f"  under the penalized fitness: Cov(l, f') = {cov_g}, selection probabilities "
          f"{[f'{float(pg[k]):.4f}' for k, _, _ in POP]}, predicted mean size {pred_g} = {float(pred_g):.4f}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    import math
    # 1. Seed 9's quartic program: 27 nodes, three detours of 2 + 6 + 4 = 12 nodes, 15 left.
    rlog = lambda a: 0.0 if a == 0 else math.log(abs(a))  # noqa: E731
    ps = gp.PrimitiveSet(
        [gp.Function("+", 2, lambda a, b: a + b), gp.Function("-", 2, lambda a, b: a - b),
         gp.Function("*", 2, lambda a, b: a * b), gp.Function("exp", 1, math.exp),
         gp.Function("rlog", 1, rlog)], [gp.Variable("x")])
    size = lambda s: gp.parse(s, ps).size()  # noqa: E731
    full = ("(+ (+ (+ (rlog (exp x)) (* (* x x) (exp (rlog (- x x))))) (- x x)) "
            "(* (* x x) (+ x (* x x))))")
    short = "(+ (+ x (* x x)) (* (* x x) (+ x (* x x))))"
    assert size(full) == 27 and size(short) == 15
    d1 = size("(rlog (exp x))") - size("x")
    d2 = size("(* (* x x) (exp (rlog (- x x))))") - size("(* x x)")
    d3 = 1 + size("(- x x)")
    assert (d1, d2, d3) == (2, 6, 4) and d1 + d2 + d3 == 27 - 15 == 12
    assert round(12 / 27, 2) == 0.44
    tf, ts = gp.parse(full, ps), gp.parse(short, ps)
    for i in range(41):
        x = -2 + i / 10
        want = x ** 4 + x ** 3 + x ** 2 + x
        assert abs(gp.evaluate(tf, {"x": x}) - want) < 1e-9
        assert abs(gp.evaluate(ts, {"x": x}) - want) < 1e-9
    print("  seed 9: 27 nodes = 15 + (2 + 6 + 4); both forms equal the quartic at 41 points")
    # 2. The derivation E[child] = E|P1| - E[s(P1)] + E[s(P2)] = E|P1| = sum l p(l), term by
    #    term, for tournament selection and for uniform parents, under both point rules.
    trees = {name: gp.parse(t, PS) for name, t, _ in POP}
    n = len(POP)
    ranked = [name for name, _, e in sorted(POP, key=lambda r: r[2])]
    tour = {name: F((n - r) ** 2 - (n - r - 1) ** 2, n * n) for r, name in enumerate(ranked)}
    unif = {name: F(1, n) for name in trees}
    for sel, want in ((tour, F(45, 8)), (unif, F(9, 2))):
        e_parent = sum(sel[k] * trees[k].size() for k in sel)
        assert e_parent == want
        for rule in ("uniform", "90/10"):
            e_sub = sum(sel[k] * sum(q * nd.size() for q, nd in
                                     zip(point_probs(trees[k], rule), gp.nodes(trees[k])))
                        for k in sel)
            e_child = e_removed = e_inserted = F(0)
            for a in sel:
                for b in sel:
                    for qi, ni in zip(point_probs(trees[a], rule), gp.nodes(trees[a])):
                        for qj, nj in zip(point_probs(trees[b], rule), gp.nodes(trees[b])):
                            w = sel[a] * sel[b] * qi * qj
                            e_child += w * (trees[a].size() - ni.size() + nj.size())
                            e_removed += w * ni.size()   # subtree cut from the first parent
                            e_inserted += w * nj.size()  # subtree taken from the second parent
            assert e_removed == e_sub and e_inserted == e_sub  # the two terms that cancel
            assert e_child == e_parent == want
            print(f"  E|P1| = {e_parent}, E[s(P)] = {e_sub} ({rule}), E[child] = {e_child}")


if __name__ == "__main__":
    main()
    reference_pass()
