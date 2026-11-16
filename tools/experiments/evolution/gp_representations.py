"""Four non-tree genetic programming representations decoded by hand.

Article: gp-representations-beyond-trees.

Every representation below encodes the same expression, ((x + 1) * x) + 1 = x^2 + x + 1,
the target of the course's symbolic regression example. The script decodes each genotype,
prints the trace, and checks the decoded program on a few inputs.

1. Linear GP (register machine, after Brameier and Banzhaf 2007): a list of three-address
   instructions r[i] = r[j] op r[k]. Register r0 holds the input x and is the output register;
   calculation registers r1..r3 start at 1 on each execution; the operand "1" is a
   write-protected constant. A backward pass marks the structurally effective instructions.
2. Cartesian GP (after Miller and Thomson 2000): one row of six nodes, levels-back 6. Inputs are
   numbered 0 (x) and 1 (the constant 1.0); node k is numbered k + 2. Each node has two
   connection genes followed by one function gene (0 = +, 1 = -, 2 = *); one output gene.
   We enumerate every single-gene mutation and count those that leave the phenotype unchanged.
3. Grammatical evolution (after O'Neill and Ryan 2001): 8-bit codons, leftmost derivation,
   choice = codon mod (number of productions), wrapping up to a limit. We decode the genome,
   a truncated copy (wrapping), and a one-codon change (ripple effect).
4. Push-style stack program (after Spector and Robinson 2002): typed float and boolean stacks;
   an instruction without enough arguments does nothing (NOOP).
5. Seeded measurements (30 runs each, median and IQR): proportion of active nodes and of
   neutral single-gene mutations in random CGP genomes (10 nodes), and proportion of bit-flip
   neighbors with an identical phenotype in random valid GE genomes (20 codons, 10 wraps,
   phenotype containing at least one operator).

Run: python tools/experiments/evolution/gp_representations.py
"""
import random

import numpy as np

XS = [-1.0, 0.0, 0.5, 2.0]
OPS = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b}
TARGET = lambda x: (x + 1) * x + 1


def check(name, f):
    ys = [f(x) for x in XS]
    ok = all(abs(y - TARGET(x)) < 1e-12 for x, y in zip(XS, ys))
    print(f"  {name}: values at x = {XS}: {ys}  (matches x^2 + x + 1: {ok})")


# ---------------------------------------------------------------- 1. Linear GP
LGP = [  # (destination, op, operand, operand); "1" is a constant
    ("r1", "+", "r0", "1"),
    ("r3", "*", "r0", "r0"),
    ("r2", "*", "r1", "r0"),
    ("r3", "-", "r2", "r1"),
    ("r2", "*", "r2", "1"),
    ("r0", "+", "r2", "1"),
    ("r3", "*", "r3", "r3"),
]


def lgp_run(prog, x, trace=False):
    reg = {"r0": x, "r1": 1.0, "r2": 1.0, "r3": 1.0}
    for i, (d, op, a, b) in enumerate(prog, 1):
        va = 1.0 if a == "1" else reg[a]
        vb = 1.0 if b == "1" else reg[b]
        reg[d] = OPS[op](va, vb)
        if trace:
            print(f"    {i}: {d} = {a} {op} {b:<3} -> r0..r3 = "
                  f"{[reg[r] for r in ('r0', 'r1', 'r2', 'r3')]}")
    return reg["r0"]


def lgp_effective(prog, out="r0"):
    eff, marks = {out}, [False] * len(prog)
    for i in range(len(prog) - 1, -1, -1):
        d, _, a, b = prog[i]
        if d in eff:
            marks[i] = True
            eff.discard(d)
            eff.update(r for r in (a, b) if r != "1")
    return marks


def linear_gp():
    print("1. Linear GP: registers r0 = x (output), r1..r3 = 1 at start")
    print("  execution trace at x = 2:")
    lgp_run(LGP, 2.0, trace=True)
    marks = lgp_effective(LGP)
    for i, ((d, op, a, b), m) in enumerate(zip(LGP, marks), 1):
        print(f"    {i}: {d} = {a} {op} {b}   {'effective' if m else 'structural intron'}")
    eff = [ins for ins, m in zip(LGP, marks) if m]
    print(f"  effective instructions: {[i + 1 for i, m in enumerate(marks) if m]}")
    check("full program", lambda x: lgp_run(LGP, x))
    check("effective code only", lambda x: lgp_run(eff, x))
    no5 = [ins for i, ins in enumerate(eff) if LGP.index(ins) != 4]
    check("effective code without instruction 5 (semantic intron)", lambda x: lgp_run(no5, x))


# ------------------------------------------------------------ 2. Cartesian GP
CGP_FUNCS = ["+", "-", "*"]
N_IN = 2  # 0 = x, 1 = constant 1.0
CGP = [0, 1, 0,   0, 0, 2,   2, 0, 2,   3, 1, 1,   4, 1, 0,   5, 6, 2,   6]


def cgp_nodes(g):
    n = (len(g) - 1) // 3
    return [tuple(g[3 * k: 3 * k + 3]) for k in range(n)], g[-1]


def cgp_active(g):
    nodes, out = cgp_nodes(g)
    active, stack = set(), [out]
    while stack:
        i = stack.pop()
        if i >= N_IN and i not in active:
            active.add(i)
            a, b, _ = nodes[i - N_IN]
            stack += [a, b]
    return sorted(active)


def cgp_expr(g):
    nodes, out = cgp_nodes(g)

    def e(i):
        if i == 0:
            return "x"
        if i == 1:
            return "1"
        a, b, f = nodes[i - N_IN]
        return f"({e(a)} {CGP_FUNCS[f]} {e(b)})"
    return e(out)


def cgp_eval(g, x):
    nodes, out = cgp_nodes(g)
    val = [x, 1.0]
    for a, b, f in nodes:
        val.append(OPS[CGP_FUNCS[f]](val[a], val[b]))
    return val[out]


def cgp_alleles(g, pos):
    """All valid values of gene pos (levels-back = number of columns)."""
    n = (len(g) - 1) // 3
    if pos == len(g) - 1:
        return range(N_IN + n)
    node = pos // 3
    return range(len(CGP_FUNCS)) if pos % 3 == 2 else range(N_IN + node)


def cgp_neutrality(g, sample=XS):
    base_active, base_expr = cgp_active(g), cgp_expr(g)
    base_vals = [cgp_eval(g, x) for x in sample]
    total = same_graph = same_func = 0
    for pos in range(len(g)):
        for v in cgp_alleles(g, pos):
            if v == g[pos]:
                continue
            h = list(g)
            h[pos] = v
            total += 1
            if cgp_active(h) == base_active and cgp_expr(h) == base_expr:
                same_graph += 1
            if all(abs(cgp_eval(h, x) - y) < 1e-9 for x, y in zip(sample, base_vals)):
                same_func += 1
    return total, same_graph, same_func


def cartesian_gp():
    print("\n2. Cartesian GP: genome (a, b, f) per node, then the output gene")
    nodes, out = cgp_nodes(CGP)
    active = cgp_active(CGP)
    vals = [2.0, 1.0]
    for k, (a, b, f) in enumerate(nodes):
        i = k + N_IN
        vals.append(OPS[CGP_FUNCS[f]](vals[a], vals[b]))
        print(f"    node {i}: genes ({a}, {b}, {f}) = node{a} {CGP_FUNCS[f]} node{b}, "
              f"value at x = 2: {vals[-1]:g}, {'active' if i in active else 'inactive'}")
    print(f"    output gene: {out}")
    print(f"  active nodes: {active}; genome length {len(CGP)}; "
          f"genes in inactive nodes: {3 * (len(nodes) - len(active))}")
    print(f"  decoded expression: {cgp_expr(CGP)}")
    check("CGP", lambda x: cgp_eval(CGP, x))
    total, same_graph, same_func = cgp_neutrality(CGP)
    print(f"  single-gene mutations: {total}; phenotype (active graph) unchanged: {same_graph}; "
          f"same function on the sample points: {same_func}")
    h = list(CGP)
    h[-1] = 7
    print(f"  output gene 6 -> 7: active nodes {cgp_active(h)}, expression {cgp_expr(h)}")


# ---------------------------------------------------- 3. Grammatical evolution
GRAMMAR = {
    "<e>": [["(", "<e>", "<o>", "<e>", ")"], ["<v>"]],
    "<o>": [["+"], ["-"], ["*"]],
    "<v>": [["x"], ["1"]],
}
GE = [42, 118, 6, 205, 64, 33, 147, 91, 140, 17, 200, 9, 75, 13]


def ge_decode(genome, max_wraps=0, trace=False, max_len=1000):
    seq, used, steps = ["<e>"], 0, []
    while True:
        nt = next((i for i, s in enumerate(seq) if s in GRAMMAR), None)
        if nt is None:
            return "".join(seq), used, steps
        if used >= len(genome) * (max_wraps + 1) or len(seq) > max_len:
            return None, used, steps
        codon = genome[used % len(genome)]
        rules = GRAMMAR[seq[nt]]
        choice = codon % len(rules)
        steps.append((used + 1, codon, seq[nt], len(rules), choice, " ".join(rules[choice])))
        seq[nt:nt + 1] = rules[choice]
        used += 1


def ge_eval(expr, x):
    return eval(expr, {"x": x})


def grammatical_evolution():
    print("\n3. Grammatical evolution: <e> ::= (<e><o><e>) | <v>; <o> ::= + | - | *; "
          "<v> ::= x | 1")
    expr, used, steps = ge_decode(GE)
    for n, codon, nt, k, choice, rhs in steps:
        print(f"    codon {n:2}: {codon:3} mod {k} = {choice}  {nt} -> {rhs}")
    print(f"  genome {GE}: phenotype {expr}, codons used {used}")
    check("GE", lambda x: ge_eval(expr, x))
    short = GE[:10]
    for wraps in (0, 1, 2, 10):
        e, u, _ = ge_decode(short, max_wraps=wraps)
        print(f"  first 10 codons, at most {wraps} wraps: "
              f"{e if e else 'invalid (incomplete)'} (codons read {u})")
    for g in ([3], [0, 1], [4, 3, 1]):
        e, u, _ = ge_decode(g, max_wraps=10)
        print(f"  genome {g}, at most 10 wraps: {e if e else 'invalid'} (codons read {u})")
    for pos in (1, 12):
        g = list(GE)
        g[pos] += 1
        e, u, _ = ge_decode(g, max_wraps=10)
        print(f"  codon {pos + 1} changed {GE[pos]} -> {g[pos]}: {e if e else 'invalid'} "
              f"(codons read {u})")
    g = list(GE)
    g[0] += 2
    print(f"  codon 1 changed {GE[0]} -> {g[0]} (same residue): {ge_decode(g)[0]}")


# --------------------------------------------------------------- 4. Push-style
def push_run(prog, x, trace=False):
    fl, bo = [], []
    for ins in prog:
        before = (list(fl), list(bo))
        if ins == "x":
            fl.append(x)
        elif isinstance(ins, float):
            fl.append(ins)
        elif ins in ("TRUE", "FALSE"):
            bo.append(ins == "TRUE")
        elif ins.startswith("FLOAT."):
            if len(fl) >= 2:
                b, a = fl.pop(), fl.pop()
                fl.append(OPS[ins[6:]](a, b))
        elif ins == "BOOLEAN.NOT":
            if bo:
                bo.append(not bo.pop())
        if trace:
            noop = (fl, bo) == before and not (ins == "x" or isinstance(ins, float)
                                              or ins in ("TRUE", "FALSE"))
            print(f"    {str(ins):12} float {fl}  boolean {bo}{'  (NOOP)' if noop else ''}")
    return fl[-1] if fl else None


def push():
    print("\n4. Push-style program on typed stacks")
    p1 = ["x", 1.0, "FLOAT.+", "x", "FLOAT.*", 1.0, "FLOAT.+"]
    print(f"  program {p1}, trace at x = 2:")
    push_run(p1, 2.0, trace=True)
    check("Push", lambda x: push_run(p1, x))
    p2 = ["FLOAT.*", "x", 1.0, "FLOAT.+", "TRUE", "x", "BOOLEAN.NOT", "FLOAT.*", 1.0,
          "FLOAT.+", "FLOAT.-"]
    print(f"  program {p2}, trace at x = 2:")
    push_run(p2, 2.0, trace=True)
    check("Push with NOOPs and a boolean", lambda x: push_run(p2, x))


# ------------------------------------------------------- 5. Seeded measurements
def quart(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return f"median {med:.3f}, IQR {q1:.3f} to {q3:.3f}"


def random_cgp(rng, n_nodes=10):
    g = []
    for k in range(n_nodes):
        g += [rng.randrange(N_IN + k), rng.randrange(N_IN + k), rng.randrange(len(CGP_FUNCS))]
    return g + [rng.randrange(N_IN + n_nodes)]


def ge_bitflip_identical(rng, n_codons=20, wraps=10):
    """Draw genomes until one maps to a valid phenotype containing at least one operator,
    then apply every single bit flip (8 per codon) and compare phenotypes."""
    while True:
        g = [rng.randrange(256) for _ in range(n_codons)]
        base, used, _ = ge_decode(g, max_wraps=wraps)
        if base is not None and any(op in base for op in "+-*"):
            break
    read = set(range(min(used, n_codons)))
    same = invalid = same_read = n_read = 0
    for pos in range(n_codons):
        for bit in range(8):
            h = list(g)
            h[pos] ^= 1 << bit
            e = ge_decode(h, max_wraps=wraps)[0]
            same += e == base
            invalid += e is None
            if pos in read:
                n_read += 1
                same_read += e == base
    return same / (8 * n_codons), invalid / (8 * n_codons), same_read / n_read, used


def measurements():
    print("\n5. Seeded measurements, 30 runs each")
    act, neu_graph, neu_func = [], [], []
    for seed in range(30):
        rng = random.Random(seed)
        g = random_cgp(rng)
        act.append(len(cgp_active(g)) / 10)
        total, sg, sf = cgp_neutrality(g)
        neu_graph.append(sg / total)
        neu_func.append(sf / total)
    print(f"  CGP, 10 nodes: proportion of nodes active: {quart(act)}")
    print(f"  CGP: single-gene mutations leaving the active graph unchanged: {quart(neu_graph)}")
    print(f"  CGP: single-gene mutations leaving the function unchanged: {quart(neu_func)}")
    same, inval, same_read, used = [], [], [], []
    for seed in range(30):
        s, i, sr, u = ge_bitflip_identical(random.Random(1000 + seed))
        same.append(s)
        inval.append(i)
        same_read.append(sr)
        used.append(u)
    print(f"  GE, 20 codons, phenotypes with at least one operator: codons read: {quart(used)}")
    print(f"  GE: bit flips giving an identical phenotype: {quart(same)}")
    print(f"  GE: same, counting only flips in codons read by the mapping: {quart(same_read)}")
    print(f"  GE: bit flips giving an invalid individual: {quart(inval)}")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # 1. CGP: 2k single-gene mutants for the node numbered k, 7 for the output gene; the
    #    mutants in the inactive nodes 3, 5, 7 are exactly the 30 that leave the program alone.
    per_node = {}
    for pos in range(len(CGP) - 1):
        k = pos // 3 + N_IN
        per_node[k] = per_node.get(k, 0) + len(cgp_alleles(CGP, pos)) - 1
    out = len(cgp_alleles(CGP, len(CGP) - 1)) - 1
    assert per_node == {k: 2 * k for k in range(2, 8)} and out == 7
    assert sum(per_node.values()) == 54 and 54 + out == 61
    inactive = [k for k in per_node if k not in cgp_active(CGP)]
    assert inactive == [3, 5, 7] and sum(per_node[k] for k in inactive) == 6 + 10 + 14 == 30
    total, same_graph, same_func = cgp_neutrality(CGP)
    assert (total, same_graph, same_func) == (61, 30, 30)
    for pos in range(len(CGP) - 1):  # every mutant in an inactive node is neutral, no other is
        for v in cgp_alleles(CGP, pos):
            if v != CGP[pos]:
                h = list(CGP)
                h[pos] = v
                neutral = cgp_expr(h) == cgp_expr(CGP)
                assert neutral == ((pos // 3 + N_IN) in inactive)
    print(f"  CGP mutants per node {per_node}, output gene {out}; inactive nodes {inactive}: 30")
    # 2. GE: the genome 0 1 never completes. After its first two codons the derivation
    #    repeats <v> -> x, <o> -> -, <e> -> (<e><o><e>), <e> -> <v> every four codons.
    e, used, steps = ge_decode([0, 1], max_wraps=200)
    assert e is None and used == 402
    seen = [(nt, rhs) for _, _, nt, _, _, rhs in steps]
    assert seen[:2] == [("<e>", "( <e> <o> <e> )"), ("<e>", "<v>")]
    cycle = [("<v>", "x"), ("<o>", "-"), ("<e>", "( <e> <o> <e> )"), ("<e>", "<v>")]
    assert seen[2:] == cycle * 100
    print("  GE genome [0, 1]: incomplete after 200 wraps; derivation cycles with period 4")
    # 3. Bit flips against the modulo rule: mod 2, one flip in eight changes the choice;
    #    mod 3, every flip does.
    for c in range(256):
        assert sum((c ^ (1 << j)) % 2 != c % 2 for j in range(8)) == 1
        assert all((c ^ (1 << j)) % 3 != c % 3 for j in range(8))
    print("  bit flips: 1 of 8 changes a two-way choice, 8 of 8 change a three-way choice")


if __name__ == "__main__":
    linear_gp()
    cartesian_gp()
    grammatical_evolution()
    push()
    measurements()
    reference_pass()
