"""Specification gaming in a tiny genetic algorithm: repairing a buggy list sorter.

Article: surprising-creativity-of-digital-evolution.

A constructed example in the spirit of the GenProg sorting anecdote in Lehman et al. (2020).
A genome is a straight-line program of L = 20 instructions that edits a list in place. Each
instruction is one of
    NOP     : do nothing
    CSWAP i : if a[i] > a[i+1], swap them        (i = 0..3)
    DROP i  : delete a[i]                        (i = 0..4)
    COPY i  : a[i+1] = a[i]                      (i = 0..3)
An instruction whose index is out of range for the current list does nothing.

Like GenProg, the search starts from an existing buggy program rather than from random code.
The buggy sorter is the first two passes of bubble sort (CSWAP 0, 1, 2, 3, then 0, 1, 2)
followed by 13 NOPs; a correct sorter needs the remaining passes (CSWAP 0, 1, then 0).
Inputs are lists of n = 5 integers drawn uniformly from 0..99. Each run draws 16 training
lists. For an output list `out` from input `xs`, define
    order(out)     = 1 - (number of adjacent pairs of out that are out of order) / 4
    kept(xs, out)  = fraction of the input's elements (as a multiset) present in out.
An empty or one-element output has no adjacent pairs, so order = 1. Fitness is the mean over
the training lists of one of three scores:
    F1 "order"                : order(out)                      (the test as first written)
    F2 "order, same length"   : order(out) if len(out) == 5 else 0   (a patch)
    F3 "order and contents"   : (order(out) + kept(xs, out)) / 2     (the fix)
Under F3 the maximum, 1, is reached only when the output is the sorted input.

GA: population 60, all initialized to the buggy program; 150 generations; tournament
selection of size 3 (ties go to the competitor drawn first); one-point crossover with
probability 0.9; each instruction replaced by an instruction drawn uniformly from the 14 above
with probability 1/L; one elite. The individual reported for a run is the best of the final
population (ties: lowest index).

The reported individual is judged on 1,000 held-out lists (one fixed set, seed 12345): the
fraction it sorts correctly (output == sorted(input)), the fraction of outputs in order, the
mean fraction of input elements kept, and the median output length. Solutions
are classified as a true sorter (all 1,000 correct), as ordering but losing or duplicating
elements (at least 99% of outputs in order but under 50% correct), or as a partial sorter.
30 seeded runs per fitness function; median and IQR.
Run: python tools/experiments/evolution/spec_gaming.py
"""
import random
import statistics
from collections import Counter

N, L, VMAX = 5, 20, 99
POP, GENS, TOUR, PX, ELITE = 60, 150, 3, 0.9, 1
TRAIN, HELDOUT, RUNS = 16, 1000, 30

OPS = [("NOP", 0)] + [("CSWAP", i) for i in range(N - 1)] + \
      [("DROP", i) for i in range(N)] + [("COPY", i) for i in range(N - 1)]
BUGGY = [("CSWAP", i) for i in (0, 1, 2, 3, 0, 1, 2)] + [("NOP", 0)] * (L - 7)


def run_program(prog, xs):
    a = list(xs)
    for op, i in prog:
        if op == "CSWAP":
            if i + 1 < len(a) and a[i] > a[i + 1]:
                a[i], a[i + 1] = a[i + 1], a[i]
        elif op == "DROP":
            if i < len(a):
                del a[i]
        elif op == "COPY":
            if i + 1 < len(a):
                a[i + 1] = a[i]
    return a


def order(out):
    return 1 - sum(out[k] > out[k + 1] for k in range(len(out) - 1)) / (N - 1)


def kept(xs, out):
    return sum((Counter(xs) & Counter(out)).values()) / len(xs)


TESTS = {
    "F1 order": lambda xs, out: order(out),
    "F2 order, same length": lambda xs, out: order(out) if len(out) == len(xs) else 0.0,
    "F3 order and contents": lambda xs, out: (order(out) + kept(xs, out)) / 2,
}


def fitness(prog, lists, test):
    return sum(test(xs, run_program(prog, xs)) for xs in lists) / len(lists)


def rand_list(rng):
    return [rng.randint(0, VMAX) for _ in range(N)]


def ga(test, seed):
    rng = random.Random(seed)
    train = [rand_list(rng) for _ in range(TRAIN)]
    pop = [list(BUGGY) for _ in range(POP)]
    cache = {}

    def fit(p):
        key = tuple(p)
        if key not in cache:
            cache[key] = fitness(p, train, test)
        return cache[key]

    def best_index(fits):
        return max(range(POP), key=lambda k: (fits[k], -k))

    for _ in range(GENS):
        fits = [fit(p) for p in pop]

        def pick():
            comp = [rng.randrange(POP) for _ in range(TOUR)]
            return comp[max(range(TOUR), key=lambda j: (fits[comp[j]], -j))]

        new = [list(pop[best_index(fits)]) for _ in range(ELITE)]
        while len(new) < POP:
            p1 = pop[pick()]
            p2 = pop[pick()]
            if rng.random() < PX:
                c = rng.randrange(1, L)
                child = p1[:c] + p2[c:]
            else:
                child = list(p1)
            child = [rng.choice(OPS) if rng.random() < 1.0 / L else g for g in child]
            new.append(child)
        pop = new
    fits = [fit(p) for p in pop]
    b = best_index(fits)
    return pop[b], fits[b]


def classify(prog, heldout):
    outs = [run_program(prog, xs) for xs in heldout]
    correct = sum(o == sorted(xs) for xs, o in zip(heldout, outs)) / len(heldout)
    in_order = sum(order(o) == 1 for o in outs) / len(heldout)
    keep = statistics.mean(kept(xs, o) for xs, o in zip(heldout, outs))
    length = statistics.median(len(o) for o in outs)
    if correct == 1.0:
        kind = "true sorter"
    elif in_order >= 0.99 and correct < 0.5:
        kind = "orders but loses or duplicates elements"
    else:
        kind = "partial sorter"
    return correct, in_order, keep, length, kind


def q(xs):
    qs = statistics.quantiles(sorted(xs), n=4, method="inclusive")
    return f"median {statistics.median(xs):.3f} (IQR {qs[0]:.3f} to {qs[2]:.3f})"


def show(prog):
    return ", ".join(op if op == "NOP" else f"{op} {i}" for op, i in prog if op != "NOP")


def main():
    hrng = random.Random(12345)
    heldout = [rand_list(hrng) for _ in range(HELDOUT)]
    c, io, kp, ln, kind = classify(BUGGY, heldout)
    print(f"buggy starting program: held-out fraction sorted correctly {c:.3f}")
    for name, test in TESTS.items():
        print(f"  its mean score per held-out list under {name}: {fitness(BUGGY, heldout, test):.3f}")
    example = [42, 7, 93, 7, 15]
    for name, test in TESTS.items():
        train_fit, correct, lens, kinds, examples = [], [], [], Counter(), {}
        inorder, keeps = [], []
        for seed in range(RUNS):
            prog, tf = ga(test, seed)
            c, io, kp, ln, kind = classify(prog, heldout)
            train_fit.append(tf); correct.append(c); lens.append(ln)
            inorder.append(io); keeps.append(kp)
            kinds[kind] += 1
            examples.setdefault(kind, (seed, prog))
        print(f"== {name}")
        print("  training fitness of reported individual:", q(train_fit),
              f"; runs reaching 1.0: {sum(t == 1.0 for t in train_fit)}")
        print("  held-out fraction sorted correctly:     ", q(correct))
        print("  held-out fraction of outputs in order:  ", q(inorder))
        print("  held-out mean fraction of input kept:   ", q(keeps))
        print("  median output length (input length 5):  ", q(lens))
        print("  per-run held-out fraction correct:", sorted(correct))
        print("  kinds of solution in 30 runs:", dict(sorted(kinds.items())))
        for kind, (seed, prog) in sorted(examples.items()):
            print(f"  example {kind} (seed {seed}): {example} -> {run_program(prog, example)}")
            print("    non-NOP instructions:", show(prog))


if __name__ == "__main__":
    main()
