"""How many document pairs share a term, and what the inverted-index method costs, on Reuters-21578.

For the 10,788 documents of NLTK's Reuters-21578 (ApteMod) corpus, all splits:
  - the number of distinct pairs, N(N-1)/2;
  - the number of pairs that share at least one term (exact, by blocked sparse products);
  - the inverted-index work, sum over terms of df(df-1)/2 partial products;
with no stop-word removal, with a 33-word stop list (the one in ../cranfield/cranexp.py),
and additionally dropping terms that occur in more than 10% or 5% of documents.

No randomness. Needs nltk, numpy, scipy and the NLTK Reuters corpus (set NLTK_DATA_DIR).
"""
import collections
import os
import re

import numpy as np
import scipy.sparse as sp

if os.environ.get('NLTK_DATA_DIR'):
    import nltk
    nltk.data.path.insert(0, os.environ['NLTK_DATA_DIR'])
from nltk.corpus import reuters  # noqa: E402

STOP = set('a an and are as at be but by for if in into is it no not of on or such that the their '
           'then there these they this to was will with'.split())


def tokens(fid, stop):
    words = re.findall(r'[a-z]+', reuters.raw(fid).lower())
    return set(w for w in words if not (stop and w in STOP))


def analyse(sets, max_df_frac=None):
    N = len(sets)
    df = collections.Counter(t for s in sets for t in s)
    if max_df_frac is not None:
        keep = {t for t, n in df.items() if n <= max_df_frac * N}
        sets = [s & keep for s in sets]
        df = collections.Counter(t for s in sets for t in s)
    vocab = {t: i for i, t in enumerate(df)}
    rows, cols = [], []
    for i, s in enumerate(sets):
        for t in s:
            rows.append(i)
            cols.append(vocab[t])
    X = sp.csr_matrix((np.ones(len(rows), dtype=np.float32), (rows, cols)), shape=(N, len(vocab)))
    XT = X.T.tocsc()
    sharing = 0
    for start in range(0, N, 1000):
        block = (X[start:start + 1000] @ XT).toarray()
        for k in range(block.shape[0]):
            i = start + k
            sharing += int(np.count_nonzero(block[k, i + 1:]))
    work = sum(n * (n - 1) // 2 for n in df.values())
    return N, len(vocab), N * (N - 1) // 2, sharing, work, df.most_common(3)


def main():
    fids = reuters.fileids()
    for stop in (False, True):
        sets = [tokens(f, stop) for f in fids]
        for frac in (None, 0.10, 0.05):
            N, V, pairs, sharing, work, top = analyse(sets, frac)
            label = f"stop list {'on' if stop else 'off'}, max df {'none' if frac is None else f'{frac:.0%}'}"
            print(f'{label}: N={N} vocab={V} pairs={pairs:,} sharing={sharing:,} ({sharing / pairs:.1%}) '
                  f'inverted-index products={work:,} ({work / pairs:.2f} x pairs) commonest={top}')


if __name__ == '__main__':
    main()
