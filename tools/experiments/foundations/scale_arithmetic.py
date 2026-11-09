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
