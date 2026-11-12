"""Worked examples for the standard crossover and mutation operators.

Article: crossover-and-mutation-operators.

Every example in the article is printed here. Random choices (cut points, masks, u values)
are fixed in the code, not drawn, so the output is the same on every run; the only random
part is the PMX consistency check at the end, which uses random.Random(0).

Sections:
  1. Binary strings: one-point, two-point and uniform crossover; bit-flip mutation and the
     chance that a 1/L mutation changes nothing.
  2. Disruption: exact probabilities, by enumeration, that one-point, two-point and uniform
     crossover separate the defining positions of a schema (L = 10).
  3. Real-valued: whole arithmetic recombination, Wright's linear crossover, BLX-alpha,
     simulated binary crossover (SBX), polynomial mutation, Gaussian mutation.
  4. Permutations: why one-point crossover fails, PMX, order crossover (OX), Davis's 1985 example, swap, insert,
     inversion and scramble mutation and the closed-tour edges each one changes; a check that two
     common PMX implementations agree.

Positions in the printed examples are numbered from 1.

Run: python tools/experiments/evolution/operators.py
"""
import itertools
import math
import random


def bits(s):
    return [int(c) for c in s]


def fmt(b):
    return "".join(str(x) for x in b)


# ------------------------------------------------------------ 1. binary


def one_point(a, b, cut):
    """Cut after position `cut` (1-based); swap tails."""
    return a[:cut] + b[cut:], b[:cut] + a[cut:]


def two_point(a, b, c1, c2):
    """Swap the segment of positions c1+1 .. c2 (cut after c1 and after c2)."""
    return (a[:c1] + b[c1:c2] + a[c2:], b[:c1] + a[c1:c2] + b[c2:])


def uniform(a, b, mask):
    """mask[i] = 1: child 1 takes a[i] (child 2 takes b[i]); 0: the reverse."""
    c1 = [x if m else y for x, y, m in zip(a, b, mask)]
    c2 = [y if m else x for x, y, m in zip(a, b, mask)]
    return c1, c2


def section1():
    print("1. Binary crossover and mutation")
    A, B = bits("11010011"), bits("01101100")
    print(f"   parents A = {fmt(A)}, B = {fmt(B)}")
    c1, c2 = one_point(A, B, 3)
    print(f"   one-point, cut after position 3:      {fmt(c1)}  {fmt(c2)}")
    c1, c2 = two_point(A, B, 2, 6)
    print(f"   two-point, cuts after 2 and 6:        {fmt(c1)}  {fmt(c2)}")
    mask = bits("10110010")
    c1, c2 = uniform(A, B, mask)
    print(f"   uniform, mask {fmt(mask)} (1 = from A): {fmt(c1)}  {fmt(c2)}")
    x = bits("11001100")
    flips = [2, 7]
    y = [1 - v if i + 1 in flips else v for i, v in enumerate(x)]
    print(f"   bit-flip on {fmt(x)} at positions {flips}: {fmt(y)}")
    for L in (8, 20, 100):
        p0 = (1 - 1 / L) ** L
        p1 = L * (1 / L) * (1 - 1 / L) ** (L - 1)
        print(f"   p_m = 1/L, L = {L:3d}: P(no flip) = {p0:.4f}, P(exactly one) = {p1:.4f}")
    print(f"   limit 1/e = {1 / math.e:.4f}")


# --------------------------------------------------------- 2. disruption


def survives(child_from_a, loci):
    """A schema defined on `loci` (taken from parent A, and assumed to differ from B at
    every defining position) survives if one child takes all of them from the same
    parent. child_from_a[i] is True if child 1 takes position i from A."""
    vals = [child_from_a[i] for i in loci]
    return all(vals) or not any(vals)


def disruption(L, loci):
    # one-point: cut after position c, c = 1..L-1
    one = [survives([i < c for i in range(L)], loci) for c in range(1, L)]
    # two-point: cuts after c1 < c2, c1, c2 in 1..L-1
    two = [survives([not (c1 <= i < c2) for i in range(L)], loci)
           for c1, c2 in itertools.combinations(range(1, L), 2)]
    # uniform with swap probability 1/2: enumerate all 2^L masks
    uni = [survives([bool(m >> i & 1) for i in range(L)], loci) for m in range(2 ** L)]
    return tuple(1 - sum(s) / len(s) for s in (one, two, uni))


def section2():
    L = 10
    print(f"\n2. Probability that crossover disrupts a schema, L = {L}")
    print("   defining positions        one-point  two-point  uniform")
    for loci in ([1, 2], [1, 5], [1, 10], [4, 7], [1, 5, 10]):
        o, t, u = disruption(L, [i - 1 for i in loci])
        print(f"   {str(loci):24s}  {o:9.3f}  {t:9.3f}  {u:7.3f}")


# ----------------------------------------------------------- 3. real-valued


def section3():
    p1, p2 = 2.0, 5.0
    print(f"\n3. Real-valued operators, parents p1 = {p1}, p2 = {p2}")
    a = 0.25
    print(f"   whole arithmetic, alpha = {a}: c1 = a p1 + (1-a) p2 = {a * p1 + (1 - a) * p2:.4f}, "
          f"c2 = (1-a) p1 + a p2 = {(1 - a) * p1 + a * p2:.4f}")
    lin = [0.5 * p1 + 0.5 * p2, 1.5 * p1 - 0.5 * p2, -0.5 * p1 + 1.5 * p2]
    print(f"   linear crossover (Wright): {lin[0]:.4f}, {lin[1]:.4f}, {lin[2]:.4f}")
    alpha = 0.5
    lo, hi = min(p1, p2), max(p1, p2)
    d = hi - lo
    left, right = lo - alpha * d, hi + alpha * d
    print(f"   BLX-{alpha}: interval [{left:.4f}, {right:.4f}]")
    for u in (0.3, 0.9):
        print(f"      u = {u}: child = {left + u * (right - left):.4f}")
    eta = 2
    print(f"   SBX, eta = {eta}:")
    for u in (0.3, 0.5, 0.8):
        if u <= 0.5:
            beta = (2 * u) ** (1 / (eta + 1))
        else:
            beta = (1 / (2 * (1 - u))) ** (1 / (eta + 1))
        c1 = 0.5 * ((1 + beta) * p1 + (1 - beta) * p2)
        c2 = 0.5 * ((1 - beta) * p1 + (1 + beta) * p2)
        print(f"      u = {u}: beta = {beta:.4f}, c1 = {c1:.4f}, c2 = {c2:.4f}, "
              f"c1 + c2 = {c1 + c2:.4f}, |c2 - c1| / |p2 - p1| = {abs(c2 - c1) / abs(p2 - p1):.4f}")
    # check the SBX spread-factor density integrates to 1/2 on each side
    for eta_c in (2, 20):
        n = 200_000
        h = 1 / n
        inner = sum(0.5 * (eta_c + 1) * ((i + 0.5) * h) ** eta_c for i in range(n)) * h
        print(f"      eta = {eta_c}: P(beta <= 1) by numerical integration = {inner:.4f}")
    x, lo_b, hi_b = 3.0, 0.0, 10.0
    print(f"   polynomial mutation, x = {x} in [{lo_b}, {hi_b}]:")
    for eta_m in (2, 20):
        for u in (0.7, 0.2):
            if u < 0.5:
                delta = (2 * u) ** (1 / (eta_m + 1)) - 1
            else:
                delta = 1 - (2 * (1 - u)) ** (1 / (eta_m + 1))
            print(f"      eta_m = {eta_m:2d}, u = {u}: delta = {delta:+.4f}, "
                  f"x' = {x + delta * (hi_b - lo_b):.4f}")
    sigma, z = 0.5, -1.2
    print(f"   Gaussian mutation, sigma = {sigma}, z = {z}: x' = {x + sigma * z:.4f}")


# ---------------------------------------------------------- 4. permutations


def pmx(p1, p2, a, b):
    """PMX child: positions a..b-1 (0-based slice) from p1, the rest from p2, with
    conflicts resolved by following the mapping p1[i] <-> p2[i] inside the segment."""
    n = len(p1)
    child = [None] * n
    child[a:b] = p1[a:b]
    seg = set(p1[a:b])
    pos_in_p1 = {v: i for i, v in enumerate(p1)}
    for i in list(range(0, a)) + list(range(b, n)):
        v = p2[i]
        while v in seg:
            v = p2[pos_in_p1[v]]
        child[i] = v
    return child


def pmx_swaps(p1, p2, a, b):
    """The same operator implemented as position-wise exchanges: start from a copy of
    p2 and, for each position i in the segment, swap within the child the values
    p2-child[i] and p1[i]."""
    child = list(p2)
    where = {v: i for i, v in enumerate(child)}
    for i in range(a, b):
        v = p1[i]
        j = where[v]
        child[i], child[j] = child[j], child[i]
        where[child[i]], where[child[j]] = i, j
    return child


def ox(p1, p2, a, b):
    """Order crossover: segment a..b-1 from p1; the remaining positions, starting after
    the segment and wrapping around, are filled with p2's values in the order they
    appear in p2 starting after the segment, skipping values already present."""
    n = len(p1)
    child = [None] * n
    child[a:b] = p1[a:b]
    seg = set(p1[a:b])
    order = [p2[(b + k) % n] for k in range(n) if p2[(b + k) % n] not in seg]
    slots = [(b + k) % n for k in range(n - (b - a))]
    for s, v in zip(slots, order):
        child[s] = v
    return child


def davis_1985(p1, p2, cut):
    """Davis's MODIFIED-CROSSOVER: keep p1 up to the cut, order the rest as in p2."""
    head = p1[:cut]
    return head + [v for v in p2 if v not in head]


def section4():
    P1 = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    P2 = [9, 3, 7, 8, 2, 6, 5, 1, 4]
    a, b = 3, 7  # positions 4..7
    print(f"\n4. Permutation operators, P1 = {P1}, P2 = {P2}, segment = positions 4-7")
    bad = P1[:3] + P2[3:]
    missing = sorted(set(P1) - set(bad))
    dupes = sorted(v for v in set(bad) if bad.count(v) > 1)
    print(f"   one-point crossover, cut after 3: {bad} (repeated {dupes}, missing {missing})")
    print(f"   PMX child (segment from P1): {pmx(P1, P2, a, b)}")
    print(f"   PMX child (segment from P2): {pmx(P2, P1, a, b)}")
    print(f"   OX child  (segment from P1): {ox(P1, P2, a, b)}")
    print(f"   OX child  (segment from P2): {ox(P2, P1, a, b)}")
    print(f"   Davis (1985) example: {davis_1985([3, 1, 2, 6, 4, 5], [4, 1, 6, 5, 2, 3], 2)}")
    x = list(P1)
    sw = list(x); sw[1], sw[4] = sw[4], sw[1]
    print(f"   swap positions 2 and 5:        {sw}")
    ins = list(x); v = ins.pop(4); ins.insert(2, v)
    print(f"   insert value 5 after value 2:  {ins}")
    inv = x[:1] + x[1:5][::-1] + x[5:]
    print(f"   invert positions 2-5:          {inv}")
    sc = x[:1] + [4, 2, 5, 3] + x[5:]
    print(f"   scramble positions 2-5 (one possible order): {sc}")
    # tour edges (closed tour, undirected) removed and added by each mutation
    def edges(t):
        return {frozenset((t[i], t[(i + 1) % len(t)])) for i in range(len(t))}
    for name, t in (("swap 2,5", sw), ("insert", ins), ("invert 2-5", inv), ("scramble", sc)):
        gone = sorted(tuple(sorted(e)) for e in edges(x) - edges(t))
        new = sorted(tuple(sorted(e)) for e in edges(t) - edges(x))
        print(f"   {name:<10} closed-tour edges removed {len(gone)} {gone}, added {len(new)} {new}")
    # which parent's positions and order does each child keep?
    for name, child in (("PMX", pmx(P1, P2, a, b)), ("OX", ox(P1, P2, a, b))):
        same_pos_p2 = sum(1 for i in list(range(a)) + list(range(b, 9)) if child[i] == P2[i])
        print(f"   {name}: positions outside the segment holding P2's value at that "
              f"position: {same_pos_p2} of 5")
    rng = random.Random(0)
    agree = 0
    trials = 10_000
    for _ in range(trials):
        n = rng.randint(4, 12)
        q1 = rng.sample(range(n), n)
        q2 = rng.sample(range(n), n)
        i, j = sorted(rng.sample(range(n + 1), 2))
        agree += pmx(q1, q2, i, j) == pmx_swaps(q1, q2, i, j)
    print(f"   PMX by mapping chains vs by position-wise swaps: identical on "
          f"{agree} of {trials} random pairs")


if __name__ == "__main__":
    section1()
    section2()
    section3()
    section4()
