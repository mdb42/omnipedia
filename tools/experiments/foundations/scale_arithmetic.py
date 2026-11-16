"""Back-of-the-envelope arithmetic for /wiki/search-at-scale.

1. Index size for N documents, using the RCV1 figures from /wiki/index-compression
   (Manning, Raghavan, and Schutze, 2008, ch. 5): 800,000 documents, about 100
   million docID postings (so about 125 distinct terms per document), 400 MB as
   32-bit integers, about 116 MB with variable byte codes and 101 MB with gamma
   codes on the gaps. Bits per posting carry over to a larger collection of
   similar documents, because each term's document frequency grows with N and the
   average gap N/df stays the same.
2. Shards and replicas for illustrative hardware and traffic assumptions.
3. Bytes moved per query under document and term partitioning.
4. Fan-out: P(at least one of S shards slow) = 1 - (1 - p)^S, the model behind the
   figure in Dean and Barroso (2013, p. 76), and the same with hedging under the
   idealization that a hedged shard is slow only if both replicas are (p^2).

Run: python tools/experiments/foundations/scale_arithmetic.py
"""
import math

RCV1_DOCS = 800_000
RCV1_POSTINGS = 100_000_000
BYTES = {'32-bit integers': 400e6, 'variable byte on gaps': 116e6, 'gamma on gaps': 101e6}


def bits_per_posting():
    return {k: v * 8 / RCV1_POSTINGS for k, v in BYTES.items()}


def index_sizes(n_docs):
    postings = n_docs * RCV1_POSTINGS / RCV1_DOCS
    return postings, {k: postings * b / 8 for k, b in bits_per_posting().items()}


def p_slow(p, s):
    return 1 - (1 - p) ** s


if __name__ == '__main__':
    print('distinct terms per RCV1 document:', RCV1_POSTINGS / RCV1_DOCS)
    for k, b in bits_per_posting().items():
        print(f'  {k}: {b:.2f} bits per posting')

    N = 1_000_000_000
    postings, sizes = index_sizes(N)
    print(f'\nN = {N:,}: postings {postings:.3g}')
    for k, v in sizes.items():
        print(f'  {k}: {v / 1e9:.0f} GB')
    vb = sizes['variable byte on gaps']
    print(f'  with positions, 2 to 4 times the docID index (MRS 2.4.2): {2 * vb / 1e9:.0f} to {4 * vb / 1e9:.0f} GB')

    # shards: illustrative 64 GB of each machine's memory given to the index
    mem = 64e9
    for label, size in (('docIDs only, VB', vb), ('positional, VB, x4', 4 * vb)):
        print(f'  shards for {label} at 64 GB per machine: {math.ceil(size / mem)}')
    # replicas: illustrative 10,000 queries/s at peak, 250 queries/s per replica of the shard set
    peak, per = 10_000, 250
    reps = math.ceil(peak / per)
    print(f'  replicas for {peak} q/s at {per} q/s each: {reps} (+1 spare -> {reps + 1})')
    s_doc = math.ceil(4 * vb / mem)
    print(f'  machines for {s_doc} shards x {reps + 1} replicas: {s_doc * (reps + 1)}')

    # bytes moved for a two-term query
    print('\nbytes moved for a two-term query (terms in 1% and 0.1% of documents)')
    bpp = bits_per_posting()['variable byte on gaps'] / 8
    for df in (0.01 * N, 0.001 * N):
        print(f'  postings list of {df:,.0f} docIDs at VB size: {df * bpp / 1e6:.1f} MB')
    k, entry = 10, 12  # 8-byte docID + 4-byte score
    for s in (10, 40, 1000):
        print(f'  document partitioning, {s} shards return top {k}: {s * k * entry / 1e3:.1f} kB')

    print('\nP(at least one of S shards slow)')
    for p in (1e-2, 1e-3, 1e-4):
        row = ', '.join(f'S={s}: {p_slow(p, s):.3f}' for s in (1, 10, 100, 1000, 2000))
        print(f'  p={p:g}: {row}')
    print('  check against Dean and Barroso: p=1/100, S=100 ->', round(p_slow(0.01, 100), 2),
          '; p=1/10000, S=2000 ->', round(p_slow(1e-4, 2000), 2))
    for s in (100, 1000):
        print(f'  hedged (p^2), p=0.01, S={s}: {p_slow(1e-4, s):.3f}')
    # how many shards before half of all queries are slow
    for p in (1e-2, 1e-3, 1e-4):
        print(f'  S at which half of queries are slow, p={p:g}: {math.log(0.5) / math.log(1 - p):.0f}')

    print('\n== Reference pass (Nov 2026)')

    # Variable byte size of ONE postings list (not the collection average): a gap below 128 takes one
    # byte, a gap below 16,384 two. For a term in a fraction q of the documents, scattered at random,
    # gaps are geometric: P(gap >= g) = (1 - q)^(g - 1).
    def vb_bytes_per_posting(q):
        return 1 + (1 - q) ** 127 + (1 - q) ** 16383 + (1 - q) ** (2 ** 21 - 1)

    def vb_len(g):
        n = 1
        while g >= 128:
            g >>= 7
            n += 1
        return n
    assert [vb_len(g) for g in (1, 127, 128, 16383, 16384)] == [1, 1, 2, 2, 3]
    # exact expectation by summing the geometric distribution, as a check on the closed form
    for q in (0.01, 0.001, 0.05):
        exact = sum(vb_len(g) * q * (1 - q) ** (g - 1) for g in range(1, 400000))
        assert abs(exact - vb_bytes_per_posting(q)) < 1e-6, (q, exact)
    b1, b2 = vb_bytes_per_posting(0.01), vb_bytes_per_posting(0.001)
    l1, l2 = 0.01 * N * b1, 0.001 * N * b2
    print(f'  second-byte share: q=1%: {b1 - 1:.3f}, q=0.1%: {b2 - 1:.3f}')
    print(f'  lists: {l1 / 1e6:.1f} MB and {l2 / 1e6:.1f} MB; evenly spaced: {0.01 * N * 1 / 1e6:.0f} MB and {0.001 * N * 2 / 1e6:.0f} MB')
    assert round(b1 - 1, 2) == 0.28 and round(b2 - 1, 2) == 0.88
    assert round(l1 / 1e6, 1) == 12.8 and round(l2 / 1e6, 1) == 1.9
    moved_doc = 10 * 10 * 12
    assert moved_doc == 1200 and round(l2 / moved_doc) == 1567 and l2 / moved_doc > 1000
    print(f'  shorter list / bytes returned by 10 shards: {l2 / moved_doc:,.0f}')

    # tail latency: the half-point exactly and by the approximation ln 2 / p
    for p_, want, approx in ((1e-2, 68.97, 69.3), (1e-3, 692.80, 693.1), (1e-4, 6931.13, 6931.5)):
        exact = math.log(2) / -math.log(1 - p_)
        assert round(exact, 2) == want and round(math.log(2) / p_, 1) == approx, (exact, math.log(2) / p_)
        assert p_slow(p_, math.ceil(exact)) > 0.5 > p_slow(p_, math.floor(exact))
    assert round(math.log(2), 4) == 0.6931
    # Sp - (Sp)^2 / 2 <= 1 - (1 - p)^S <= Sp
    for p_, s_ in ((0.01, 10), (0.001, 100), (0.0001, 2000), (0.01, 100)):
        x = s_ * p_
        assert x - x * x / 2 <= p_slow(p_, s_) <= x
    assert round(p_slow(0.01, 10), 4) == 0.0956 and round(0.1 - 0.1 ** 2 / 2, 3) == 0.095
    # Bonferroni: 1 - (1 - p)^S >= S p - C(S, 2) p^2 >= S p - (S p)^2 / 2, on a grid including S = 3, p = 1/2
    for s_ in (1, 2, 3, 5, 10, 100, 2000):
        for p_ in (0.5, 0.25, 0.1, 0.01, 0.001, 0.0001):
            pairs = math.comb(s_, 2) * p_ ** 2
            assert s_ * p_ - (s_ * p_) ** 2 / 2 <= s_ * p_ - pairs + 1e-12
            assert s_ * p_ - pairs <= p_slow(p_, s_) + 1e-12 and p_slow(p_, s_) <= s_ * p_ + 1e-12
    # the step it replaces is false: S p - P(at least two slow) can exceed P(at least one slow)
    p_two = 1 - 0.5 ** 3 - 3 * 0.5 ** 3
    assert p_slow(0.5, 3) == 0.875 and 3 * 0.5 - p_two == 1.0 and 3 * 0.5 - math.comb(3, 2) * 0.25 == 0.75
    # K - C(K, 2) <= 1 for K >= 1 and = 0 for K = 0
    assert all(k - math.comb(k, 2) <= (1 if k else 0) for k in range(0, 50))

    # Worked problem 1: ten billion documents
    N2 = 10_000_000_000
    postings2, sizes2 = index_sizes(N2)
    vb2 = sizes2['variable byte on gaps']
    shards2 = math.ceil(4 * vb2 / 64e9)
    reps2 = math.ceil(20_000 / 250) + 1
    print(f'  P1: postings {postings2:.3g}, VB {vb2 / 1e9:.0f} GB, positional x4 {4 * vb2 / 1e9:.0f} GB, '
          f'{4 * vb2 / 64e9:.1f} -> {shards2} shards, {reps2} replicas, {shards2 * reps2} machines')
    assert postings2 == 1.25e12 and round(vb2 / 1e9) == 1450 and round(4 * vb2 / 1e9) == 5800
    assert round(4 * vb2 / 64e9, 1) == 90.6 and shards2 == 91 and reps2 == 81 and shards2 * reps2 == 7371

    # Worked problem 2: spare replicas
    cap = lambda r: r * per
    assert reps + 1 == 41 and cap(41) == 10250 and cap(41 - 1) == peak and cap(41 - 2) == 9750 == peak - 250
    need2 = min(r for r in range(1, 100) if cap(r - 2) >= peak)
    assert round(peak / cap(41), 3) == 0.976 and need2 == 42 and s_doc * need2 == 420

    # Worked problem 3: one list for a term in 5 percent of the documents
    b5 = vb_bytes_per_posting(0.05)
    print(f'  P3: q=5%: second-byte share {b5 - 1:.5f}, list {0.05 * N * b5 / 1e6:.2f} MB; at 9.28 bits {0.05 * N * 9.28 / 8 / 1e6:.0f} MB')
    assert round(b5 - 1, 4) == 0.0015 and round(0.05 * N * b5 / 1e6, 1) == 50.1 and round(0.05 * N * 9.28 / 8 / 1e6) == 58

    # Worked problem 4: local idf error log10(df / (S df_s))
    err = lambda df, S, dfs: math.log10(df / (S * dfs))
    assert round(err(1, 8, 1), 2) == -0.90 and round(err(2, 8, 1), 2) == -0.60
    assert round(err(4, 8, 1), 3) == -0.301 and round(err(4, 8, 4), 3) == -0.903 and round(err(4, 8, 2), 3) == -0.602
    assert err(800, 8, 100) == 0 and round(err(800, 8, 110), 3) == -0.041 and round(err(800, 8, 90), 3) == 0.046
    Nr = 10788
    assert abs((math.log10((Nr / 8) / 1) - math.log10(Nr / 4)) - err(4, 8, 1)) < 1e-12
    # two stories on different shards among 8, by enumeration of the 64 equally likely placements
    assert sum(1 for i in range(8) for j in range(8) if i != j) / 64 == 0.875
    print('  P4: errors', round(err(4, 8, 1), 3), round(err(4, 8, 2), 3), round(err(4, 8, 4), 3), round(err(800, 8, 110), 3), round(err(800, 8, 90), 3))

    # Worked problem 5: fan-out
    assert round(p_slow(0.01, 10), 3) == 0.096 and round(p_slow(0.01, 91), 3) == 0.599
    assert round(p_slow(1e-4, 91), 4) == 0.0091
    s10 = math.log(0.9) / math.log(0.99)
    assert round(s10, 2) == 10.48 and round(p_slow(0.01, 11), 4) == 0.1047
    print(f'  P5: 10 shards {p_slow(0.01, 10):.4f}, 91 shards {p_slow(0.01, 91):.4f}, hedged 91 {p_slow(1e-4, 91):.4f}, 10% at S = {s10:.2f}')
