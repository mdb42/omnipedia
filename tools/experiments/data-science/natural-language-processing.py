"""Numbers for the Library article natural-language-processing.

1. Bag of words: cosine similarity of raw term-count vectors for three short sentences written
   for the example (lowercased, split on non-letters, no stop-word removal).
2. Count-based word vectors from the Brown corpus (Francis and Kucera, 1964/1979; the NLTK
   distribution, nltk_data corpora/brown.zip, downloaded once to the system temporary directory
   and checked by SHA-256). Tokens are the corpus's words lowercased, keeping those made only of
   letters. Vocabulary: the 10,000 most frequent. Co-occurrence counts within a symmetric window
   of two words on each side, within sentences. Positive pointwise mutual information (PPMI),
   PPMI(w, c) = max(0, log2 [ p(w, c) / (p(w) p(c)) ]), then a rank-100 truncated SVD
   (scikit-learn TruncatedSVD with the exact ARPACK solver, random_state 0; the default
   randomized solver is not converged for 100 components of this matrix and gives different neighbours); a word's vector is its row of U S,
   normalized to unit length. Reports the five nearest neighbours by cosine of a few words, the
   cosine of some pairs, and where "queen" ranks for the offset king - man + woman.
Writes data/natural-language-processing.json.

Run: python tools/experiments/data-science/natural-language-processing.py   (about a minute)
"""
import hashlib
import re
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import sparse
from sklearn.decomposition import TruncatedSVD

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dsdata import jsonable, save  # noqa: E402

OUT = {}

# ---------------------------------------------------------------- 1. bag of words
S = ['The film was wonderful.', 'The film was terrible.', 'A movie that is great.']


def bow(s):
    return Counter(re.findall(r'[a-z]+', s.lower()))


def cos(a, b):
    keys = set(a) | set(b)
    va = np.array([a.get(k, 0) for k in keys], float)
    vb = np.array([b.get(k, 0) for k in keys], float)
    return float(va @ vb / np.linalg.norm(va) / np.linalg.norm(vb))


bows = [bow(s) for s in S]
pairs = {'1-2': cos(bows[0], bows[1]), '1-3': cos(bows[0], bows[2]), '2-3': cos(bows[1], bows[2])}
print('sentences', S)
print('bag-of-words cosines', {k: round(v, 3) for k, v in pairs.items()})
OUT['bow'] = dict(sentences=S, cosines=pairs)

# ---------------------------------------------------------------- 2. Brown corpus
URL = 'https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/brown.zip'
SHA = '9b275f9b3b95d7bd66ccfb7cd259f445a13bbe5d1f4107aba09fd3e8364bafa6'
path = Path(tempfile.gettempdir()) / 'nltk-brown.zip'
if not path.exists():
    urllib.request.urlretrieve(URL, path)
got = hashlib.sha256(path.read_bytes()).hexdigest()
if got != SHA:
    raise RuntimeError(f'brown.zip SHA-256 {got} does not match {SHA}')

sents = []
n_raw = 0
n_lines = 0
with zipfile.ZipFile(path) as z:
    names = sorted(n for n in z.namelist() if re.fullmatch(r'brown/c[a-r]\d\d', n))
    for name in names:
        text = z.read(name).decode('latin-1')
        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            toks = [t.rsplit('/', 1)[0] for t in line.split()]
            n_raw += len(toks)
            words = [t.lower() for t in toks if re.fullmatch(r'[A-Za-z]+', t)]
            n_lines += 1
            if words:
                sents.append(words)
n_words = sum(len(s) for s in sents)
print(f'\nBrown: {len(names)} files, {n_raw:,} tokens, {n_lines:,} sentences ({len(sents):,} with an alphabetic word), {n_words:,} alphabetic words')
freq = Counter(w for s in sents for w in s)
V = [w for w, _ in freq.most_common(10000)]
idx = {w: i for i, w in enumerate(V)}
print('distinct alphabetic words', len(freq), 'vocabulary', len(V), 'least frequent kept', V[-1], freq[V[-1]])

rows, cols = [], []
for s in sents:
    ids = [idx.get(w, -1) for w in s]
    for i, a in enumerate(ids):
        if a < 0:
            continue
        for j in range(max(0, i - 2), min(len(ids), i + 3)):
            if j != i and ids[j] >= 0:
                rows.append(a)
                cols.append(ids[j])
M = sparse.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(V), len(V))).tocsr()
M.sum_duplicates()
total = M.sum()
pw = np.asarray(M.sum(1)).ravel() / total
pc = np.asarray(M.sum(0)).ravel() / total
Mc = M.tocoo()
pmi = np.log2((Mc.data / total) / (pw[Mc.row] * pc[Mc.col]))
keep = pmi > 0
PPMI = sparse.csr_matrix((pmi[keep], (Mc.row[keep], Mc.col[keep])), shape=M.shape)
print('co-occurrence pairs (nonzero cells)', M.nnz, 'positive PPMI cells', PPMI.nnz,
      f'density {PPMI.nnz / len(V) ** 2:.4f}')
svd = TruncatedSVD(n_components=100, algorithm='arpack', random_state=0)
U = svd.fit_transform(PPMI)
E = U / np.linalg.norm(U, axis=1, keepdims=True)


def neighbours(w, k=5):
    sims = E @ E[idx[w]]
    order = np.argsort(-sims)
    return [(V[i], float(sims[i])) for i in order if V[i] != w][:k]


WORDS = ['monday', 'water', 'church', 'money', 'boy', 'red', 'walked', 'king']
nn = {}
for w in WORDS:
    nn[w] = neighbours(w)
    print(f'{w:8s} (count {freq[w]:>5}):', ', '.join(f'{x} {s:.2f}' for x, s in nn[w]))
PAIRS = [('monday', 'tuesday'), ('monday', 'water'), ('boy', 'girl'), ('good', 'bad'), ('film', 'movie'), ('wonderful', 'terrible')]
pc_ = {f'{a}-{b}': float(E[idx[a]] @ E[idx[b]]) for a, b in PAIRS if a in idx and b in idx}
print('pair cosines', {k: round(v, 2) for k, v in pc_.items()}, 'counts film/movie', freq['film'], freq['movie'])
target = E[idx['king']] - E[idx['man']] + E[idx['woman']]
sims = E @ (target / np.linalg.norm(target))
order = [V[i] for i in np.argsort(-sims) if V[i] not in ('king', 'man', 'woman')]
rank = order.index('queen') + 1 if 'queen' in order else None
print('king - man + woman: top 5', order[:5], 'rank of queen', rank, 'count queen', freq['queen'], 'king', freq['king'])
OUT['brown'] = dict(files=len(names), tokens=n_raw, sentences=n_lines, sentences_with_words=len(sents), alpha_words=n_words,
                    distinct=len(freq), vocab=len(V), nonzero=M.nnz, ppmi_nonzero=PPMI.nnz,
                    neighbours=nn, pair_cosines=pc_, analogy_top5=order[:5], queen_rank=rank,
                    counts={w: freq[w] for w in WORDS + ['queen', 'film', 'movie', 'the']},
                    explained_variance_ratio_sum=float(svd.explained_variance_ratio_.sum()))
save('natural-language-processing', jsonable(OUT))
