"""Tree-based genetic programming: a small, seeded library in pure Python.

Articles: program-trees-in-genetic-programming, gp-initialization-and-variation (and other
genetic programming articles that import it). Conventions follow Poli, Langdon and McPhee,
*A Field Guide to Genetic Programming* (2008), chapters 2, 3 and 5.

Conventions
-----------
- Depth: the root is at depth 0; a tree's depth is the depth of its deepest node, so a
  single terminal has depth 0 and (+ x 1) has depth 1. Size is the number of nodes.
- Randomness: every random choice comes from a `random.Random` passed in as `rng`. Given
  the same seed and the same calls, every function here returns the same result.
- Nodes are addressed by their index in preorder (root = 0, then the first child's
  subtree, then the second's, ...). Operators never modify their arguments; they return new
  trees.
- Fitness is minimized (an error), as in Koza's standardized fitness.

Primitives
----------
Function(name, arity, fn, infix=None)   fn takes `arity` arguments. `infix` (e.g. "+") is
                                        only used by to_infix.
Variable(name)                          terminal read from the environment by name.
Constant(value)                         terminal with a fixed value.
Ephemeral(name, sampler)                ephemeral random constant: each time it is chosen
                                        while building a tree, sampler(rng) gives a new
                                        Constant that then stays fixed.
PrimitiveSet(functions, terminals)      terminals may mix Variable, Constant, Ephemeral.

Protected operators: pdiv(a, b) returns 1.0 when b == 0 (Koza's protected division,
written % in prefix notation); plog(a) = log|a|, 0 at a == 0; psqrt(a) = sqrt|a|.
vpdiv, vplog, vpsqrt are numpy versions for vectorized evaluation.
arithmetic_set(variables=("x",), erc=None, vectorized=False) builds {+, -, *, %} with the
given variables and, if erc=(low, high), an ephemeral constant uniform on [low, high).

Trees
-----
Node(prim, children=())        .prim, .children; .size(), .depth(), .copy(), .is_leaf
nodes(tree)                    preorder list of nodes
node_depths(tree)              preorder list of depths
subtree_at(tree, i)            the node with preorder index i
replace_at(tree, i, new)       copy of tree with subtree i replaced by (a copy of) new
to_prefix(tree, digits=4)      "(+ (* x x) 1)"; constants printed with `digits`
                               significant digits
to_infix(tree, digits=4)       "((x * x) + 1)"
parse(text, pset)              inverse of to_prefix; numbers become Constants
evaluate(tree, env)            recursive interpreter; env maps variable names to values
compile_tree(tree, args)       Python function of the named args (much faster than
                               evaluate; works on numpy arrays if the functions do)
max_nodes(arities, d)          largest possible size of a tree of depth <= d
count_trees(pset_arities, n_terminals, d)  number of distinct trees of depth <= d

Initialization (Poli et al. 2008, section 2.2, Algorithm 2.1)
--------------
full(pset, max_depth, rng)     functions until max_depth, then terminals
grow(pset, max_depth, rng)     at depth < max_depth a terminal is chosen with probability
                               |T| / (|T| + |F|) (so each primitive is equally likely);
                               the root may be a terminal
ramped_half_and_half(pset, n, rng, min_depth=2, max_depth=6)
                               individual i gets depth limit min_depth + i % k
                               (k = number of depths) and method full if (i // k) is even,
                               else grow: equal numbers at each depth, half full, half grow

Node selection
--------------
select_node(tree, rng, p_internal=0.9)
    With p_internal=None every node is equally likely. Otherwise, if the tree has a
    function node, a function node is chosen (uniformly among function nodes) with
    probability p_internal and a leaf (uniformly among leaves) otherwise; a single-node tree
    returns 0. p_internal=0.9 is Koza's 90/10 rule. Draws: one rng.random() (only when the
    tree has both kinds) then one rng.randrange().

Variation (each returns one new tree)
---------
crossover(p1, p2, rng, p_internal=0.9, max_depth=None)
    Subtree crossover: copy p1, replace the subtree at a point chosen in p1 by a copy of the
    subtree at a point chosen in p2. If the child is deeper than max_depth, a copy of p1 is
    returned instead (the parent-return convention of Koza 1992).
subtree_mutation(tree, pset, rng, p_internal=None, max_subtree_depth=4, method="grow",
                 max_depth=None)
    Replace the subtree at a chosen point by a new random tree (grow or full) of depth
    <= max_subtree_depth. Same depth-limit convention as crossover.
point_mutation(tree, pset, rng, rate)
    Each node independently, with probability `rate`, is replaced by a different primitive
    of the same arity (children kept). A constant may become another terminal type or a new
    draw from its ephemeral; if no alternative exists, the node is unchanged.
hoist_mutation(tree, rng)       a copy of a uniformly chosen non-root subtree
shrink_mutation(tree, pset, rng) replace a uniformly chosen function node by a random
                                terminal
(A single-node tree is returned unchanged, as a copy, by hoist and shrink.)

Selection and a generational loop
-------------------------------
tournament(fitnesses, k, rng)   index of the best of k indices drawn with replacement
                                (ties go to the first drawn); fitness minimized
evolve(pset, fitness, rng, ...) generational GP; see its docstring. Returns a Run.

Run with no arguments for a self-test: python tools/experiments/evolution/gp.py
"""
import math
import random

__all__ = [
    "Function", "Variable", "Constant", "Ephemeral", "PrimitiveSet", "Node",
    "pdiv", "plog", "psqrt", "vpdiv", "vplog", "vpsqrt", "arithmetic_set",
    "nodes", "node_depths", "subtree_at", "replace_at", "to_prefix", "to_infix", "parse",
    "evaluate", "compile_tree", "max_nodes", "count_trees",
    "full", "grow", "random_tree", "ramped_half_and_half", "select_node",
    "crossover", "subtree_mutation", "point_mutation", "hoist_mutation", "shrink_mutation",
    "tournament", "evolve", "Run",
]


# ---------------------------------------------------------------- primitives

class Function:
    __slots__ = ("name", "arity", "fn", "infix")

    def __init__(self, name, arity, fn, infix=None):
        if arity < 1:
            raise ValueError("a function needs arity >= 1; use a terminal for arity 0")
        self.name, self.arity, self.fn, self.infix = name, arity, fn, infix

    def __repr__(self):
        return f"Function({self.name!r}, {self.arity})"


class Variable:
    __slots__ = ("name",)
    arity = 0

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return f"Variable({self.name!r})"


class Constant:
    __slots__ = ("value", "source")
    arity = 0

    def __init__(self, value, source=None):
        self.value = value
        self.source = source  # the Ephemeral that produced it, if any

    @property
    def name(self):
        return _fmt(self.value)

    def __repr__(self):
        return f"Constant({self.value!r})"


class Ephemeral:
    __slots__ = ("name", "sampler")
    arity = 0

    def __init__(self, name, sampler):
        self.name, self.sampler = name, sampler

    def instantiate(self, rng):
        return Constant(self.sampler(rng), source=self)

    def __repr__(self):
        return f"Ephemeral({self.name!r})"


class PrimitiveSet:
    def __init__(self, functions, terminals):
        self.functions = list(functions)
        self.terminals = list(terminals)
        if not self.terminals:
            raise ValueError("a primitive set needs at least one terminal")
        self.by_name = {p.name: p for p in self.functions + self.terminals}
        self.by_arity = {}
        for f in self.functions:
            self.by_arity.setdefault(f.arity, []).append(f)

    def random_terminal(self, rng):
        t = rng.choice(self.terminals)
        return Node(t.instantiate(rng) if isinstance(t, Ephemeral) else t)

    def __repr__(self):
        return (f"PrimitiveSet(F={[f.name for f in self.functions]}, "
                f"T={[t.name for t in self.terminals]})")


def pdiv(a, b):
    """Protected division: a / b, or 1.0 when b == 0."""
    return 1.0 if b == 0 else a / b


def plog(a):
    """Protected logarithm: log|a|, or 0.0 when a == 0."""
    return 0.0 if a == 0 else math.log(abs(a))


def psqrt(a):
    """Protected square root: sqrt|a|."""
    return math.sqrt(abs(a))


def vpdiv(a, b):
    import numpy as np
    a, b = np.broadcast_arrays(np.asarray(a, dtype=float), np.asarray(b, dtype=float))
    out = np.ones(a.shape)
    np.divide(a, b, out=out, where=(b != 0))
    return out


def vplog(a):
    import numpy as np
    a = np.abs(np.asarray(a, dtype=float))
    out = np.zeros(a.shape)
    np.log(a, out=out, where=(a != 0))
    return out


def vpsqrt(a):
    import numpy as np
    return np.sqrt(np.abs(a))


def arithmetic_set(variables=("x",), erc=None, vectorized=False):
    """{+, -, *, %} over the given variables, plus an ephemeral constant on [low, high)."""
    div = vpdiv if vectorized else pdiv
    functions = [
        Function("+", 2, lambda a, b: a + b, "+"),
        Function("-", 2, lambda a, b: a - b, "-"),
        Function("*", 2, lambda a, b: a * b, "*"),
        Function("%", 2, div, "%"),
    ]
    terminals = [Variable(v) for v in variables]
    if erc is not None:
        lo, hi = erc
        terminals.append(Ephemeral("R", lambda rng: rng.uniform(lo, hi)))
    return PrimitiveSet(functions, terminals)


# ---------------------------------------------------------------- trees

class Node:
    __slots__ = ("prim", "children")

    def __init__(self, prim, children=()):
        self.prim = prim
        self.children = list(children)

    @property
    def is_leaf(self):
        return not self.children

    def size(self):
        return 1 + sum(c.size() for c in self.children)

    def depth(self):
        return 1 + max(c.depth() for c in self.children) if self.children else 0

    def copy(self):
        return Node(self.prim, [c.copy() for c in self.children])

    def __str__(self):
        return to_prefix(self)

    def __repr__(self):
        return f"Node({to_prefix(self)!r})"


def nodes(tree):
    out, stack = [], [tree]
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(reversed(n.children))
    return out


def node_depths(tree):
    out, stack = [], [(tree, 0)]
    while stack:
        n, d = stack.pop()
        out.append(d)
        stack.extend((c, d + 1) for c in reversed(n.children))
    return out


def subtree_at(tree, i):
    return nodes(tree)[i]


def replace_at(tree, i, new):
    """Copy of `tree` with the subtree at preorder index i replaced by a copy of `new`."""
    if i == 0:
        return new.copy()
    root = tree.copy()
    index = 0

    def walk(n):
        nonlocal index
        for k, c in enumerate(n.children):
            index += 1
            if index == i:
                n.children[k] = new.copy()
                return True
            if walk(c):
                return True
        return False
    if not walk(root):
        raise IndexError(f"no node {i} in a tree of size {tree.size()}")
    return root


def _fmt(v, digits=4):
    if isinstance(v, float) and v.is_integer() and abs(v) < 1e15:
        return str(int(v))
    if isinstance(v, float):
        return format(v, f".{digits}g")
    return str(v)


def to_prefix(tree, digits=4):
    p = tree.prim
    label = _fmt(p.value, digits) if isinstance(p, Constant) else p.name
    if not tree.children:
        return label
    return "(" + " ".join([label] + [to_prefix(c, digits) for c in tree.children]) + ")"


def to_infix(tree, digits=4):
    p = tree.prim
    if not tree.children:
        return _fmt(p.value, digits) if isinstance(p, Constant) else p.name
    args = [to_infix(c, digits) for c in tree.children]
    if p.infix and p.arity == 2:
        return f"({args[0]} {p.infix} {args[1]})"
    return f"{p.name}({', '.join(args)})"


def parse(text, pset):
    """Parse a prefix (S-expression) string into a tree. Numbers become Constants."""
    tokens = text.replace("(", " ( ").replace(")", " ) ").split()
    pos = 0

    def atom(tok):
        if tok in pset.by_name:
            p = pset.by_name[tok]
            if isinstance(p, Ephemeral):
                raise ValueError(f"write a number instead of the ephemeral {tok!r}")
            return p
        try:
            return Constant(float(tok))
        except ValueError:
            raise ValueError(f"unknown primitive {tok!r}") from None

    def expr():
        nonlocal pos
        tok = tokens[pos]
        pos += 1
        if tok == "(":
            p = atom(tokens[pos])
            pos += 1
            kids = []
            while tokens[pos] != ")":
                kids.append(expr())
            pos += 1
            if p.arity != len(kids):
                raise ValueError(f"{p.name} takes {p.arity} arguments, got {len(kids)}")
            return Node(p, kids)
        p = atom(tok)
        if p.arity != 0:
            raise ValueError(f"{p.name} needs arguments")
        return Node(p)

    tree = expr()
    if pos != len(tokens):
        raise ValueError("trailing tokens")
    return tree


def evaluate(tree, env):
    """Recursive interpreter (Poli et al. 2008, Algorithm 3.1, without macros)."""
    p = tree.prim
    if isinstance(p, Function):
        return p.fn(*[evaluate(c, env) for c in tree.children])
    if isinstance(p, Variable):
        return env[p.name]
    return p.value


def compile_tree(tree, args=("x",)):
    """Compile a tree to a Python function of `args`. Constants are exact (not rounded)."""
    names = {}
    consts = {}

    def src(n):
        p = n.prim
        if isinstance(p, Function):
            key = names.setdefault(id(p), (f"_f{len(names)}", p))[0]
            return f"{key}({', '.join(src(c) for c in n.children)})"
        if isinstance(p, Variable):
            return p.name
        key = f"_c{len(consts)}"
        consts[key] = p.value
        return key

    body = src(tree)
    ns = {k: f.fn for k, f in names.values()}
    ns.update(consts)
    return eval(f"lambda {', '.join(args)}: {body}", ns)


def max_nodes(arities, d):
    """Largest size of a tree of depth <= d when the largest arity is max(arities)."""
    a = max(arities)
    return sum(a ** i for i in range(d + 1))


def count_trees(arities, n_terminals, d):
    """Number of distinct trees of depth <= d. `arities` lists each function's arity."""
    n = n_terminals
    for _ in range(d):
        n = n_terminals + sum(n ** a for a in arities)
    return n


# ---------------------------------------------------------------- initialization

def _generate(pset, max_depth, rng, method):
    nT, nF = len(pset.terminals), len(pset.functions)
    if max_depth == 0 or nF == 0 or (method == "grow" and rng.random() < nT / (nT + nF)):
        return pset.random_terminal(rng)
    f = rng.choice(pset.functions)
    return Node(f, [_generate(pset, max_depth - 1, rng, method) for _ in range(f.arity)])


def full(pset, max_depth, rng):
    return _generate(pset, max_depth, rng, "full")


def grow(pset, max_depth, rng):
    return _generate(pset, max_depth, rng, "grow")


def random_tree(pset, max_depth, rng, method="grow"):
    if method not in ("full", "grow"):
        raise ValueError(method)
    return _generate(pset, max_depth, rng, method)


def ramped_half_and_half(pset, n, rng, min_depth=2, max_depth=6):
    k = max_depth - min_depth + 1
    return [_generate(pset, min_depth + i % k, rng, "full" if (i // k) % 2 == 0 else "grow")
            for i in range(n)]


# ---------------------------------------------------------------- variation

def select_node(tree, rng, p_internal=0.9):
    ns = nodes(tree)
    if p_internal is None or len(ns) == 1:
        return rng.randrange(len(ns))
    internal = [i for i, n in enumerate(ns) if n.children]
    leaves = [i for i, n in enumerate(ns) if not n.children]
    pool = internal if rng.random() < p_internal else leaves
    return pool[rng.randrange(len(pool))]


def crossover(p1, p2, rng, p_internal=0.9, max_depth=None):
    i = select_node(p1, rng, p_internal)
    j = select_node(p2, rng, p_internal)
    child = replace_at(p1, i, subtree_at(p2, j))
    if max_depth is not None and child.depth() > max_depth:
        return p1.copy()
    return child


def subtree_mutation(tree, pset, rng, p_internal=None, max_subtree_depth=4, method="grow",
                     max_depth=None):
    i = select_node(tree, rng, p_internal)
    child = replace_at(tree, i, random_tree(pset, max_subtree_depth, rng, method))
    if max_depth is not None and child.depth() > max_depth:
        return tree.copy()
    return child


def point_mutation(tree, pset, rng, rate):
    root = tree.copy()
    for n in nodes(root):
        if rng.random() >= rate:
            continue
        p = n.prim
        if n.children:
            alts = [f for f in pset.by_arity.get(p.arity, []) if f is not p]
            if alts:
                n.prim = rng.choice(alts)
        else:
            own = p.source if isinstance(p, Constant) and p.source else p
            alts = [t for t in pset.terminals if t is not own]
            if isinstance(own, Ephemeral):
                alts.append(own)  # a fresh draw counts as a different constant
            if alts:
                t = rng.choice(alts)
                n.prim = t.instantiate(rng) if isinstance(t, Ephemeral) else t
    return root


def hoist_mutation(tree, rng):
    size = tree.size()
    if size == 1:
        return tree.copy()
    return subtree_at(tree, 1 + rng.randrange(size - 1)).copy()


def shrink_mutation(tree, pset, rng):
    internal = [i for i, n in enumerate(nodes(tree)) if n.children]
    if not internal:
        return tree.copy()
    i = internal[rng.randrange(len(internal))]
    return replace_at(tree, i, pset.random_terminal(rng))


# ---------------------------------------------------------------- selection and loop

def tournament(fitnesses, k, rng):
    best = rng.randrange(len(fitnesses))
    for _ in range(k - 1):
        c = rng.randrange(len(fitnesses))
        if fitnesses[c] < fitnesses[best]:
            best = c
    return best


class Run:
    """Result of evolve(): best tree and fitness, the generation it was found (or None),
    and per-generation history of (best fitness, mean fitness, mean size)."""

    def __init__(self, best, best_fitness, solved_at, history, evaluations):
        self.best, self.best_fitness = best, best_fitness
        self.solved_at, self.history, self.evaluations = solved_at, history, evaluations


def evolve(pset, fitness, rng, pop_size=500, generations=50, init_depths=(2, 6),
           tournament_size=7, p_crossover=0.9, p_subtree=0.0, p_point=0.0, point_rate=0.05,
           p_internal=0.9, mutation_depth=4, max_depth=17, success=None, elitism=0):
    """Generational GP with mutually exclusive operators.

    fitness(tree) -> float, minimized. Each offspring: r = rng.random(); crossover if
    r < p_crossover (two tournaments, one child), else subtree mutation if
    r < p_crossover + p_subtree, else point mutation if r < ... + p_point, else
    reproduction (a tournament winner copied). Subtree crossover and subtree mutation both
    use p_internal for node selection and the parent-return depth limit max_depth.
    `elitism` best individuals are copied first. Stops after `generations` generations of
    offspring or when success(best_fitness) is true. Generation 0 is the initial population.
    """
    pop = ramped_half_and_half(pset, pop_size, rng, *init_depths)
    fits = [fitness(t) for t in pop]
    evaluations = pop_size
    history = []
    best_i = min(range(pop_size), key=fits.__getitem__)
    best, best_fit = pop[best_i].copy(), fits[best_i]
    solved_at = 0 if success and success(best_fit) else None

    def record():
        history.append((min(fits), sum(fits) / len(fits), sum(t.size() for t in pop) / len(pop)))

    record()
    for gen in range(1, generations + 1):
        if solved_at is not None:
            break
        order = sorted(range(pop_size), key=fits.__getitem__)[:elitism]
        new = [pop[i].copy() for i in order]
        while len(new) < pop_size:
            r = rng.random()
            a = pop[tournament(fits, tournament_size, rng)]
            if r < p_crossover:
                b = pop[tournament(fits, tournament_size, rng)]
                new.append(crossover(a, b, rng, p_internal, max_depth))
            elif r < p_crossover + p_subtree:
                new.append(subtree_mutation(a, pset, rng, p_internal, mutation_depth,
                                            "grow", max_depth))
            elif r < p_crossover + p_subtree + p_point:
                new.append(point_mutation(a, pset, rng, point_rate))
            else:
                new.append(a.copy())
        pop = new
        fits = [fitness(t) for t in pop]
        evaluations += pop_size
        i = min(range(pop_size), key=fits.__getitem__)
        if fits[i] < best_fit:
            best, best_fit = pop[i].copy(), fits[i]
        record()
        if success and success(best_fit):
            solved_at = gen
    return Run(best, best_fit, solved_at, history, evaluations)


# ---------------------------------------------------------------- self-test

def _selftest():
    rng = random.Random(0)
    ps = arithmetic_set(("x",), erc=(-1.0, 1.0))
    t = parse("(+ (* x x) (+ x 1))", ps)
    assert t.size() == 7 and t.depth() == 2
    assert to_prefix(parse(to_prefix(t), ps)) == to_prefix(t)
    assert evaluate(t, {"x": 2.0}) == 7.0 == compile_tree(t)(2.0)
    assert evaluate(parse("(% x x)", ps), {"x": 0.0}) == 1.0
    for i in range(t.size()):
        assert replace_at(t, i, Node(Variable("x"))).size() == t.size() - subtree_at(t, i).size() + 1
    for d in range(6):
        for _ in range(200):
            f = full(ps, d, rng)
            g = grow(ps, d, rng)
            assert f.depth() == d and f.size() == 2 ** (d + 1) - 1
            assert g.depth() <= d
    pop = ramped_half_and_half(ps, 100, rng)
    for _ in range(2000):
        a, b = rng.choice(pop), rng.choice(pop)
        for c in (crossover(a, b, rng, max_depth=8), subtree_mutation(a, ps, rng, max_depth=8),
                  point_mutation(a, ps, rng, 0.2), hoist_mutation(a, rng),
                  shrink_mutation(a, ps, rng)):
            assert c.depth() <= 8
            to_prefix(c)
    assert max_nodes([2], 3) == 15 and max_nodes([1, 2, 3], 2) == 13
    assert count_trees([2], 1, 1) == 2  # x and (f x x)
    r = evolve(ps, lambda tr: abs(evaluate(tr, {"x": 1.0}) - 3.0), random.Random(1),
               pop_size=50, generations=5)
    assert len(r.history) >= 1
    print("gp.py self-test passed")


if __name__ == "__main__":
    _selftest()
