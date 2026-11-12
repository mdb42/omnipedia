"""Numbers in /wiki/distributed-crawling: assigning hosts to crawler nodes. Standard library only.

  1. Modular hashing, hash(host) mod n: fraction of hosts that move when a node is added (4 -> 5)
     or removed (5 -> 4). Expected: 1 - 1/(n+1) for an addition, since h mod 4 = h mod 5 exactly
     when h mod 20 is 0..3.
  2. Consistent hashing on a ring of 2**32 positions: fraction that moves, and the load of the
     busiest node, with 1 point per node and with 100 virtual points per node.
     30 seeded runs (node positions drawn from the seed), median and IQR.
  3. The small ring drawn in the article's figure: 4 nodes, 12 hosts, positions printed.
  4. Gap encoding of an adjacency list, the example in the article.
  5. The same encoding for seven random page ids among 4 billion (no locality), 30 seeded runs.
  6. Days for one machine to fetch 10 billion pages at a few hundred pages a second.

Hosts are 100,000 synthetic names host00000.example ... host99999.example.
Run:  python host_assignment.py
"""
import bisect
import hashlib
import statistics

RING = 2 ** 32
HOSTS = [f"host{i:05d}.example" for i in range(100_000)]
# the hosts drawn on the ring in the article's figure (chosen so that their labels do not collide)
FIGURE_HOSTS = ["nasa.gov", "debian.org", "europa.eu", "ncsu.edu", "nytimes.com", "cnn.com",
                "unc.edu", "kernel.org", "github.com", "acm.org", "stanford.edu", "python.org"]


def h32(s):
    return int.from_bytes(hashlib.sha1(s.encode()).digest()[:4], "big")


def modular(hosts, n):
    return {h: h32(h) % n for h in hosts}


def ring(nodes, vnodes, seed):
    pts = sorted((h32(f"seed{seed}|{node}|{v}"), node) for node in nodes for v in range(vnodes))
    return [p for p, _ in pts], [n for _, n in pts]


def assign(hosts, ringpts):
    pos, owner = ringpts
    out = {}
    for h in hosts:
        i = bisect.bisect_left(pos, h32(h))   # first node point clockwise from the host
        out[h] = owner[i % len(pos)]
    return out


def moved(a, b):
    return sum(a[h] != b[h] for h in a) / len(a)


def max_load(a, n):
    c = {}
    for v in a.values():
        c[v] = c.get(v, 0) + 1
    return max(c.values()) / (len(a) / n)   # busiest node relative to a perfectly even share


def q(xs):
    qs = statistics.quantiles(xs, n=4, method='inclusive')
    return f"{statistics.median(xs):.3f} [{qs[0]:.3f}, {qs[2]:.3f}]"


if __name__ == "__main__":
    print("== 1. modular hashing")
    m4, m5 = modular(HOSTS, 4), modular(HOSTS, 5)
    print(f"  4 -> 5 nodes: {moved(m4, m5):.3f} of hosts move (expected {1 - 1 / 5:.3f})")
    m10, m11 = modular(HOSTS, 10), modular(HOSTS, 11)
    print(f"  10 -> 11 nodes: {moved(m10, m11):.3f} move (expected {1 - 1 / 11:.3f})")
    print(f"  max load with 4 nodes: {max_load(m4, 4):.3f} of the even share")

    print("== 2. consistent hashing, 30 runs, median [IQR]")
    for v in (1, 100):
        mv, ld4, ldrm = [], [], []
        for seed in range(30):
            r4 = ring(["n1", "n2", "n3", "n4"], v, seed)
            r5 = ring(["n1", "n2", "n3", "n4", "n5"], v, seed)
            a4, a5 = assign(HOSTS, r4), assign(HOSTS, r5)
            mv.append(moved(a4, a5)); ld4.append(max_load(a4, 4))
            # every moved host must have moved to the new node
            assert all(a5[h] == "n5" for h in HOSTS if a4[h] != a5[h])
        print(f"  {v:3d} point(s) per node: 4 -> 5 moves {q(mv)} of hosts (ideal 0.200); busiest of 4 nodes {q(ld4)} x even share")

    print("== 3. the ring in the figure (positions as fractions of the ring)")
    nodes = ["A", "B", "C", "D"]
    hosts = FIGURE_HOSTS
    pos, own = ring(nodes, 1, 0)
    print("  nodes:", ", ".join(f"{n} {p / RING:.3f}" for p, n in zip(pos, own)))
    a = assign(hosts, (pos, own))
    for h in hosts:
        print(f"  {h:14s} {h32(h) / RING:.3f} -> {a[h]}")
    pos5, own5 = ring(nodes + ["E"], 1, 0)
    a5 = assign(hosts, (pos5, own5))
    print("  E at", f"{[p for p, n in zip(pos5, own5) if n == 'E'][0] / RING:.3f};",
          "moved:", [h for h in hosts if a[h] != a5[h]])
    am4 = {h: h32(h) % 4 for h in hosts}; am5 = {h: h32(h) % 5 for h in hosts}
    print("  modular 4 -> 5 moves", sum(am4[h] != am5[h] for h in hosts), "of", len(hosts))

    print("== 4. gap encoding")
    lst = [1000, 1002, 1003, 1010, 1011, 1050, 2040]
    gaps = [lst[0]] + [b - a for a, b in zip(lst, lst[1:])]
    print("  list", lst, "gaps", gaps)
    vb = lambda x: max(1, (x.bit_length() + 6) // 7)
    print("  variable-byte sizes", [vb(g) for g in gaps], "total", sum(vb(g) for g in gaps), "bytes vs", 4 * len(lst), "bytes at 32 bits")

    print("== 5. the same seven links without locality: random ids among 4 billion, 30 seeded runs")
    import random
    sizes = []
    for seed in range(30):
        rnd = sorted(random.Random(seed).sample(range(4_000_000_000), 7))
        g = [rnd[0]] + [b - a for a, b in zip(rnd, rnd[1:])]
        sizes.append(sum(vb(x) for x in g))
    qs = statistics.quantiles(sizes, n=4, method='inclusive')
    print(f"  variable-byte total: median {statistics.median(sizes)} [{qs[0]}, {qs[2]}] bytes, min {min(sizes)}, max {max(sizes)}, vs 28 at 32 bits")

    print("== 6. one machine at a few hundred pages a second")
    for rate in (200, 300, 500):
        print(f"  {rate} pages/s: 10 billion pages take {1e10 / rate / 86400:.0f} days")
