"""Time three implementations of all-pairs cosine similarity on chunks of Project Gutenberg texts.

For the timing table of Finding Similar Documents (/library/document-similarity).

Collections. Every text of NLTK's `gutenberg` corpus (18 public-domain books) is lowercased and cut into
maximal runs of letters; each book's word sequence is cut into consecutive, non-overlapping chunks of
CHUNK_WORDS words (the last partial chunk of a book is dropped). All chunks are shuffled once with SEED,
and the collection of size N is the first N chunks of that order, so the collections are nested. The
33-word stop list of reuters_pairs.py is then removed; stemming is not used.

Task, timed per run: from the term counts, weight every document once (one scheme per run, by default
tf-idf: tf x log10(N/df), with cosine normalization) and compute its length once, compare every pair,
and return the K most similar pairs. Three implementations:
  standard  a single-process Python loop over the upper triangle; documents are dicts of term weights;
            the keys of each pair are intersected, pairs with no shared term are skipped, the dot product
            over the shared terms is divided by the two stored lengths, and a min-heap keeps the top K;
  parallel  the same computation in tiles of BLOCK x BLOCK documents, sent with their weight vectors to
            a pool of worker processes (started inside the timed region); each worker returns every pair
            with nonzero similarity and the parent keeps the top K with a heap;
  sparse    the weighted collection as a float32 CSR matrix; scikit-learn's cosine_similarity with
            dense_output=False computes every pairwise cosine at once, and the top K of the upper
            triangle are selected with numpy.argpartition, block of rows by block of rows.
The three must return the same K scores (to 1e-5); the script asserts it on every run.

Repeats: each size is run REPEATS_SMALL times (sizes up to 5,000) or REPEATS_LARGE times (larger sizes),
rotating the order of the three implementations between repeats; reported are every time, the median and
the range. The output records the machine (CPU model, physical and logical cores, worker count), the
versions of Python, NLTK, NumPy, SciPy and scikit-learn, and the settings.

Defaults: 5 repeats at every size, tf-idf only. Writes JSON only to the path given on the command line.
Full run (default settings; about 1.5 to 2 hours on an 8-core, 16-thread desktop, extrapolated
from single runs at 1,000 to 3,000 documents, where the loop cost 1.4 to 1.8 microseconds a pair):
    python all_pairs_timing.py OUT.json
Validation run:
    python all_pairs_timing.py OUT.json --sizes 1000,2000,3000 --repeats-small 1
Needs nltk (with the gutenberg corpus; set NLTK_DATA or NLTK_DATA_DIR), numpy, scipy, scikit-learn.
The tracked record data/all_pairs_timing.json is a hand-made copy of the full run of 20 December 2026; this script
never writes it unless given that path. check_all_pairs_timing.py checks the page's numbers against it.
"""
import argparse
import collections
import datetime
import heapq
import json
import math
import multiprocessing as mp
import os
import platform
import random
import re
import statistics
import subprocess
import sys
import time

import numpy as np
import scipy
import scipy.sparse as sp
import sklearn
from sklearn.metrics.pairwise import cosine_similarity

if os.environ.get('NLTK_DATA_DIR'):
    import nltk
    nltk.data.path.insert(0, os.environ['NLTK_DATA_DIR'])
import nltk  # noqa: E402
from nltk.corpus import gutenberg  # noqa: E402

STOP = set('a an and are as at be but by for if in into is it no not of on or such that the their '
           'then there these they this to was will with'.split())          # as in reuters_pairs.py
assert len(STOP) == 33

SIZES = [1000, 2000, 3000, 4000, 5000, 15000, 30000]
SCHEMES = ('tf', 'tf-idf', 'wf-idf')


# ---------------------------------------------------------------------------------------- collections

def chunks(chunk_words, seed):
    out = []
    for fid in gutenberg.fileids():
        words = re.findall(r'[a-z]+', gutenberg.raw(fid).lower())
        out.extend(words[i:i + chunk_words] for i in range(0, len(words) - chunk_words + 1, chunk_words))
    random.Random(seed).shuffle(out)
    return out


def counts(chunk_list):
    return [collections.Counter(w for w in c if w not in STOP) for c in chunk_list]


# ---------------------------------------------------------------------------------------- weighting

def weigh(docs, scheme):
    """Weighted vectors (dicts) and their Euclidean lengths, computed once."""
    n = len(docs)
    df = collections.Counter(t for d in docs for t in d)
    idf = {t: math.log10(n / x) for t, x in df.items()}
    vecs, lens = [], []
    for d in docs:
        if scheme == 'tf':
            v = {t: float(c) for t, c in d.items()}
        elif scheme == 'tf-idf':
            v = {t: c * idf[t] for t, c in d.items()}
        else:
            v = {t: (1 + math.log10(c)) * idf[t] for t, c in d.items()}
        v = {t: x for t, x in v.items() if x > 0}       # a term in every document has IDF 0
        vecs.append(v)
        lens.append(math.sqrt(sum(x * x for x in v.values())) or 1.0)
    return vecs, lens


# ---------------------------------------------------------------------------------------- standard

def push(heap, k, item):
    if len(heap) < k:
        heapq.heappush(heap, item)
    elif item > heap[0]:
        heapq.heappushpop(heap, item)


def run_standard(docs, scheme, k):
    vecs, lens = weigh(docs, scheme)
    heap = []
    n = len(vecs)
    for i in range(n):
        a, la = vecs[i], lens[i]
        ka = a.keys()
        for j in range(i + 1, n):
            b = vecs[j]
            shared = ka & b.keys()
            if not shared:
                continue
            s = sum(a[t] * b[t] for t in shared) / (la * lens[j])
            push(heap, k, (s, i, j))
    return sorted(heap, reverse=True)


# ---------------------------------------------------------------------------------------- parallel

def tile(task):
    (i0, va, la), (j0, vb, lb), same = task
    out = []
    for x, a in enumerate(va):
        ka = a.keys()
        start = x + 1 if same else 0
        for y in range(start, len(vb)):
            b = vb[y]
            shared = ka & b.keys()
            if not shared:
                continue
            s = sum(a[t] * b[t] for t in shared) / (la[x] * lb[y])
            if s > 0:
                out.append((s, i0 + x, j0 + y))
    return out


def run_parallel(docs, scheme, k, workers, block):
    with mp.get_context('spawn').Pool(workers) as pool:
        vecs, lens = weigh(docs, scheme)
        n = len(vecs)
        blocks = [(s, vecs[s:s + block], lens[s:s + block]) for s in range(0, n, block)]
        tasks = ((blocks[p], blocks[q], p == q) for p in range(len(blocks)) for q in range(p, len(blocks)))
        heap = []
        for pairs in pool.imap_unordered(tile, tasks):
            for item in pairs:
                push(heap, k, item)
    return sorted(heap, reverse=True)


# ---------------------------------------------------------------------------------------- sparse

def run_sparse(docs, scheme, k, rows=1000):
    vecs, _ = weigh(docs, scheme)
    vocab = {}
    indptr, indices, data = [0], [], []
    for v in vecs:
        for t, x in v.items():
            indices.append(vocab.setdefault(t, len(vocab)))
            data.append(x)
        indptr.append(len(indices))
    X = sp.csr_matrix((np.asarray(data, dtype=np.float32), np.asarray(indices), np.asarray(indptr)),
                      shape=(len(vecs), len(vocab)))
    S = cosine_similarity(X, dense_output=False).tocsr()
    best_s = np.empty(0, dtype=np.float64)
    best_i = np.empty(0, dtype=np.int64)
    best_j = np.empty(0, dtype=np.int64)
    upper = 0
    for r0 in range(0, S.shape[0], rows):
        B = S[r0:r0 + rows]
        r = np.repeat(np.arange(r0, r0 + B.shape[0]), np.diff(B.indptr))
        keep = B.indices > r
        s, i, j = B.data[keep].astype(np.float64), r[keep], B.indices[keep]
        keep = s > 0
        s, i, j = s[keep], i[keep], j[keep]
        upper += len(s)
        s, i, j = np.concatenate([best_s, s]), np.concatenate([best_i, i]), np.concatenate([best_j, j])
        if len(s) > k:
            top = np.argpartition(s, -k)[-k:]
            s, i, j = s[top], i[top], j[top]
        best_s, best_i, best_j = s, i, j
    order = np.argsort(-best_s)
    return [(float(best_s[x]), int(best_i[x]), int(best_j[x])) for x in order], upper


# ---------------------------------------------------------------------------------------- machine

def machine(workers):
    info = {'platform': platform.platform(), 'logical_cores': os.cpu_count(), 'workers': workers,
            'cpu': platform.processor() or None, 'physical_cores': None}
    try:
        if sys.platform == 'win32':
            out = subprocess.run(['powershell', '-NoProfile', '-Command',
                                  'Get-CimInstance Win32_Processor | ForEach-Object { $_.Name + "|" + '
                                  '$_.NumberOfCores + "|" + $_.NumberOfLogicalProcessors }'],
                                 capture_output=True, text=True, timeout=60).stdout.strip().splitlines()
            rows = [line.split('|') for line in out if line.count('|') == 2]
            if rows:
                info['cpu'] = rows[0][0].strip()
                info['physical_cores'] = sum(int(r[1]) for r in rows)
        elif os.path.exists('/proc/cpuinfo'):
            text = open('/proc/cpuinfo').read()
            m = re.search(r'model name\s*:\s*(.+)', text)
            info['cpu'] = m.group(1).strip() if m else info['cpu']
            cores = set(re.findall(r'physical id\s*:\s*(\d+).*?core id\s*:\s*(\d+)', text, re.S))
            info['physical_cores'] = len(cores) or None
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return info


def versions():
    return {'python': platform.python_version(), 'nltk': nltk.__version__, 'numpy': np.__version__,
            'scipy': scipy.__version__, 'scikit-learn': sklearn.__version__}


# ---------------------------------------------------------------------------------------- main

def slope(sizes, times):
    return float(np.polyfit(np.log(sizes), np.log(times), 1)[0])


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('out', help='JSON file to write (give a path outside tracked files)')
    ap.add_argument('--sizes', default=','.join(map(str, SIZES)))
    ap.add_argument('--repeats-small', type=int, default=5, help='repeats for sizes up to 5,000')
    ap.add_argument('--repeats-large', type=int, default=5, help='repeats for sizes above 5,000')
    ap.add_argument('--scheme', default='tf-idf', choices=SCHEMES)
    ap.add_argument('--k', type=int, default=10)
    ap.add_argument('--workers', type=int, default=os.cpu_count())
    ap.add_argument('--block', type=int, default=500, help='documents per tile side (parallel)')
    ap.add_argument('--chunk-words', type=int, default=50)
    ap.add_argument('--seed', type=int, default=790)
    args = ap.parse_args()
    sizes = [int(x) for x in args.sizes.split(',')]

    pool_of_chunks = chunks(args.chunk_words, args.seed)
    assert max(sizes) <= len(pool_of_chunks), f'only {len(pool_of_chunks)} chunks'
    result = {
        'script': 'tools/experiments/vsm/all_pairs_timing.py',
        'started': datetime.datetime.now().astimezone().isoformat(timespec='seconds'),
        'machine': machine(args.workers), 'versions': versions(),
        'settings': {'sizes': sizes, 'repeats_small': args.repeats_small, 'repeats_large': args.repeats_large,
                     'scheme': args.scheme, 'k': args.k, 'block': args.block, 'chunk_words': args.chunk_words,
                     'seed': args.seed, 'chunks_available': len(pool_of_chunks),
                     'corpus': 'nltk gutenberg, all %d texts' % len(gutenberg.fileids()),
                     'stop_words': len(STOP)},
        'sizes': {},
    }
    print(json.dumps({k: result[k] for k in ('machine', 'versions', 'settings')}, indent=1), flush=True)
    methods = ['standard', 'parallel', 'sparse']

    for n in sizes:
        docs = counts(pool_of_chunks[:n])
        reps = args.repeats_small if n <= 5000 else args.repeats_large
        times = {m: [] for m in methods}
        upper = None
        for r in range(reps):
            order = methods[r % 3:] + methods[:r % 3]
            tops = {}
            for m in order:
                t0 = time.perf_counter()
                if m == 'standard':
                    tops[m] = run_standard(docs, args.scheme, args.k)
                elif m == 'parallel':
                    tops[m] = run_parallel(docs, args.scheme, args.k, args.workers, args.block)
                else:
                    tops[m], upper = run_sparse(docs, args.scheme, args.k)
                times[m].append(time.perf_counter() - t0)
                print(f'  N={n} repeat {r + 1}/{reps} {m}: {times[m][-1]:.2f} s', flush=True)
            ref = [s for s, _, _ in tops['standard']]
            for m in ('parallel', 'sparse'):
                got = [s for s, _, _ in tops[m]]
                assert len(got) == len(ref) and all(abs(a - b) < 1e-5 for a, b in zip(ref, got)), (n, m)
        pairs = n * (n - 1) // 2
        result['sizes'][str(n)] = {
            'documents': n, 'pairs': pairs, 'pairs_sharing_a_term': upper,
            'share_of_pairs_sharing_a_term': upper / pairs,
            'vocabulary': len({t for d in docs for t in d}),
            'top_k': [{'score': s, 'docs': [i, j]} for s, i, j in tops['standard']],
            'seconds': {m: {'runs': times[m], 'median': statistics.median(times[m]),
                            'min': min(times[m]), 'max': max(times[m])} for m in methods},
        }
        print(f'N={n}: ' + ', '.join(f'{m} median {statistics.median(times[m]):.2f} s' for m in methods)
              + f'; {upper / pairs:.1%} of pairs share a term', flush=True)

    med = {m: [result['sizes'][str(n)]['seconds'][m]['median'] for n in sizes] for m in methods}
    summary = {}
    if len(sizes) >= 3:
        summary['loglog_slope_largest_three'] = {m: slope(sizes[-3:], med[m][-3:]) for m in methods}
    summary['standard_over_sparse_at_largest'] = med['standard'][-1] / med['sparse'][-1]
    summary['parallel_over_sparse_at_largest'] = med['parallel'][-1] / med['sparse'][-1]
    summary['standard_over_parallel_at_largest'] = med['standard'][-1] / med['parallel'][-1]
    summary['parallel_over_standard_at_smallest'] = med['parallel'][0] / med['standard'][0]
    summary['standard_growth_smallest_to_largest'] = med['standard'][-1] / med['standard'][0]
    pair_counts = [n * (n - 1) // 2 for n in sizes]
    summary['pairs_growth_smallest_to_largest'] = pair_counts[-1] / pair_counts[0]
    cross = [(a, b) for a, b, sa, sb, pa, pb in zip(sizes, sizes[1:], med['standard'], med['standard'][1:],
                                                     med['parallel'], med['parallel'][1:])
             if pa > sa and pb <= sb]
    summary['parallel_overtakes_standard_between'] = cross[0] if cross else None
    result['summary'] = summary
    result['finished'] = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=1)
    print(json.dumps(summary, indent=1))

    # Qualitative claims of the page, checked on the medians.
    for x, n in enumerate(sizes):
        assert med['sparse'][x] < min(med['standard'][x], med['parallel'][x]), f'sparse not fastest at {n}'
    if sizes[0] <= 1000:
        assert med['parallel'][0] > med['standard'][0], 'parallel not slower than the loop at the smallest size'
    if sizes[-1] >= 15000:
        assert med['parallel'][-1] < med['standard'][-1], 'parallel not faster than the loop at the largest size'
        assert cross, 'no single crossover between the loop and the parallel version'
        assert summary['loglog_slope_largest_three']['standard'] > 1.8, 'loop not in the quadratic regime'
    print(f'wrote {args.out}')


if __name__ == '__main__':
    main()
