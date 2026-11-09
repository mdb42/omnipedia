"""Per-query traces of the NAS-Bench-101 experiment, and what aging does to lucky models.

Article: evolutionary-neural-architecture-search. Uses aging_evolution.py (same directory) for
the table, the cell encoding, random cells, mutation and the Benchmark; the search loops below
repeat its random_search and evolution functions call for call (same random draws, so the
regrets at 100, 300 and 1,500 queries equal that script's), adding instrumentation.

Part 1. Test regret of the best-so-far pick after every query, for RS, RE and NRE, noisy and
mean-of-3 evaluation, runs 0..29. Prints the medians at 100, 300 and 1,500 as a check.

Part 2. Luck in the population (noisy evaluation only). A member's luck is its observed
validation accuracy minus the mean of its cell's three training runs, in percentage points: the
part of its score that a fresh training run would not repeat. Recorded after every cycle: the
mean luck over the 100 members, the luck of the member with the highest observed accuracy,
and the age, in cycles, of the oldest member. Medians over the 30 runs at cycles 100, 400,
800 and 1,400 (a cycle is one query after the first 100).

Part 3. For drawing: the adjacency matrices and operations of the cell with the best mean test
accuracy and of the cell with the best mean validation accuracy (found by streaming the table
file), and one mutation: random_cell(random.Random(7)) and mutate(that, random.Random(8)).

Run: python tools/experiments/evolution/aging_evolution_traces.py PATH/nasbench_only108.tfrecord
"""
import json
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aging_evolution as ae  # noqa: E402

RUNS, BUDGET, P, S = ae.RUNS, ae.BUDGET, ae.P, ae.S


class TracedBenchmark(ae.Benchmark):
    def reset(self):
        super().reset()
        self.curve = []
        self.last_index = None

    def query(self, cell):
        acc = super().query(cell)
        self.last_index = self.index[ae.cell_hash(*cell)]
        self.curve.append(100 * (self.best_test - self.test[self.best[1]].mean()))
        return acc


def random_search(bench, rng):
    while bench.queries < BUDGET:
        bench.query(ae.random_cell(rng))


def evolution(bench, rng, aging, record=None):
    """ae.evolution with the same draws; record(population, cycle) is called after each cycle.
    Population entries: [cell, observed accuracy, table index, birth cycle]."""
    population = []
    while len(population) < P:
        c = ae.random_cell(rng)
        population.append([c, bench.query(c), bench.last_index, 0])
    cycle = 0
    while bench.queries < BUDGET:
        cycle += 1
        sample = [rng.randrange(len(population)) for _ in range(S)]
        parent = max(sample, key=lambda k: (population[k][1], -sample.index(k)))
        child = ae.mutate(population[parent][0], rng)
        population.append([child, bench.query(child), bench.last_index, cycle])
        if aging:
            population.pop(0)
        else:
            worst = min(sample, key=lambda k: (population[k][1], sample.index(k)))
            population.pop(worst)
        if record:
            record(population, cycle)


def curves(hashes, val, test):
    out = {}
    for noisy in (True, False):
        for name in ("RS", "RE", "NRE"):
            rows = []
            for r in range(RUNS):
                b = TracedBenchmark(hashes, val, test, noisy, random.Random(10000 + r))
                if name == "RS":
                    random_search(b, random.Random(r))
                else:
                    evolution(b, random.Random(r), name == "RE")
                rows.append(b.curve)
            out[(noisy, name)] = np.array(rows)
    return out


def luck(hashes, val, test):
    mean_val = val.mean(axis=1)
    out = {}
    for name in ("RE", "NRE"):
        mean_luck, best_luck, oldest = [], [], []
        for r in range(RUNS):
            ml, bl, od = [], [], []

            def rec(pop, cycle):
                lk = [100 * (m[1] - mean_val[m[2]]) for m in pop]
                ml.append(float(np.mean(lk)))
                best = max(range(len(pop)), key=lambda k: pop[k][1])
                bl.append(lk[best])
                od.append(cycle - min(m[3] for m in pop))
            b = TracedBenchmark(hashes, val, test, True, random.Random(10000 + r))
            evolution(b, random.Random(r), name == "RE", rec)
            mean_luck.append(ml)
            best_luck.append(bl)
            oldest.append(od)
        out[name] = {"mean_luck": np.array(mean_luck), "best_luck": np.array(best_luck),
                     "oldest": np.array(oldest)}
    return out


def find_cells(path, wanted):
    found = {}
    for rec in ae.tfrecords(path):
        h, epochs, adj, ops, metrics = json.loads(rec.decode("utf-8"))
        if h in wanted and h not in found:
            dim = int(round(len(adj) ** 0.5))
            found[h] = {"matrix": [[int(adj[i * dim + j]) for j in range(dim)] for i in range(dim)],
                        "ops": ops.split(",")}
            if len(found) == len(wanted):
                break
    return found


def q(a):
    q1, m, q3 = np.percentile(a, [25, 50, 75])
    return f"{m:.3f} [{q1:.3f}, {q3:.3f}]"


def main(path):
    hashes, val, test = ae.load_table(path)
    print("Part 1. Median test regret (points) at 100, 300, 1,500 queries")
    cv = curves(hashes, val, test)
    for (noisy, name), arr in cv.items():
        print(f"  {'noisy' if noisy else 'mean '} {name:3s}: " +
              "  ".join(q(arr[:, k - 1]) for k in (100, 300, 1500)))
    print()
    print("Part 2. Luck in the population, noisy evaluation (percentage points; median [Q1, Q3] over runs)")
    print(f"  chance that a given member is in a cycle's sample of S = {S} drawn with replacement from "
          f"P = {P}: 1 - (1 - 1/P)^S = {1 - (1 - 1 / P) ** S:.4f}")
    lk = luck(hashes, val, test)
    for name, d in lk.items():
        for c in (100, 400, 800, 1400):
            print(f"  {name:3s} cycle {c:4d}: mean luck {q(d['mean_luck'][:, c - 1])}; luck of best-observed "
                  f"member {q(d['best_luck'][:, c - 1])}; oldest member's age {q(d['oldest'][:, c - 1])}")
    print()
    print("Part 3. Cells for drawing")
    mean_test, mean_val = test.mean(axis=1), val.mean(axis=1)
    top_t, top_v = hashes[int(mean_test.argmax())], hashes[int(mean_val.argmax())]
    cells = find_cells(path, {top_t, top_v})
    for label, h in (("best mean test", top_t), ("best mean validation", top_v)):
        i = hashes.index(h)
        print(f"  {label}: hash {h}; mean val {100 * mean_val[i]:.2f}, mean test {100 * mean_test[i]:.2f}")
        print("    ops", cells[h]["ops"])
        print("    matrix", cells[h]["matrix"])
    parent = ae.random_cell(random.Random(7))
    child = ae.mutate(parent, random.Random(8))
    for label, (bits, ops) in (("parent", parent), ("child", child)):
        i = hashes.index(ae.cell_hash(bits, ops))
        print(f"  mutation example {label}: edges {[e for b, e in zip(bits, ae.EDGES) if b]}, "
              f"ops {[ae.OPS[o] for o in ops]}, mean val {100 * mean_val[i]:.2f}")
    return cv, lk, cells


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
