"""Every number in the worked examples of /wiki/near-duplicate-detection. Standard library only.

Running example: two sentences that differ in two words.
    d1 = "the crawler fetches each page and follows its links to new pages"
    d2 = "the crawler fetches every page and follows its links to other pages"

Sections:
  1. 3-word shingles, intersection, union, Jaccard.
  2. MinHash by hand: the 15 shingles of the union numbered 0..14 in sorted order,
     six hash functions h(x) = (a x + b) mod 17, minimum per document, agreement.
  3. MinHash convergence: estimate of J for m = 1..500 hash functions, 30 seeded runs,
     median and IQR (repository convention). Used by tools/figures/near-duplicate-detection.py.
  4. Simhash: 64-bit fingerprints (features = words, weight = count), Hamming distances,
     cosine similarities, and the random-hyperplane prediction 1 - theta/pi.
  5. Banding a 200-value sketch: probability that a pair becomes a candidate.

Run:  python nearduplicate_math.py
"""
import hashlib
import math
import random
import statistics

D1 = "the crawler fetches each page and follows its links to new pages"
D2 = "the crawler fetches every page and follows its links to other pages"
D3 = "a rose is a rose is a rose"   # unrelated text, for contrast in the simhash section
K = 3
P = 17                                  # prime larger than the 15 shingles of the union
HAND = [(1, 0), (3, 5), (5, 2), (7, 11), (11, 3), (13, 8)]   # (a, b) for the by-hand example
M_MAX = 500
RUNS = 30


def shingles(text, k=K):
    w = text.lower().split()
    return {" ".join(w[i:i + k]) for i in range(len(w) - k + 1)}


def jaccard(a, b):
    return len(a & b) / len(a | b)


def h64(seed, s):
    """A 64-bit hash of string s under a seed (blake2b), standing in for a random hash function."""
    return int.from_bytes(hashlib.blake2b(f"{seed}|{s}".encode(), digest_size=8).digest(), "big")


def minhash_matches(s1, s2, seeds):
    """1 where the minimum hash of s1 equals that of s2, for each seed."""
    return [int(min(h64(sd, x) for x in s1) == min(h64(sd, x) for x in s2)) for sd in seeds]


def convergence(s1, s2, m_max=M_MAX, runs=RUNS):
    """For each run r (seeded), the running estimate after m = 1..m_max hash functions."""
    out = []
    for r in range(runs):
        rng = random.Random(r)
        seeds = [rng.getrandbits(32) for _ in range(m_max)]
        hits = minhash_matches(s1, s2, seeds)
        est, c = [], 0
        for m, x in enumerate(hits, 1):
            c += x
            est.append(c / m)
        out.append(est)
    return out


def quartiles(xs):
    q = statistics.quantiles(xs, n=4, method='inclusive')
    return q[0], statistics.median(xs), q[2]


def simhash(text, bits=64):
    counts = {}
    for w in text.lower().split():
        counts[w] = counts.get(w, 0) + 1
    v = [0] * bits
    for w, c in counts.items():
        h = int.from_bytes(hashlib.md5(w.encode()).digest()[:bits // 8], "big")
        for i in range(bits):
            v[i] += c if (h >> (bits - 1 - i)) & 1 else -c
    return sum(1 << (bits - 1 - i) for i in range(bits) if v[i] > 0), v, counts


def cosine(c1, c2):
    dot = sum(c1[w] * c2.get(w, 0) for w in c1)
    return dot / math.sqrt(sum(x * x for x in c1.values()) * sum(x * x for x in c2.values()))


if __name__ == "__main__":
    s1, s2 = shingles(D1), shingles(D2)
    U = sorted(s1 | s2)
    print("== 1. shingles, k = 3")
    print(f"  |S1| = {len(s1)}, |S2| = {len(s2)}, |S1 & S2| = {len(s1 & s2)}, |S1 | S2| = {len(U)}, J = {jaccard(s1, s2):.4f}")
    for i, s in enumerate(U):
        print(f"  {i:2d}  {s:28s} {'d1' if s in s1 else '  '} {'d2' if s in s2 else '  '}")

    print("== 2. MinHash by hand, h(x) = (a x + b) mod 17 on shingle numbers")
    ids1 = [U.index(s) for s in s1]
    ids2 = [U.index(s) for s in s2]
    agree = 0
    for a, b in HAND:
        h = lambda x: (a * x + b) % P
        m1 = min(ids1, key=h); m2 = min(ids2, key=h)
        same = h(m1) == h(m2)
        agree += same
        print(f"  a={a:2d} b={b:2d}: min d1 = {h(m1):2d} (shingle {m1}), min d2 = {h(m2):2d} (shingle {m2}), {'agree' if same else 'differ'}")
    print(f"  agreement {agree}/{len(HAND)} = {agree / len(HAND):.3f}; true J = {jaccard(s1, s2):.3f}")

    print(f"== 3. convergence, {RUNS} runs, median [IQR] of the estimate")
    J = jaccard(s1, s2)
    runs = convergence(s1, s2)
    for m in (1, 5, 10, 20, 50, 100, 200, 500):
        lo, med, hi = quartiles([r[m - 1] for r in runs])
        print(f"  m = {m:3d}: median {med:.3f} [{lo:.3f}, {hi:.3f}]   std error sqrt(J(1-J)/m) = {math.sqrt(J * (1 - J) / m):.3f}")

    print("== 4. simhash, 64 bits, words weighted by count")
    f1, v1, c1 = simhash(D1); f2, v2, c2 = simhash(D2); f3, v3, c3 = simhash(D3)
    for name, f in (("d1", f1), ("d2", f2), ("d3", f3)):
        print(f"  {name}: {f:016x}")
    for (na, fa, ca), (nb, fb, cb) in (((("d1", f1, c1)), ("d2", f2, c2)), (("d1", f1, c1), ("d3", f3, c3))):
        ham = bin(fa ^ fb).count("1")
        cos = cosine(ca, cb)
        theta = math.acos(cos)
        print(f"  {na} vs {nb}: Hamming {ham}, agree {64 - ham}/64 = {(64 - ham) / 64:.3f}; cosine {cos:.4f}, "
              f"angle {math.degrees(theta):.1f} deg, 1 - theta/pi = {1 - theta / math.pi:.3f}")
    print("  first 8 bits of d1, with the accumulated weights:")
    print("   ", v1[:8], format(f1 >> 56, "08b"))
    print("  d1 word hashes, first 8 bits:")
    for w in sorted(c1):
        h = int.from_bytes(hashlib.md5(w.encode()).digest()[:8], "big")
        print(f"    {w:8s} x{c1[w]}  {format(h >> 56, '08b')}")
    # Manku et al.'s threshold: at most 3 of 64 bits differ. Under the random-hyperplane model,
    # expected agreement 61/64 corresponds to theta = pi * 3/64.
    th = math.pi * 3 / 64
    print(f"  3 of 64 bits differing <-> angle {math.degrees(th):.1f} deg, cosine {math.cos(th):.4f} (expected-value correspondence)")

    print("== 5. banding: sketch of 200 values cut into b bands of r rows; P(pair shares a band) = 1 - (1 - J^r)^b")
    for b, r in ((20, 10), (40, 5), (10, 20)):
        vals = ", ".join(f"J={J_:.2f}: {1 - (1 - J_ ** r) ** b:.4f}" for J_ in (1 / 3, 0.5, 0.8, 0.9, 0.95))
        print(f"  b={b}, r={r}: {vals}")
        # threshold where the S-curve is steepest, approximately (1/b)^(1/r)
        print(f"    approximate threshold (1/b)^(1/r) = {(1 / b) ** (1 / r):.3f}")
