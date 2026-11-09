"""Sorting networks evolved against fixed, random and coevolving test cases.

Article: competitive-coevolution.

A small version of Hillis's (1990) host-parasite experiment. Hosts are comparator networks
for n = 8 inputs; tests are binary input vectors (by the 0-1 principle a network sorts every
input if and only if it sorts all 2^8 binary inputs). Of the 256 binary inputs, 9 are
already sorted, so the external (absolute) measure of a network is the fraction of the
other 247 that it sorts. The algorithm never sees this measure; it sees only the host's
score on the tests it is given in each generation, its relative (subjective) fitness.

Host: a list of L = 24 comparators (i, j), i < j, each putting the smaller value on wire i.
(The smallest known 8-input sorting network has 19 comparators.)
Host variation: parents chosen by binary tournament on the score of the current
generation; one-point crossover on the comparator list with probability 0.7; then each
comparator is replaced by a uniformly random pair with probability 1/L. Generational
replacement, no elitism. 100 hosts, 500 generations.

Each host is scored on 16 tests per generation, under four conditions:
  fixed     one set of 16 distinct unsorted inputs, drawn once per run, for every host
            and generation (a fixed training sample)
  random    every host gets 16 distinct unsorted inputs drawn afresh each generation
  coevolve  100 parasites, each a set of 16 inputs (initially distinct unsorted inputs).
            Each generation hosts and parasites are paired one-to-one by a random
            permutation. Host score: fraction of its parasite's 16 tests it sorts.
            Parasite score: fraction its host fails. Parasites are selected by binary
            tournament; uniform crossover exchanges whole tests between two parents
            (probability 0.7); then each test, with probability 1/16, has one random bit
            flipped. 100 parasites.
  hall      as coevolve, but each host is scored on 8 tests drawn at random from its
            paired parasite and 8 drawn at random from one parasite chosen uniformly from a
            hall of fame (the highest-scoring parasite of every earlier generation, lowest
            index on ties; in generation 0, the current population). Parasite scores use
            only those 8 tests from the parasite. 16 tests per host in every condition.

Networks are evaluated bit-parallel: each wire holds a word whose bit t is the wire's value
on test t; a comparator replaces (a, b) by (a AND b, a OR b).

For every run (seeds 0..29, numpy.random.default_rng(seed)) the script records each
generation: the mean host score (relative fitness), the mean external score of the hosts,
the external score of the host with the highest score (lowest index on ties), the best
external score in the population, and whether a network that sorts all inputs is present.
Printed: medians over 30 runs of the two means at selected generations, and at the end the
median [Q1, Q3] of the external score of the top-scoring host and of the best host, the
number of runs whose final population contains a perfect sorter, the number that contained
one at any generation, and the median first such generation.

Run: python tools/experiments/evolution/competitive_coevolution.py
"""
import numpy as np

N = 8
L = 24
POP = 100
T = 16
GENS = 500
SEEDS = range(30)
P_CROSS = 0.7
REPORT = (0, 10, 25, 50, 100, 200, 300, 400, 500)

# The 247 unsorted 8-bit inputs: bit k of v is the value on wire k; sorted means
# wire values never decrease from wire 0 to wire 7, i.e. v has the form 0b1..10..0.
SORTED = {(0xFF << k) & 0xFF for k in range(9)}
UNSORTED = np.array([v for v in range(256) if v not in SORTED], dtype=np.int64)
assert len(UNSORTED) == 247


def pack(tests):
    """tests: (P, K) inputs, K <= 64 -> (P, N, 1) uint64 words, bit t = test t."""
    bits = (tests[:, :, None] >> np.arange(N)) & 1                     # (P, K, N)
    weights = np.left_shift(np.uint64(1), np.arange(tests.shape[1], dtype=np.uint64))
    words = (bits.astype(np.uint64) * weights[None, :, None]).sum(axis=1, dtype=np.uint64)
    return words[:, :, None]


def external_words():
    """All 247 unsorted inputs packed into 4 words per wire, shape (N, 4)."""
    words = np.zeros((N, 4), dtype=np.uint64)
    for t, v in enumerate(UNSORTED):
        for k in range(N):
            if (v >> k) & 1:
                words[k, t // 64] |= np.uint64(1) << np.uint64(t % 64)
    valid = np.zeros(4, dtype=np.uint64)
    for t in range(len(UNSORTED)):
        valid[t // 64] |= np.uint64(1) << np.uint64(t % 64)
    return words, valid


EXT_WORDS, EXT_VALID = external_words()


def passes(hosts, words):
    """hosts (P, L, 2); words (P, N, K) -> (P, K) words, bit set where the test is sorted."""
    w = words.copy()
    ar = np.arange(len(hosts))
    for pos in range(L):
        a, b = hosts[:, pos, 0], hosts[:, pos, 1]
        wa, wb = w[ar, a], w[ar, b]
        w[ar, a] = wa & wb
        w[ar, b] = wa | wb
    bad = np.zeros_like(w[:, 0])
    for k in range(N - 1):
        bad |= w[:, k] & ~w[:, k + 1]
    return ~bad


def popcount(x):
    return np.unpackbits(x.view(np.uint8), axis=-1).sum(axis=-1)


def external(hosts):
    words = np.broadcast_to(EXT_WORDS, (len(hosts), N, 4))
    ok = passes(hosts, words) & EXT_VALID
    return popcount(ok) / len(UNSORTED)


def random_comparators(rng, shape):
    i = rng.integers(0, N, size=shape)
    j = rng.integers(0, N - 1, size=shape)
    j = j + (j >= i)                       # j uniform over the other 7 wires
    return np.stack([np.minimum(i, j), np.maximum(i, j)], axis=-1)


def distinct_tests(rng, rows, k):
    """rows x k distinct unsorted inputs per row."""
    keys = rng.random((rows, len(UNSORTED)))
    return UNSORTED[np.argsort(keys, axis=1)[:, :k]]


def tournament(rng, scores):
    a = rng.integers(0, len(scores), size=len(scores))
    b = rng.integers(0, len(scores), size=len(scores))
    return np.where(scores[a] >= scores[b], a, b)


def breed_hosts(rng, hosts, scores):
    parents = hosts[tournament(rng, scores)]
    kids = parents.copy()
    for i in range(0, POP, 2):
        if rng.random() < P_CROSS:
            cut = rng.integers(1, L)
            kids[i, cut:], kids[i + 1, cut:] = parents[i + 1, cut:], parents[i, cut:]
    mask = rng.random((POP, L)) < 1.0 / L
    fresh = random_comparators(rng, (POP, L))
    kids[mask] = fresh[mask]
    return kids


def breed_parasites(rng, paras, scores):
    parents = paras[tournament(rng, scores)]
    kids = parents.copy()
    for i in range(0, POP, 2):
        if rng.random() < P_CROSS:
            swap = rng.random(T) < 0.5
            kids[i, swap], kids[i + 1, swap] = parents[i + 1, swap], parents[i, swap]
    mask = rng.random((POP, T)) < 1.0 / T
    flips = np.left_shift(1, rng.integers(0, N, size=(POP, T)))
    kids[mask] ^= flips[mask]
    return kids


def run(cond, seed):
    rng = np.random.default_rng(seed)
    hosts = random_comparators(rng, (POP, L))
    fixed = distinct_tests(rng, 1, T)
    paras = distinct_tests(rng, POP, T)
    hall = []
    log = []
    for gen in range(GENS + 1):
        if cond == "fixed":
            tests = np.broadcast_to(fixed, (POP, T))
        elif cond == "random":
            tests = distinct_tests(rng, POP, T)
        else:
            perm = rng.permutation(POP)        # host i meets parasite perm[i]
            if cond == "coevolve":
                tests = paras[perm]
                own = np.ones((POP, T), dtype=bool)
            else:
                pool = hall if hall else list(paras)
                pick = rng.integers(0, len(pool), size=POP)
                cols_a = np.argsort(rng.random((POP, T)), axis=1)[:, :T // 2]
                cols_b = np.argsort(rng.random((POP, T)), axis=1)[:, :T // 2]
                hof = np.array([pool[p] for p in pick])
                ar = np.arange(POP)[:, None]
                tests = np.concatenate([paras[perm][ar, cols_a], hof[ar, cols_b]], axis=1)
                own = np.zeros((POP, T), dtype=bool)
                own[:, :T // 2] = True
        ok = passes(hosts, pack(np.asarray(tests)))[:, 0]
        bits = ((ok[:, None] >> np.arange(T, dtype=np.uint64)) & np.uint64(1)).astype(bool)
        scores = bits.mean(axis=1)
        ext = external(hosts)
        top = int(np.argmax(scores))
        log.append((scores.mean(), ext.mean(), ext[top], ext.max(), float((ext == 1.0).any())))
        if gen == GENS:
            break
        if cond in ("coevolve", "hall"):
            fails = (~bits & own).sum(axis=1) / own.sum(axis=1)
            pscore = np.empty(POP)
            pscore[perm] = fails
            hall.append(paras[int(np.argmax(pscore))].copy())
            paras = breed_parasites(rng, paras, pscore)
        hosts = breed_hosts(rng, hosts, scores)
    return np.array(log)


def q(x):
    return np.percentile(x, [50, 25, 75])


NET19 = [(0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7), (0, 1), (2, 3),
         (4, 5), (6, 7), (2, 4), (3, 5), (1, 4), (3, 6), (1, 2), (3, 4), (5, 6)]


def main():
    padded = np.array([NET19 + [(0, 1)] * (L - len(NET19))])
    print(f"check: a {len(NET19)}-comparator network (padded to {L}) has external score "
          f"{external(padded)[0]:.3f}; without its last comparator, "
          f"{external(np.array([NET19[:-1] + [(0, 1)] * (L - len(NET19) + 1)]))[0]:.3f}")
    conds = ("fixed", "random", "coevolve", "hall")
    logs = {c: np.array([run(c, s) for s in SEEDS]) for c in conds}
    print(f"n = {N} inputs, L = {L} comparators, {POP} hosts, {T} tests per host per "
          f"generation, {GENS} generations, {len(SEEDS)} seeds")
    print()
    print("Median over runs of: mean host score on its own tests | mean external score")
    print("gen  " + "".join(f"{c:>17s}" for c in conds))
    for g in REPORT:
        row = "".join(f"   {np.median(logs[c][:, g, 0]):.3f} | {np.median(logs[c][:, g, 1]):.3f}"
                      for c in conds)
        print(f"{g:3d}  {row}")
    print()
    print("Median over runs of the best external score in the population")
    print("gen  " + "".join(f"{c:>10s}" for c in conds))
    for g in REPORT:
        print(f"{g:3d}  " + "".join(f"{np.median(logs[c][:, g, 3]):10.3f}" for c in conds))
    print()
    print("Final generation, median [Q1, Q3] over runs:")
    for c in conds:
        lg = logs[c]
        m, q1, q3 = q(lg[:, -1, 2])
        bm, bq1, bq3 = q(lg[:, -1, 3])
        ever = lg[:, :, 4].any(axis=1)
        first = [int(np.argmax(r[:, 4])) for r in lg if r[:, 4].any()]
        firsts = f", median first generation {np.median(first):.0f}" if first else ""
        print(f"{c:9s} external score of the top-scoring host {m:.3f} [{q1:.3f}, {q3:.3f}]; "
              f"best in population {bm:.3f} [{bq1:.3f}, {bq3:.3f}]; perfect sorter in final "
              f"population {int(lg[:, -1, 4].sum())}/{len(SEEDS)}, at any generation "
              f"{int(ever.sum())}/{len(SEEDS)}{firsts}")


if __name__ == "__main__":
    main()
