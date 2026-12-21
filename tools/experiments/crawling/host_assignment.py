"""Numbers in the library page distributed-crawling: assigning hosts to crawler nodes. Standard library only.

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
    chash = {}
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
        chash[v] = (mv, ld4)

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

    # ------------------------------------------------------------------------------------------
    print('\n== Reference pass (Nov 2026)')
    assert round(moved(m4, m5), 3) == 0.801 and sum(h % 4 == h % 5 for h in range(20)) == 4
    assert round(1e10 / 300 / 86400) == 386 and round(1e9 / (30 * 86400)) == 386
    assert gaps == [1000, 2, 1, 7, 1, 39, 990] and sum(vb(g) for g in gaps) == 9

    # --- modular hashing, 6 -> 7 nodes: a host stays only if h mod 6 == h mod 7, i.e. h mod 42 in 0..5
    stay = [h for h in range(42) if h % 6 == h % 7]
    m6, m7 = modular(HOSTS, 6), modular(HOSTS, 7)
    print(f"  6 -> 7 nodes: residues mod 42 that stay {stay}; expected moved {1 - len(stay) / 42:.4f}; on the synthetic hosts {moved(m6, m7):.3f}")
    assert stay == [0, 1, 2, 3, 4, 5] and abs(moved(m6, m7) - 6 / 7) < 0.005
    # in general n -> n+1: residues mod n(n+1) that stay are 0..n-1
    for n in range(2, 12):
        assert [h for h in range(n * (n + 1)) if h % n == h % (n + 1)] == list(range(n))

    # --- consistent hashing: the expected share of a node among n + 1 uniformly placed nodes is 1/(n+1)
    rnd = random.Random(1)
    shares = []
    for _ in range(20000):
        pts = sorted(rnd.random() for _ in range(5))
        new = rnd.randrange(5)                       # which of the five is "the new node"
        shares.append((pts[new] - pts[new - 1]) % 1.0)   # the arc that ends at its point
    print(f"  mean arc of one of 5 uniformly placed nodes over 20,000 placements: {statistics.mean(shares):.4f} (1/5 = 0.2)")
    assert abs(statistics.mean(shares) - 0.2) < 0.005

    # --- reference encoding of a similar list (one possible byte layout, for illustration)
    proto = [1000, 1002, 1003, 1010, 1011, 1050, 2040]          # page 1001's list
    other = [1000, 1002, 1003, 1010, 1011, 1012, 2040]          # page 1004: drops 1050, adds 1012
    g2 = [other[0]] + [b - a for a, b in zip(other, other[1:])]
    own = sum(vb(x) for x in g2)
    dropped = [i for i, x in enumerate(proto) if x not in other]
    added = [x for x in other if x not in proto]
    # layout: 1 byte offset to the prototype row, 1 byte count of dropped entries, 1 byte per dropped position,
    # then each added identifier as a variable-byte gap from the page's own number (1004)
    ref_bytes = 1 + 1 + len(dropped) + sum(vb(abs(x - 1004)) for x in added)
    print(f"  page 1004: gaps {g2} = {own} bytes on its own; by reference: dropped positions {dropped}, added {added} -> {ref_bytes} bytes")
    assert own == 9 and dropped == [5] and added == [1012] and ref_bytes == 4 and vb(1012 - 1004) == 1
    rebuilt = sorted([x for i, x in enumerate(proto) if i not in dropped] + added)
    assert rebuilt == other
    print(f"  three bits a link (Manning et al. 2008, section 20.4): 4e9 pages x 10 links x 3 bits = {4e9 * 10 * 3 / 8 / 1e9:.0f} GB, against 320 GB")
    assert 4e9 * 10 * 3 / 8 / 1e9 == 15 and 4e9 * 10 * 8 / 1e9 == 320

    # --- worked problem: gap-encode another list
    lst2 = [4998, 5001, 5002, 5003, 5040, 5300, 9000, 70000]
    gp2 = [lst2[0]] + [b - a for a, b in zip(lst2, lst2[1:])]
    print(f"  list {lst2}: gaps {gp2}, bytes {[vb(g) for g in gp2]}, total {sum(vb(g) for g in gp2)} vs {4 * len(lst2)}")
    assert gp2 == [4998, 3, 1, 1, 37, 260, 3700, 61000] and [vb(g) for g in gp2] == [2, 1, 1, 1, 1, 2, 2, 3]
    assert sum(vb(g) for g in gp2) == 13

    # --- Manning, Raghavan and Schutze (2008), Exercise 20.5: rows that each refer to the row before; decoding row n follows n - 1 references
    rows = {1: ("fresh", [1])}
    for i in range(2, 9):
        rows[i] = ("ref", 1, [i])                    # the same as the row at offset 1, with i added
    def decode(i, depth=0):
        r = rows[i]
        if r[0] == "fresh":
            return list(r[1]), depth
        base, d = decode(i - r[1], depth + 1)
        return sorted(base + r[2]), d
    for i in (1, 2, 5, 8):
        lst_i, d = decode(i)
        assert lst_i == list(range(1, i + 1)) and d == i - 1
    print("  chain of references: decoding row n takes n - 1 levels of indirection (checked for n = 1, 2, 5, 8)")
    # Manning, Raghavan and Schutze (2008), Exercise 20.4: three bits name eight values; seven offsets plus one value for "no prototype"
    assert 2 ** 3 == 7 + 1

    # ------------------------------------------------------------------------------------------
    # Asserts for every printed number the page uses (December 2026). They print nothing.
    def r3(x):
        return round(x, 3)
    def qs3(xs):
        a, _, c = statistics.quantiles(xs, n=4, method='inclusive')
        return r3(statistics.median(xs)), r3(a), r3(c)
    # section 1: modular hashing
    assert r3(moved(m10, m11)) == 0.908
    assert r3(max_load(m4, 4)) == 1.005
    # section 2: consistent hashing, 30 seeded placements (page rounds loads to two places)
    mv1, ld1 = chash[1]
    mv100, ld100 = chash[100]
    assert qs3(mv1) == (0.182, 0.066, 0.327)
    assert qs3(mv100) == (0.204, 0.187, 0.212)
    assert qs3(ld1) == (2.096, 1.878, 2.841)
    assert tuple(round(x, 2) for x in [statistics.median(ld1)] + statistics.quantiles(ld1, n=4, method='inclusive')[::2]) == (2.10, 1.88, 2.84)
    assert qs3(ld100) == (1.079, 1.062, 1.112)
    assert tuple(round(x, 2) for x in [statistics.median(ld100)] + statistics.quantiles(ld100, n=4, method='inclusive')[::2]) == (1.08, 1.06, 1.11)
    # reference pass: mean arc at the printed precision
    assert round(statistics.mean(shares), 4) == 0.1999
    # section 3: the ring in the figure
    assert [h for h in FIGURE_HOSTS if a[h] != a5[h]] == ["cnn.com", "unc.edu"]
    assert all(a5[h] == "E" for h in ["cnn.com", "unc.edu"]) and a["cnn.com"] == a["unc.edu"] == "C"
    owned = {n: sum(a[h] == n for h in FIGURE_HOSTS) for n in "ABCD"}
    assert owned["A"] == 0 and owned["D"] == 5
    assert sum(am4[h] != am5[h] for h in FIGURE_HOSTS) == 10 and len(FIGURE_HOSTS) == 12
    # section 5: seven random links among 4 billion, 30 seeded draws
    sq = statistics.quantiles(sizes, n=4, method='inclusive')
    assert statistics.median(sizes) == 32 and (sq[0], sq[2]) == (32, 33) and (min(sizes), max(sizes)) == (30, 34)
