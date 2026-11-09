"""Minimum number of NAND gates for each two-input logic function.

Article: artificial-life-platforms.

Lenski, Ofria, Pennock and Adami (2003, Table 1) reward an Avida organism for each of nine
logic functions by a factor 2^n, where n is the minimum number of nand operations needed to
perform the function. This script checks those n by exhaustive search over straight-line
NAND circuits: gate k takes two inputs, each either A, B, or the output of an earlier gate.
A function costs n if some circuit of n gates has a gate computing it, and no circuit of
fewer gates does. Functions are 4-bit truth tables over (A, B) in the order
(0,0), (0,1), (1,0), (1,1). The search is deterministic; no randomness is involved.
Run: python tools/experiments/evolution/nand_costs.py
"""
from itertools import combinations_with_replacement

A, B = 0b1100, 0b1010          # truth-table columns: bit for (A,B) = (1,1),(1,0),(0,1),(0,0)
MASK = 0b1111
MAX_GATES = 6

FUNCS = {                       # name in Lenski et al. (2003): truth table(s)
    "NOT":   [~A & MASK, ~B & MASK],
    "NAND":  [~(A & B) & MASK],
    "AND":   [A & B],
    "OR_N":  [(A | ~B) & MASK, (~A | B) & MASK],
    "OR":    [A | B],
    "AND_N": [A & ~B & MASK, ~A & B & MASK],
    "NOR":   [~(A | B) & MASK],
    "XOR":   [A ^ B],
    "EQU":   [~(A ^ B) & MASK],
}
TABLE1_REWARD = {"NOT": 2, "NAND": 2, "AND": 4, "OR_N": 4, "OR": 8, "AND_N": 8,
                 "NOR": 16, "XOR": 16, "EQU": 32}


def min_costs():
    best = {}

    def search(wires, gates):
        for w in wires[2:]:
            if w not in best or gates < best[w]:
                best[w] = gates
        if gates == MAX_GATES:
            return
        for x, y in combinations_with_replacement(range(len(wires)), 2):
            search(wires + [~(wires[x] & wires[y]) & MASK], gates + 1)

    search([A, B], 0)
    return best


def main():
    cost = min_costs()
    print(f"{'function':8} {'min NAND gates':>15} {'2^n':>5} {'Table 1 reward':>15}")
    for name, tables in FUNCS.items():
        n = min(cost.get(t, float("inf")) for t in tables)
        print(f"{name:8} {n:>15} {2 ** n:>5} {TABLE1_REWARD[name]:>15}")


if __name__ == "__main__":
    main()
