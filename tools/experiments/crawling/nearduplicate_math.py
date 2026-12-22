"""Every number in the worked examples of the Library page near-duplicate-detection. Standard library only.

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
    lo, med, hi = quartiles([r[200 - 1] for r in runs])
    assert (round(med, 3), round(lo, 3), round(hi, 3)) == (0.333, 0.315, 0.345)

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
    assert round(math.degrees(th), 1) == 8.4 and round(math.cos(th), 4) == 0.9892

    print("== 5. banding: sketch of 200 values cut into b bands of r rows; P(pair shares a band) = 1 - (1 - J^r)^b")
    for b, r in ((20, 10), (40, 5), (10, 20)):
        vals = ", ".join(f"J={J_:.2f}: {1 - (1 - J_ ** r) ** b:.4f}" for J_ in (1 / 3, 0.5, 0.8, 0.9, 0.95))
        print(f"  b={b}, r={r}: {vals}")
        # threshold where the S-curve is steepest, approximately (1/b)^(1/r)
        print(f"    approximate threshold (1/b)^(1/r) = {(1 / b) ** (1 / r):.3f}")

    # ------------------------------------------------------------------------------------------
    print('\n== Reference pass (Nov 2026)')
    from itertools import product
    assert (len(s1), len(s2), len(s1 & s2), len(U)) == (10, 10, 5, 15) and abs(J - 1 / 3) < 1e-12
    assert agree == 1
    # the by-hand table: (minimum over d1, its shingle, minimum over d2, its shingle) for each (a, b)
    hand_rows = []
    for a, b in HAND:
        hh = lambda x: (a * x + b) % P
        m1 = min(ids1, key=hh); m2 = min(ids2, key=hh)
        hand_rows.append((hh(m1), m1, hh(m2), m2))
    assert hand_rows == [(0, 0, 0, 0), (3, 5, 0, 4), (0, 3, 1, 10), (0, 13, 2, 6), (0, 9, 1, 6), (4, 1, 0, 2)]

    # --- MinHash: the whole family h(x) = (a x + b) mod 17, a = 1..16, b = 0..16 (272 functions)
    fam = [(a, b) for a in range(1, P) for b in range(P)]
    hits_fam = 0
    for a, b in fam:
        h = lambda x: (a * x + b) % P
        hits_fam += min(map(h, ids1)) == min(map(h, ids2))
    print(f"  all {len(fam)} functions (a x + b) mod 17: minima agree for {hits_fam} = {hits_fam / len(fam):.4f}; J = {J:.4f}")
    assert hits_fam == 91
    # and all 15! orderings would give exactly 5/15; check the counting argument on a smaller case by brute force:
    # sets A = {0,1,2}, B = {1,2,3,4} in a universe of 5 elements, all 120 permutations
    from itertools import permutations
    A_, B_ = {0, 1, 2}, {1, 2, 3, 4}
    eq = sum(min(p[x] for x in A_) == min(p[x] for x in B_) for p in permutations(range(5)))
    print(f"  brute force over 5! orderings: minima agree in {eq} of 120 = {eq / 120:.4f}; Jaccard = {len(A_ & B_) / len(A_ | B_):.4f}")
    assert eq == 48 and len(A_ & B_) / len(A_ | B_) == 0.4

    # --- standard errors quoted in the article, and the sketch size for a wanted standard error
    se = lambda j, m: math.sqrt(j * (1 - j) / m)
    assert [round(se(1 / 3, m), 3) for m in (10, 50, 100, 200)] == [0.149, 0.067, 0.047, 0.033]
    need = lambda j, e: math.ceil(j * (1 - j) / e ** 2 - 1e-9)
    print(f"  sketch size for standard error 0.02: J = 0.9 -> {need(0.9, 0.02)}, J = 0.5 -> {need(0.5, 0.02)}; "
          f"se at m = 200: J = 0.9 -> {se(0.9, 200):.4f}, J = 0.5 -> {se(0.5, 200):.4f}")
    assert need(0.9, 0.02) == 225 and need(0.5, 0.02) == 625
    assert round(se(0.9, 200), 4) == 0.0212 and round(se(0.5, 200), 4) == 0.0354

    # --- banding: the S-curve 1 - (1 - s^r)^b, its three thresholds, and a small exact check
    S = lambda s, b, r: 1 - (1 - s ** r) ** b
    assert round(S(0.9, 20, 10), 4) == 0.9998 and round(S(0.5, 20, 10), 3) == 0.019 and round(S(1 / 3, 20, 10), 4) == 0.0003
    assert round(S(0.5, 40, 5), 2) == 0.72 and round(S(1 / 3, 40, 5), 2) == 0.15
    for b, r in ((40, 5), (20, 10), (10, 20), (25, 8), (8, 25)):
        approx = (1 / b) ** (1 / r)
        half = (1 - 2 ** (-1 / b)) ** (1 / r)
        steep = ((r - 1) / (b * r - 1)) ** (1 / r)
        print(f"  b={b:2d} r={r:2d}: (1/b)^(1/r) = {approx:.3f}, half-way point = {half:.3f}, steepest point = {steep:.3f}; "
              f"S(0.5) = {S(0.5, b, r):.4f}, S(0.7) = {S(0.7, b, r):.4f}, S(0.8) = {S(0.8, b, r):.4f}, S(0.9) = {S(0.9, b, r):.4f}")
        assert abs(S(half, b, r) - 0.5) < 1e-12
        # the steepest point is where the second derivative changes sign
        curv = lambda s: (S(s + 1e-4, b, r) - 2 * S(s, b, r) + S(s - 1e-4, b, r))
        assert curv(steep - 0.01) > 0 > curv(steep + 0.01)
    assert [round((1 / b) ** (1 / r), 2) for b, r in ((40, 5), (20, 10), (10, 20))] == [0.48, 0.74, 0.89]
    assert [round(((r - 1) / (b * r - 1)) ** (1 / r), 3) for b, r in ((40, 5), (20, 10), (10, 20))] == [0.458, 0.734, 0.889]
    assert [round((1 - 2 ** (-1 / b)) ** (1 / r), 3) for b, r in ((40, 5), (20, 10), (10, 20))] == [0.444, 0.713, 0.874]
    assert round((1 / 25) ** (1 / 8), 3) == 0.669 and round(S(0.8, 25, 8), 3) == 0.990 and round(S(0.5, 25, 8), 3) == 0.093
    assert round(S(0.8, 20, 10), 3) == 0.897 and round(S(0.8, 10, 20), 3) == 0.109 and round(S(0.7, 25, 8), 3) == 0.773
    assert round(S(0.7, 20, 10), 3) == 0.436
    # value of the S-curve at s = (1/b)^(1/r) is 1 - (1 - 1/b)^b, a little above 1 - 1/e = 0.632
    at = [round(1 - (1 - 1 / b) ** b, 3) for b in (40, 20, 10)]
    print("  S at (1/b)^(1/r) for b = 40, 20, 10:", at, " 1 - 1/e =", round(1 - 1 / math.e, 3))
    assert at == [0.637, 0.642, 0.651]
    # Bernoulli: S(s) <= b s^r everywhere
    assert all(S(s / 100, b, r) <= b * (s / 100) ** r + 1e-12 for b, r in ((40, 5), (20, 10), (10, 20)) for s in range(1, 100))
    # exact check of the formula with b = 2 bands of r = 2 on independent positions that agree with probability s
    for s in (0.3, 0.6):
        tot = 0.0
        for bits in product((0, 1), repeat=4):
            pr = math.prod(s if x else 1 - s for x in bits)
            if (bits[0] and bits[1]) or (bits[2] and bits[3]):
                tot += pr
        assert abs(tot - S(s, 2, 2)) < 1e-12
    print("  S-curve formula equals the enumerated probability for b = 2, r = 2")

    # --- simhash with +1/-1 votes: the exact probability that one bit agrees for d1 and d2, by enumerating
    # every assignment of signs to the 14 distinct words (10 shared, 2 only in d1, 2 only in d2)
    words = sorted(set(c1) | set(c2))
    assert len(words) == 14 and len(set(c1) & set(c2)) == 10
    same = 0
    for signs in product((1, -1), repeat=len(words)):
        sg = dict(zip(words, signs))
        t1 = sum(sg[w] * c for w, c in c1.items()); t2 = sum(sg[w] * c for w, c in c2.items())
        same += (t1 > 0) == (t2 > 0)
    p_exact = same / 2 ** len(words)
    theta12 = math.acos(cosine(c1, c2))
    print(f"  d1, d2: exact P(bit agrees) with +1/-1 votes = {same}/{2 ** len(words)} = {p_exact:.4f}; 1 - theta/pi = {1 - theta12 / math.pi:.4f}")
    assert round(1 - theta12 / math.pi, 3) == 0.814 and round(math.degrees(theta12), 1) == 33.6
    ham12 = bin(f1 ^ f2).count("1"); ham13 = bin(f1 ^ f3).count("1")
    assert (ham12, ham13) == (7, 37) and f"{f1:016x}" == "93264c674404019d" and f"{f2:016x}" == "91060e274484039d"
    assert same == 13612 and round(p_exact, 3) == 0.831
    sd = math.sqrt(p_exact * (1 - p_exact) / 64)
    assert round(sd, 3) == 0.047 and round(math.sqrt(0.814 * 0.186 / 64), 3) == 0.049
    print(f"  standard deviation of the agreeing fraction over 64 bits: {sd:.3f} (with the exact p), "
          f"{math.sqrt(0.814 * 0.186 / 64):.3f} (with 0.814); observed {57 / 64:.3f}")
    # observed 57/64 against both predictions, in standard deviations, from unrounded values
    p_formula = 1 - theta12 / math.pi
    z_formula = (57 / 64 - p_formula) / math.sqrt(p_formula * (1 - p_formula) / 64)
    z_exact = (57 / 64 - p_exact) / sd
    print(f"  observed 57/64 lies {z_formula:.3f} SD above 1 - theta/pi and {z_exact:.3f} SD above the exact +1/-1 value")
    assert round(z_formula, 1) == 1.6 and round(z_exact, 1) == 1.3

    # --- finding fingerprints within k bits: cut 64 bits into k + 1 or more blocks; one block must be identical
    blocks = lambda f, n: [(f >> (64 - (i + 1) * 64 // n)) & ((1 << (64 // n)) - 1) for i in range(n)]
    eq8 = [i + 1 for i, (x, y) in enumerate(zip(blocks(f1, 8), blocks(f2, 8))) if x == y]
    eq4 = [i + 1 for i, (x, y) in enumerate(zip(blocks(f1, 4), blocks(f2, 4))) if x == y]
    print(f"  d1 vs d2 (7 bits differ): identical 8-bit blocks {eq8}, identical 16-bit blocks {eq4}")
    assert eq8 == [5, 8] and eq4 == []
    # the block method against brute force: 3,000 random fingerprints plus 300 planted within 0..5 bits of a query
    rng = random.Random(0)
    query = rng.getrandbits(64)
    store = [rng.getrandbits(64) for _ in range(3000)]
    for _ in range(300):
        y = query
        for pos in rng.sample(range(64), rng.randint(0, 5)):
            y ^= 1 << pos
        store.append(y)
    tables = [{} for _ in range(4)]
    for fp in store:
        for i, blk in enumerate(blocks(fp, 4)):
            tables[i].setdefault(blk, []).append(fp)
    cands = {fp for i, blk in enumerate(blocks(query, 4)) for fp in tables[i].get(blk, [])}
    found = {fp for fp in cands if bin(fp ^ query).count('1') <= 3}
    brute = {fp for fp in store if bin(fp ^ query).count('1') <= 3}
    print(f"  block search: {len(cands)} candidates of {len(store)} examined, {len(found)} within 3 bits; brute force finds {len(brute)}")
    assert found == brute and len(brute) > 50 and len(cands) < len(store)
    assert (len(store), len(cands), len(brute)) == (3300, 212, 136)
    assert round(1e8 / 2 ** 65 * 1e12, 1) == 2.7      # n^2 / 2^65 for n = 10^4 shingles, in units of 1e-12
    print(f"  expected fingerprints sharing one given 16-bit block among 8e9 random ones: {8e9 / 2 ** 16:.0f}; among 2^34: {2 ** 34 // 2 ** 16}")
    assert round(8e9 / 2 ** 16) == 122070 and 2 ** 34 // 2 ** 16 == 262144
    # Problem 5: k = 7 needs 8 blocks of 8 bits; fingerprints sharing one 8-bit block among 8e9
    print(f"  k = 7: {7 + 1} blocks of {64 // 8} bits; sharing one 8-bit block among 8e9: {8e9 / 2 ** 8:.0f}")
    assert 8e9 / 2 ** 8 == 31_250_000

    # --- worked problems: the two sentences with k = 2 and k = 4
    for k in (2, 4):
        a, b = shingles(D1, k), shingles(D2, k)
        print(f"  k = {k}: |S1| = {len(a)}, |S2| = {len(b)}, shared {len(a & b)}, union {len(a | b)}, J = {jaccard(a, b):.4f}")
    a, b = shingles(D1, 2), shingles(D2, 2)
    assert (len(a), len(b), len(a & b), len(a | b)) == (11, 11, 7, 15)
    a, b = shingles(D1, 4), shingles(D2, 4)
    assert (len(a), len(b), len(a & b), len(a | b)) == (9, 9, 3, 15)
    a, b = shingles(D1, 1), shingles(D2, 1)
    assert (len(a), len(b), len(a & b), len(a | b)) == (12, 12, 10, 14)
    # the shingle-length example: d3 = "a rose is a rose is a rose", d4 = "a rose is a flower which is a rose"
    D4 = "a rose is a flower which is a rose"
    for k in (3, 2):
        a, b = shingles(D3, k), shingles(D4, k)
        print(f"  d3, d4, k = {k}: |S3| = {len(a)}, |S4| = {len(b)}, shared {len(a & b)}, union {len(a | b)}, J = {jaccard(a, b):.4f}")
    a, b = shingles(D3, 3), shingles(D4, 3)
    assert (len(a), len(b), len(a & b), len(a | b)) == (3, 7, 3, 7)
    a, b = shingles(D3, 2), shingles(D4, 2)
    assert (len(a), len(b), len(a & b), len(a | b)) == (3, 6, 3, 6)

    # --- Problem 2, adapted from Exercise 19.8 of Manning, Raghavan and Schutze (2008) with new numbers:
    # 40% of A's indexed URLs are in B's index and 50% of B's are in A's, so 0.40 |A| = 0.50 |B|
    ratio = 0.40 / 0.50
    dup_removed = 1 - ratio            # fraction of the crawl that B removed
    q_together = 2 * dup_removed       # reading 1: both copies of a pair crawled or neither
    p = 0.5                            # reading 2: each URL crawled with probability p; B in A gives p = 0.50
    q_indep = (1 - 0.40 / p) * 2 / p   # from 0.40 = p (1 - q p / 2)
    print(f"  Problem 2: |B|/|A| = {ratio:.2f}; B removed {dup_removed:.2f} of the crawl; "
          f"copies together: with a duplicate {q_together:.2f}, without {1 - q_together:.2f}; "
          f"independent URLs: with a duplicate {q_indep:.2f}, without {1 - q_indep:.2f}")
    assert abs(ratio - 0.8) < 1e-12 and abs(dup_removed - 0.2) < 1e-12
    assert abs(q_together - 0.4) < 1e-12 and abs((1 - q_together) - 0.6) < 1e-12
    assert abs(q_indep - 0.8) < 1e-12 and abs((1 - q_indep) - 0.2) < 1e-12
    assert abs((q_indep / 2 * p ** 2) / p - 0.2) < 1e-12      # check: 0.4N x 0.25 = 0.1N of a crawl of 0.5N
    # Two readings, each simulated once with a fixed seed (N pages, duplicated pages in pairs).
    def ex198(N, q, p, together, seed=0):
        """q: fraction of pages that have a duplicate; p: fraction of the web each engine crawls.
        together=True: a crawl samples pairs as units (both copies or neither); False: URLs sampled independently."""
        rng = random.Random(seed)
        npairs = int(q * N / 2)
        twin = {}
        for i in range(npairs):
            twin[2 * i] = 2 * i + 1; twin[2 * i + 1] = 2 * i
        def crawl_set():
            if together:
                units = [(2 * i, 2 * i + 1) for i in range(npairs)] + [(u,) for u in range(2 * npairs, N)]
                return {u for unit in units if rng.random() < p for u in unit}
            return {u for u in range(N) if rng.random() < p}
        A, Bc = crawl_set(), crawl_set()
        B = set(Bc)
        for u in Bc:
            t = twin.get(u)
            if t is not None and t in Bc and u < t:          # both copies crawled: drop one at random
                B.discard(u if rng.random() < 0.5 else t)
        return len(A & B) / len(A), len(A & B) / len(B), len(B) / len(Bc)
    sims = {}
    for label, q, together in (("copies crawled together, 40% duplicated", 0.4, True),
                               ("URLs crawled independently, 80% duplicated", 0.8, False)):
        fa, fb, kept = ex198(400_000, q, 0.5, together)
        sims[together] = (round(fa, 3), round(fb, 3), round(kept, 3))
        print(f"  {label}: {fa:.3f} of A in B, {fb:.3f} of B in A, B keeps {kept:.3f} of its crawl")
        assert abs(fa - 0.40) < 0.005 and abs(fb - 0.50) < 0.005 and abs(kept - 0.8) < 0.005
    assert sims[True] == (0.399, 0.500, 0.800) and sims[False] == (0.401, 0.502, 0.800)

    # remaining table entries of the worked problems
    assert round(S(0.9, 10, 20), 3) == 0.726 and round(S(0.7, 10, 20), 3) == 0.008 and round(S(0.9, 25, 8), 4) == 1.0
    assert round(0.8 ** 8, 3) == 0.168 and round(0.832 ** 25, 3) == 0.010
