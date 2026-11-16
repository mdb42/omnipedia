"""Worked examples for the article competitive-coevolution.

Part 1. A 4-input sorting network with 5 comparators, (0,1) (2,3) (0,2) (1,3) (1,2), each
putting the smaller value on the lower-numbered wire. Traces the input (3, 1, 4, 2) through
every comparator, checks the network on all 4! = 24 permutations and all 2^4 = 16 binary
inputs, and lists the binary inputs that the network without its last comparator fails
(the 0-1 principle: a comparator network sorts every input if and only if it sorts every
binary one).

Part 2. Shared sampling (Rosin and Belew 1995) on a small example of our own: five hosts
A..E and three parasites, where parasite 1 beats {A, B, C}, parasite 2 (a near-copy of 1)
beats {A, B, C} and parasite 3 beats {D, E}. A sample of two parasites chosen by number of
hosts beaten, and one chosen by shared sampling: repeatedly add the parasite with the
highest sum over the hosts it beats of 1 / (1 + b_k), where b_k is the number of parasites
already in the sample that beat host k (ties to the lower index).

Part 3. Competitive fitness sharing on the article's example (hosts A, B, C; parasites 1..4;
A and B beat 1, 2, 3; C beats 1 and 4): simple and shared fitness.

Part 4. The iterated prisoner's dilemma with Axelrod's payoffs (both cooperate 3, both
defect 1, defector against cooperator 5 and 0), games of 151 moves, three strategies:
ALLC (always cooperate), ALLD (always defect), TFT (tit for tat). The first five moves of
TFT against ALLD, the 3 x 3 table of game scores, and each strategy's average score per
game in populations with different shares of the three (every individual meets a random
member of the population; own-strategy games included).

Run: python tools/experiments/evolution/competitive_examples.py
"""
from fractions import Fraction
from itertools import permutations, product

NET4 = [(0, 1), (2, 3), (0, 2), (1, 3), (1, 2)]


def apply(net, xs, trace=False):
    xs = list(xs)
    steps = [tuple(xs)]
    for i, j in net:
        if xs[i] > xs[j]:
            xs[i], xs[j] = xs[j], xs[i]
        steps.append(tuple(xs))
    return steps if trace else tuple(xs)


def part1():
    print("Part 1. 4-input network", NET4)
    for k, s in enumerate(apply(NET4, (3, 1, 4, 2), trace=True)):
        print(f"  after {k} comparators" + (f" (last {NET4[k - 1]})" if k else "") + f": {s}")
    perms = all(apply(NET4, p) == tuple(sorted(p)) for p in permutations(range(4)))
    bins = all(apply(NET4, b) == tuple(sorted(b)) for b in product((0, 1), repeat=4))
    print(f"  sorts all 24 permutations: {perms}; all 16 binary inputs: {bins}")
    short = NET4[:-1]
    fails_b = [b for b in product((0, 1), repeat=4) if apply(short, b) != tuple(sorted(b))]
    fails_p = [p for p in permutations((1, 2, 3, 4)) if apply(short, p) != tuple(sorted(p))]
    print(f"  without (1,2): fails binary {fails_b} -> outputs {[apply(short, b) for b in fails_b]}")
    print(f"  without (1,2): fails {len(fails_p)} of 24 permutations, e.g. {fails_p[:4]} -> "
          f"{[apply(short, p) for p in fails_p[:4]]}")
    # threshold of a failing permutation gives a failing binary input
    p = fails_p[0]
    for t in (1, 2, 3):
        b = tuple(int(v > t) for v in p)
        print(f"    threshold {p} at > {t}: {b}, network output {apply(short, b)}")
    print()


def shared_sample(beats, size):
    hosts = sorted({h for s in beats.values() for h in s})
    b = {h: 0 for h in hosts}
    sample = []
    for _ in range(size):
        scores = {p: sum(Fraction(1, 1 + b[h]) for h in beats[p]) for p in beats if p not in sample}
        print("    scores: " + ", ".join(f"parasite {p}: {v}" for p, v in scores.items()))
        best = max(scores, key=lambda p: (scores[p], -p))
        sample.append(best)
        for h in beats[best]:
            b[h] += 1
    return sample


def part2():
    beats = {1: {"A", "B", "C"}, 2: {"A", "B", "C"}, 3: {"D", "E"}}
    print("Part 2. Shared sampling")
    top = sorted(beats, key=lambda p: -len(beats[p]))[:2]
    print(f"  by hosts beaten: {top}, covering {sorted(set().union(*(beats[p] for p in top)))}")
    s = shared_sample(beats, 2)
    print(f"  shared sampling: {s}, covering {sorted(set().union(*(beats[p] for p in s)))}")
    print()


def part3():
    wins = {"A": {1, 2, 3}, "B": {1, 2, 3}, "C": {1, 4}}
    N = {j: sum(j in w for w in wins.values()) for j in (1, 2, 3, 4)}
    print("Part 3. Competitive fitness sharing; defeat counts", N)
    for h, w in wins.items():
        print(f"  {h}: simple {len(w)}, shared {sum(Fraction(1, N[j]) for j in w)}")
    print()


PAY = {("C", "C"): (3, 3), ("D", "D"): (1, 1), ("D", "C"): (5, 0), ("C", "D"): (0, 5)}


def move(strategy, opp_history):
    if strategy == "ALLC":
        return "C"
    if strategy == "ALLD":
        return "D"
    return opp_history[-1] if opp_history else "C"


def game(s1, s2, rounds=151):
    h1, h2, p1, p2 = [], [], 0, 0
    for _ in range(rounds):
        a, b = move(s1, h2), move(s2, h1)
        x, y = PAY[(a, b)]
        p1, p2 = p1 + x, p2 + y
        h1.append(a)
        h2.append(b)
    return p1, p2, h1, h2


def part4():
    S = ("ALLC", "ALLD", "TFT")
    print("Part 4. Iterated prisoner's dilemma, 151 moves")
    p1, p2, h1, h2 = game("TFT", "ALLD", 5)
    print(f"  TFT v ALLD, 5 moves: {''.join(h1)} / {''.join(h2)}, scores {p1} / {p2}")
    table = {(a, b): game(a, b)[0] for a in S for b in S}
    print("  score of row against column:")
    for a in S:
        print(f"    {a:5s} " + " ".join(f"{table[(a, b)]:5d}" for b in S))
    for mix in ((0.8, 0.1, 0.1), (0.1, 0.8, 0.1), (0.1, 0.45, 0.45), (0.1, 0.1, 0.8),
                (0.0, 0.5, 0.5), (0.0, 0.9, 0.1)):
        avg = {a: sum(w * table[(a, b)] for w, b in zip(mix, S)) for a in S}
        print(f"  shares ALLC/ALLD/TFT = {mix}: " + ", ".join(f"{a} {avg[a]:.1f}" for a in S))
    # break-even share of TFT against ALLD in a population of the two
    a, b, c, d = table[("TFT", "TFT")], table[("TFT", "ALLD")], table[("ALLD", "TFT")], table[("ALLD", "ALLD")]
    x = (d - b) / ((a - c) + (d - b))
    print(f"  TFT and ALLD only: TFT scores more when its share exceeds {x:.4f} "
          f"(solve x*{a} + (1-x)*{b} = x*{c} + (1-x)*{d})")


def reference_pass():
    print('\n== Reference pass (Nov 2026)')
    # 0-1 principle on the 4-input network: a comparator commutes with a threshold, so the
    # network applied to a thresholded input gives the thresholded output
    net = [(0, 1), (2, 3), (0, 2), (1, 3), (1, 2)]
    for perm in permutations(range(1, 5)):
        out = apply(net, list(perm))
        for y in range(0, 5):
            g = lambda v: 1 if v > y else 0
            assert list(apply(net, [g(v) for v in perm])) == [g(v) for v in out]
    short = net[:-1]
    fails = ["".join(map(str, b)) for b in product((0, 1), repeat=4)
             if list(apply(short, list(b))) != sorted(b)]
    assert fails == ["0101", "0110", "1001", "1010"]
    assert all("".join(map(str, apply(short, [int(ch) for ch in b]))) == "0101" for b in fails)
    bad = [p for p in permutations(range(1, 5)) if list(apply(short, list(p))) != [1, 2, 3, 4]]
    assert len(bad) == 16 and all(list(apply(short, list(p))) == [1, 3, 2, 4] for p in bad)
    print("  thresholding commutes with the network on all 24 permutations; the shortened "
          "network fails", fails)
    # tit for tat against always defect, five rounds
    p1, p2, h1, h2 = game("TFT", "ALLD", 5)
    assert ("".join(h1), "".join(h2), p1, p2) == ("CDDDD", "DDDDD", 4, 9)
    assert p1 == 0 + 4 * 1 and p2 == 5 + 4 * 1
    # break-even share of TFT: 453x + 150(1 - x) > 155x + 151(1 - x)  <=>  299x > 1
    a, b = game("TFT", "TFT")[0], game("TFT", "ALLD")[0]
    c, d = game("ALLD", "TFT")[0], game("ALLD", "ALLD")[0]
    assert (a, b, c, d) == (453, 150, 155, 151)
    assert (a - b, c - d) == (303, 4) and (a - b) - (c - d) == 299
    x = Fraction(d - b, (a - b) - (c - d))
    assert x == Fraction(1, 299) and round(float(x), 4) == 0.0033
    for share in (Fraction(1, 300), Fraction(1, 298)):
        tft = a * share + b * (1 - share)
        alld = c * share + d * (1 - share)
        assert (tft > alld) == (share > x)
    print(f"  TFT v ALLD over 5 rounds: {p1} against {p2}; TFT outscores ALLD above a share of {x}")
    # Sims's score: f1 + f2 = 2 for any distances
    for d1, d2 in ((1.0, 3.0), (0.5, 0.5), (2.0, 0.1)):
        f1 = 1 + (d2 - d1) / (d1 + d2)
        f2 = 1 + (d1 - d2) / (d1 + d2)
        assert abs(f1 + f2 - 2) < 1e-12 and 0 <= f1 <= 2


if __name__ == "__main__":
    part1()
    part2()
    part3()
    part4()
    reference_pass()
