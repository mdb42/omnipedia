"""Aging evolution, non-aging evolution and random search on NAS-Bench-101.

Article: evolutionary-neural-architecture-search.

Data: the NAS-Bench-101 table of models trained for 108 epochs (Ying et al., 2019), a
523 MB file that downloads without registration:
    https://storage.googleapis.com/nasbench/nasbench_only108.tfrecord
(MD5 49a2e60b29238c4c13c7dd978a3187e9). It is read here with the standard library and
numpy only, without TensorFlow: each TFRecord holds a JSON list [hash, epochs, adjacency,
ops, metrics], where metrics is a base64 ModelMetrics protocol buffer. The parsed table is
cached next to the data file as <file>.table.npz.

Search space (as in NAS-Bench-101): a cell is a 7x7 upper-triangular adjacency matrix
(21 possible edges) with an input vertex, an output vertex, and five interior vertices
labeled conv3x3-bn-relu, conv1x1-bn-relu or maxpool3x3. A cell is pruned to the vertices
that lie on a path from input to output; it is valid if such a path exists and the pruned
cell has at most 9 edges. Cells are looked up by the benchmark's isomorphism-invariant hash
(graph_util.hash_module in the nasbench repository, reimplemented below and checked
against every record's stored hash).

Evaluation: one query of an architecture returns its validation accuracy. In the "noisy"
condition the query returns one of the three training repeats at random (as the benchmark's
own query() does), so the same architecture can score differently on different queries; in
the "mean" condition it returns the mean of the three. Every query counts against the
budget, including repeat queries of an architecture already seen. The search keeps the
architecture with the highest observed validation accuracy; the score of a run is that
architecture's test regret: (best mean test accuracy in the whole table) minus (its mean
test accuracy), in percentage points. Test accuracy never guides the search.

Algorithms, each run with a budget of 1,500 queries:
- RS: sample uniformly at random until the budget is spent.
- RE (aging evolution; Real et al., 2019, Algorithm 1): population P = 100 random cells;
  then, each cycle, draw S = 10 members uniformly with replacement, mutate a copy of the
  one with the highest observed validation accuracy (ties: first drawn), evaluate the
  child, append it, and remove the oldest member.
- NRE (non-aging evolution): identical, except that the member removed each cycle is the
  one with the lowest observed accuracy in the S-sample (ties: first drawn), as Real et
  al. (2019) define their non-aging variant. The child is appended first, so the removed
  member is always one of the S drawn, never the child.
P = 100 and S = 10 are the settings Ying et al. (2019) used for RE.

Random cell: each of the 21 edges present with probability 1/2 and each interior op
uniform over the three; redrawn until valid. (This is uniform over raw matrices, not over
the 423,624 unique cells.)
Mutation: on a copy of the parent's unpruned matrix and ops, flip each of the 21 edges with
probability 1/7 and resample each of the 5 interior ops with probability 1/5 to one of the
two other ops; repeat from the parent until the result is valid. (A mutation can return a
cell isomorphic to the parent.)

Seeds: run r (r = 0..29) uses random.Random(r) for the search and random.Random(10000 + r)
for the choice of training repeat, so in a given run RS, RE and NRE start from the same
first 100 cells.

Reported per condition and algorithm, over the 30 runs, at 100, 300 and 1,500 queries:
median [Q1, Q3] test regret (numpy percentiles, linear interpolation) and the number of
runs whose final pick is the cell with the highest mean validation accuracy, which is the
best a search guided by validation accuracy can do (it is not the cell with the highest
mean test accuracy, so the lowest regret reachable this way is printed as the floor). Also the Vargha-Delaney A statistic at
1,500 queries: the probability that a random run of the first algorithm ends with lower
regret than a random run of the second, ties counted 1/2.

Run: python tools/experiments/evolution/aging_evolution.py PATH/nasbench_only108.tfrecord
"""
import base64
import hashlib
import json
import os
import random
import struct
import sys

import numpy as np

OPS = ["conv3x3-bn-relu", "conv1x1-bn-relu", "maxpool3x3"]
V = 7
MAX_EDGES = 9
EDGES = [(i, j) for i in range(V) for j in range(i + 1, V)]  # 21 positions

RUNS = 30
BUDGET = 1500
CHECKPOINTS = (100, 300, 1500)
P, S = 100, 10


# ---------------------------------------------------------------- reading the table

def tfrecords(path):
    """Yield the payload of each record (length, length CRC, data, data CRC)."""
    with open(path, "rb") as f:
        while True:
            head = f.read(12)
            if len(head) < 12:
                return
            (length,) = struct.unpack("<Q", head[:8])
            data = f.read(length)
            f.read(4)
            yield data


def varint(buf, i):
    shift = result = 0
    while True:
        b = buf[i]
        i += 1
        result |= (b & 0x7F) << shift
        if not b & 0x80:
            return result, i
        shift += 7


def fields(buf):
    """Minimal protocol-buffer reader: yield (field number, wire type, value)."""
    i = 0
    while i < len(buf):
        key, i = varint(buf, i)
        num, wt = key >> 3, key & 7
        if wt == 0:
            val, i = varint(buf, i)
        elif wt == 1:
            (val,) = struct.unpack("<d", buf[i:i + 8])
            i += 8
        elif wt == 2:
            n, i = varint(buf, i)
            val = buf[i:i + n]
            i += n
        elif wt == 5:
            (val,) = struct.unpack("<f", buf[i:i + 4])
            i += 4
        else:
            raise ValueError("unsupported wire type %d" % wt)
        yield num, wt, val


def final_evaluation(raw_metrics):
    """Validation and test accuracy of the last EvaluationData (epoch 108)."""
    evals = [val for num, _, val in fields(base64.b64decode(raw_metrics)) if num == 1]
    last = {num: val for num, _, val in fields(evals[-1])}
    return last[1], last[4], last[5]  # current_epoch, validation, test


def load_table(path):
    cache = path + ".table.npz"
    if os.path.exists(cache):
        z = np.load(cache)
        return list(z["hashes"]), z["val"], z["test"]
    rows = {}
    checked = mismatched = 0
    for rec in tfrecords(path):
        h, epochs, adj, ops, metrics = json.loads(rec.decode("utf-8"))
        assert epochs == 108
        epoch, val, test = final_evaluation(metrics)
        assert epoch == 108
        if h not in rows:
            dim = int(round(len(adj) ** 0.5))
            m = np.array([int(c) for c in adj], dtype=np.int8).reshape(dim, dim)
            labels = [-1] + [OPS.index(o) for o in ops.split(",")[1:-1]] + [-2]
            checked += 1
            mismatched += hash_module(m, labels) != h
            rows[h] = ([], [])
        rows[h][0].append(val)
        rows[h][1].append(test)
    print("parsed %d architectures; recomputed hashes that differ from the stored ones: %d of %d"
          % (len(rows), mismatched, checked))
    hashes = sorted(rows)
    val = np.array([rows[h][0] for h in hashes])
    test = np.array([rows[h][1] for h in hashes])
    np.savez(cache, hashes=np.array(hashes), val=val, test=test)
    return hashes, val, test


# ---------------------------------------------------------------- cells

def hash_module(matrix, labeling):
    """Isomorphism-invariant hash, as graph_util.hash_module in google-research/nasbench."""
    n = matrix.shape[0]
    in_edges = matrix.sum(axis=0).tolist()
    out_edges = matrix.sum(axis=1).tolist()
    hashes = [hashlib.md5(str(h).encode("utf-8")).hexdigest()
              for h in zip(out_edges, in_edges, labeling)]
    for _ in range(n):
        new = []
        for v in range(n):
            ins = [hashes[w] for w in range(n) if matrix[w, v]]
            outs = [hashes[w] for w in range(n) if matrix[v, w]]
            new.append(hashlib.md5(("".join(sorted(ins)) + "|" + "".join(sorted(outs))
                                    + "|" + hashes[v]).encode("utf-8")).hexdigest())
        hashes = new
    return hashlib.md5(str(sorted(hashes)).encode("utf-8")).hexdigest()


_hash_cache = {}


def cell_hash(bits, ops):
    """Prune a cell and return its hash, or None if it is invalid."""
    key = (bits, ops)
    if key in _hash_cache:
        return _hash_cache[key]
    m = np.zeros((V, V), dtype=np.int8)
    for b, (i, j) in zip(bits, EDGES):
        m[i, j] = b
    from_in, stack = {0}, [0]
    while stack:
        t = stack.pop()
        for v in range(t + 1, V):
            if m[t, v] and v not in from_in:
                from_in.add(v)
                stack.append(v)
    to_out, stack = {V - 1}, [V - 1]
    while stack:
        t = stack.pop()
        for v in range(t):
            if m[v, t] and v not in to_out:
                to_out.add(v)
                stack.append(v)
    keep = sorted(from_in & to_out)
    result = None
    if 0 in keep and V - 1 in keep:
        pm = m[np.ix_(keep, keep)]
        if pm.sum() <= MAX_EDGES:
            labels = [-1] + [ops[k - 1] for k in keep[1:-1]] + [-2]
            result = hash_module(pm, labels)
    _hash_cache[key] = result
    return result


def random_cell(rng):
    while True:
        bits = tuple(rng.random() < 0.5 for _ in EDGES)
        ops = tuple(rng.randrange(3) for _ in range(V - 2))
        if cell_hash(bits, ops) is not None:
            return bits, ops


def mutate(cell, rng):
    bits, ops = cell
    while True:
        nb = tuple((not b) if rng.random() < 1 / V else b for b in bits)
        no = tuple(rng.choice([o for o in range(3) if o != op]) if rng.random() < 1 / (V - 2)
                   else op for op in ops)
        if cell_hash(nb, no) is not None:
            return nb, no


# ---------------------------------------------------------------- search

class Benchmark:
    def __init__(self, hashes, val, test, noisy, noise_rng):
        self.index = {h: i for i, h in enumerate(hashes)}
        self.val, self.test = val, test
        self.noisy, self.noise_rng = noisy, noise_rng
        self.best_test = test.mean(axis=1).max()
        self.reset()

    def reset(self):
        self.queries = 0
        self.best = (-1.0, None)  # (observed validation accuracy, index)
        self.trace = {}

    def query(self, cell):
        i = self.index[cell_hash(*cell)]
        if self.noisy:
            acc = self.val[i, self.noise_rng.randrange(3)]
        else:
            acc = self.val[i].mean()
        self.queries += 1
        if acc > self.best[0]:
            self.best = (acc, i)
        if self.queries in CHECKPOINTS:
            self.trace[self.queries] = 100 * (self.best_test - self.test[self.best[1]].mean())
        return acc


def random_search(bench, rng):
    while bench.queries < BUDGET:
        bench.query(random_cell(rng))


def evolution(bench, rng, aging):
    population = []  # oldest first: [cell, observed accuracy]
    while len(population) < P:
        c = random_cell(rng)
        population.append([c, bench.query(c)])
    while bench.queries < BUDGET:
        sample = [rng.randrange(len(population)) for _ in range(S)]
        parent = max(sample, key=lambda k: (population[k][1], -sample.index(k)))
        child = mutate(population[parent][0], rng)
        population.append([child, bench.query(child)])
        if aging:
            population.pop(0)
        else:
            worst = min(sample, key=lambda k: (population[k][1], sample.index(k)))
            population.pop(worst)


ALGORITHMS = {
    "RS": random_search,
    "RE (aging)": lambda b, r: evolution(b, r, True),
    "NRE (non-aging)": lambda b, r: evolution(b, r, False),
}


def vargha_delaney(a, b):
    """P(a run from a ends lower than a run from b), ties 1/2."""
    wins = sum((x < y) + 0.5 * (x == y) for x in a for y in b)
    return wins / (len(a) * len(b))


def fmt(xs):
    q1, med, q3 = np.percentile(xs, [25, 50, 75])
    return "%.3f [%.3f, %.3f]" % (med, q1, q3)


def main(path):
    hashes, val, test = load_table(path)
    mean_test = test.mean(axis=1)
    mean_val = val.mean(axis=1)
    top = int(mean_test.argmax())
    top_val = int(mean_val.argmax())
    print("architectures: %d; repeats per architecture: %d" % (len(hashes), val.shape[1]))
    print("best mean test accuracy in the table: %.4f%% (its mean validation accuracy %.4f%%)"
          % (100 * mean_test[top], 100 * mean_val[top]))
    print("architecture with the best mean validation accuracy has mean test %.4f%%; "
          "floor regret %.3f points" % (100 * mean_test[top_val],
                                        100 * (mean_test[top] - mean_test[top_val])))
    print("median mean test accuracy over all architectures: %.4f%%" % (100 * np.median(mean_test)))
    spread = val.max(axis=1) - val.min(axis=1)
    print("spread of validation accuracy across the 3 repeats, median [Q1, Q3]: %s points"
          % fmt(100 * spread))

    for noisy in (True, False):
        label = "noisy (one random repeat per query)" if noisy else "mean of the 3 repeats"
        print("\n== evaluation: %s; P = %d, S = %d, %d runs" % (label, P, S, RUNS))
        finals = {}
        for name, algo in ALGORITHMS.items():
            traces = []
            hits = 0
            for r in range(RUNS):
                bench = Benchmark(hashes, val, test, noisy, random.Random(10000 + r))
                algo(bench, random.Random(r))
                traces.append(bench.trace)
                hits += bench.best[1] == top_val
            finals[name] = [t[BUDGET] for t in traces]
            cells = "  ".join("%5d: %s" % (c, fmt([t[c] for t in traces])) for c in CHECKPOINTS)
            print("%-16s regret (points) at  %s   best-validation cell: %d/%d"
                  % (name, cells, hits, RUNS))
        names = list(ALGORITHMS)
        for a, b in [(names[1], names[2]), (names[1], names[0]), (names[2], names[0])]:
            print("A(%s lower than %s) = %.2f" % (a, b, vargha_delaney(finals[a], finals[b])))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
