"""Brown corpus word-context pairs, PMI matrices and a NumPy skip-gram trainer.

Shared by word-embeddings.py and similarity-measures-for-embeddings.py (library unit Text
Embeddings and Dense Retrieval). Needs NumPy and SciPy only.

Corpus. The Brown corpus (Francis and Kucera, 1964/1979) as distributed with NLTK
(nltk_data, corpora/brown.zip), read exactly as tools/experiments/data-science/
natural-language-processing.py reads it: the zip is cached in the system temporary directory
(nltk-brown.zip) and checked by SHA-256; a copy in $NLTK_DATA/corpora/brown.zip is used if it
is there and has the same hash. Tokens are the corpus's words lowercased, keeping those made
only of letters; sentences are the corpus's lines. Vocabulary: the 10,000 most frequent words.

Pairs. The raw collection holds every ordered pair (word, context) of vocabulary words at most
WINDOW = 2 positions apart in the same sentence (words outside the vocabulary are skipped, not
removed, so they still take up a position). Frequent words are then subsampled as in Mikolov
et al. (2013b, eq. 5): a token of a word with relative frequency f survives with probability
p = min(1, sqrt(T / f)), T = 1e-4, and a pair survives when both of its tokens do, so with
probability p(w) p(c). The collection D used everywhere is the expected result of that
thinning: #(w, c) = (raw count) p(w) p(c), with #(w), #(c) its row and column sums and |D| its
total (class Counts; Corpus.raw holds the unthinned counts). The matrix is symmetric, so #(w)
as a word equals #(w) as a context. Counts.sub(n) restricts a collection to the n most
frequent words, as words and as contexts.

Training. train_sgns() maximizes the skip-gram negative-sampling objective on such a
collection with sampled negatives, one epoch per step, by dense matrix arithmetic; see its
docstring for how that differs from word2vec's update after every pair.

Word-similarity data (small files, cached in the system temporary directory, SHA-256 checked):
WordSim-353 (Finkelstein et al., 2002), combined.tab from wordsim353.zip at
gabrilovich.com/resources/data/wordsim353/, and SimLex-999 (Hill, Reichart and Korhonen,
2015), SimLex-999.txt from fh295.github.io/SimLex-999.zip.
"""
import hashlib
import io
import math
import os
import re
import tempfile
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import sparse

WINDOW = 2
VOCAB = 10000
SUBSAMPLE_T = 1e-4
BROWN_URL = 'https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/brown.zip'
BROWN_SHA = '9b275f9b3b95d7bd66ccfb7cd259f445a13bbe5d1f4107aba09fd3e8364bafa6'
WS353_URL = 'https://gabrilovich.com/resources/data/wordsim353/wordsim353.zip'
WS353_SHA = '4f12a5fe9650184662306f8ae72c7e6bb44c2627e0275e9f9c6eb067e3441a22'
SIMLEX_URL = 'https://fh295.github.io/SimLex-999.zip'
SIMLEX_SHA = '30f40eb18f41b08b65dfbc328f473e8b69ba444b1c9d053c1adde2324fc76315'
TMP = Path(tempfile.gettempdir())


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _cached(name, url, sha, also=()):
    """Path of a pinned file: a local copy with the right hash, else downloaded to the temp dir."""
    for p in list(also) + [TMP / name]:
        p = Path(p)
        if p.exists() and _sha(p) == sha:
            return p
    path = TMP / name
    req = urllib.request.Request(url, headers={'User-Agent': 'python-urllib'})
    with urllib.request.urlopen(req, timeout=120) as r:
        path.write_bytes(r.read())
    got = _sha(path)
    if got != sha:
        raise RuntimeError(f'{name}: SHA-256 {got} does not match {sha}')
    return path


def brown_sentences():
    """The corpus as a list of sentences, each a list of lowercased alphabetic words."""
    also = []
    if os.environ.get('NLTK_DATA'):
        also.append(Path(os.environ['NLTK_DATA']) / 'corpora' / 'brown.zip')
    path = _cached('nltk-brown.zip', BROWN_URL, BROWN_SHA, also)
    sents = []
    with zipfile.ZipFile(path) as z:
        names = sorted(n for n in z.namelist() if re.fullmatch(r'brown/c[a-r]\d\d', n))
        for name in names:
            for line in z.read(name).decode('latin-1').splitlines():
                line = line.strip()
                if not line:
                    continue
                toks = [t.rsplit('/', 1)[0] for t in line.split()]
                words = [t.lower() for t in toks if re.fullmatch(r'[A-Za-z]+', t)]
                if words:
                    sents.append(words)
    return sents


class Counts:
    """A weighted collection of pairs: sparse #(w, c), row sums #(w), column sums #(c), total |D|."""

    def __init__(self, A):
        self.A = A.tocsr()
        self.n = A.shape[0]
        self.nw = np.asarray(A.sum(1)).ravel()
        self.nc = np.asarray(A.sum(0)).ravel()
        self.D = float(math.fsum(self.nw.tolist()))

    def sub(self, n):
        """The collection restricted to the first n words and contexts (sums recomputed)."""
        return Counts(self.A[:n, :n])

    def pmi_cells(self):
        """(rows, cols, #(w,c), PMI) over the observed cells, PMI in natural logarithms."""
        coo = self.A.tocoo()
        pmi = np.log(coo.data * self.D / (self.nw[coo.row] * self.nc[coo.col]))
        return coo.row, coo.col, coo.data, pmi

    def sppmi(self, k):
        """Shifted positive PMI, max(PMI - ln k, 0), sparse (Levy and Goldberg, 2014, eq. 12)."""
        r, c, _, pmi = self.pmi_cells()
        v = pmi - math.log(k)
        keep = v > 0
        return sparse.csr_matrix((v[keep], (r[keep], c[keep])), shape=(self.n, self.n))


class Corpus:
    """Vocabulary and raw pairs of the Brown corpus (see the module docstring)."""

    def __init__(self, vocab=VOCAB, window=WINDOW, t=SUBSAMPLE_T):
        sents = brown_sentences()
        self.n_sentences = len(sents)
        self.n_words = sum(len(s) for s in sents)
        self.freq = Counter(w for s in sents for w in s)
        self.V = [w for w, _ in self.freq.most_common(vocab)]
        self.idx = {w: i for i, w in enumerate(self.V)}
        self.n = len(self.V)
        wi, ci = [], []
        for s in sents:
            ids = [self.idx.get(w, -1) for w in s]
            for i, a in enumerate(ids):
                if a < 0:
                    continue
                for j in range(max(0, i - window), min(len(ids), i + window + 1)):
                    if j != i and ids[j] >= 0:
                        wi.append(a)
                        ci.append(ids[j])
        self.wi = np.array(wi, dtype=np.int64)
        self.ci = np.array(ci, dtype=np.int64)
        self.n_raw_pairs = len(wi)
        self.word_count = np.array([self.freq[w] for w in self.V], dtype=np.int64)
        self.t = t
        f = self.word_count / self.n_words
        self.keep = np.minimum(1.0, np.sqrt(t / f))                   # token survival probability
        raw = sparse.coo_matrix((np.ones(self.n_raw_pairs), (self.wi, self.ci)), shape=(self.n, self.n)).tocsr()
        raw.sum_duplicates()
        self.raw = Counts(raw)
        K = sparse.diags(self.keep)
        self.counts = Counts((K @ raw @ K).tocsr())                   # expected counts after subsampling


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def log_sigmoid(x):
    """ln sigma(x), stable for large |x|."""
    return -np.logaddexp(0.0, -x)


def train_sgns(cts, m=50, k=5, steps=80, lr=0.1, seed=1):
    """Skip-gram with negative sampling on a collection small enough for dense arithmetic.

    The objective is Levy and Goldberg's (2014) eq. 2: every pair of D contributes
    ln sigma(w.c) and k negative contexts drawn from the unigram distribution of contexts,
    P(c) = #(c)/|D|, each contributing ln sigma(-w.c_N). word2vec updates the vectors after
    every pair. Here one step processes a whole epoch at once: the positive pairs enter through
    their counts #(w, c), and that epoch's negatives are sampled, a Poisson(k |D|) number of
    (word, context) pairs with the word drawn in proportion to #(w) and the context
    independently from P(c), counted into a matrix N. The step's objective is
    sum #(w,c) ln sigma(w.c) + N(w,c) ln sigma(-w.c); its gradient with respect to the matrix of
    dot products X = W C^T is G = #(w,c) sigma(-X) - N sigma(X), and the gradients with
    respect to W and C are G C and G^T W. The update is Adam (Kingma and Ba, 2015; beta1 0.9,
    beta2 0.999) on the gradient divided by |D|, step size lr for the first half of the steps,
    then falling linearly to zero. W and C start uniform in (-0.5/m, 0.5/m). float32.
    Returns (W, C), n x m each.
    """
    f32 = np.float32
    rng = np.random.default_rng(seed)
    n = cts.n
    A = np.asarray(cts.A.todense(), dtype=f32)
    cw = np.cumsum(cts.nw / cts.D)
    cc = np.cumsum(cts.nc / cts.D)
    cw[-1] = cc[-1] = 1.0
    W = ((rng.random((n, m)) - 0.5) / m).astype(f32)
    C = ((rng.random((n, m)) - 0.5) / m).astype(f32)
    state = [(W, np.zeros_like(W), np.zeros_like(W)), (C, np.zeros_like(C), np.zeros_like(C))]
    b1, b2 = 0.9, 0.999
    for s in range(steps):
        T = rng.poisson(k * cts.D)
        wn = np.searchsorted(cw, rng.random(T), side='right')
        cn = np.searchsorted(cc, rng.random(T), side='right')
        N = np.bincount(wn * n + cn, minlength=n * n).reshape(n, n).astype(f32)
        S = sigmoid(W @ C.T)
        G = (A * (1 - S) - N * S) / f32(cts.D)
        grads = (G @ C, G.T @ W)
        step = f32(lr * min(1.0, 2.0 * (1 - s / steps)))
        for (P, mom, var), g in zip(state, grads):
            mom *= b1
            mom += (1 - b1) * g
            var *= b2
            var += (1 - b2) * g * g
            P += step * (mom / f32(1 - b1 ** (s + 1))) / (np.sqrt(var / f32(1 - b2 ** (s + 1))) + f32(1e-12))
    return W, C


def sgns_cached(cts, seed, **kw):
    """train_sgns for one seed, kept in the system temporary directory (never in the repository).
    The file name carries the settings and the collection's size; delete the file to retrain."""
    opts = dict(m=50, k=5, steps=80, lr=0.1)
    opts.update(kw)
    tag = '-'.join(f'{a}{opts[a]}' for a in sorted(opts))
    path = TMP / f'brown-sgns-v3-n{cts.n}-D{cts.D:.3f}-seed{seed}-{tag}.npz'
    if path.exists():
        z = np.load(path)
        return z['W'], z['C']
    W, C = train_sgns(cts, seed=seed, **opts)
    buf = io.BytesIO()
    np.savez(buf, W=W, C=C)
    path.write_bytes(buf.getvalue())
    return W, C


def objective(cts, k, W=None, C=None, cell_values=None, block=500):
    """The expected SGNS objective (Levy and Goldberg, 2014, eq. 2, with the expectation written
    out): the sum over all cells of #(w,c) ln sigma(x) + k #(w) #(c)/|D| ln sigma(-x), x = w.c.
    Give W and C, or cell_values: a sparse matrix of x whose missing cells mean x = 0."""
    n = cts.n
    total = []
    kb = k * cts.nc / cts.D
    for s in range(0, n, block):
        e = min(n, s + block)
        if cell_values is not None:
            X = np.asarray(cell_values[s:e].todense())
        else:
            X = W[s:e].astype(np.float64) @ C.T.astype(np.float64)
        a = cts.A[s:e].tocoo()
        total.append(math.fsum((a.data * log_sigmoid(X[a.row, a.col])).tolist()))
        neg_rows = (log_sigmoid(-X) * kb[None, :]).sum(1)
        total.append(math.fsum((cts.nw[s:e] * neg_rows).tolist()))
    return math.fsum(total)


def objective_optimum(cts, k):
    """Supremum of the expected objective over independent cell values: x = PMI - ln k on the
    observed cells; an unobserved cell contributes k #(w)#(c)/|D| ln sigma(-x), which tends to 0
    as x falls."""
    r, c, a, pmi = cts.pmi_cells()
    x = pmi - math.log(k)
    b = k * cts.nw[r] * cts.nc[c] / cts.D
    return math.fsum((a * log_sigmoid(x) + b * log_sigmoid(-x)).tolist())


def ranks(x):
    """Average ranks (1-based), ties sharing the mean of their positions."""
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind='stable')
    r = np.empty(len(x))
    xs = x[order]
    i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and xs[j + 1] == xs[i]:
            j += 1
        r[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(x, y):
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    x = x - math.fsum(x.tolist()) / len(x)
    y = y - math.fsum(y.tolist()) / len(y)
    return float(math.fsum((x * y).tolist()) / math.sqrt(math.fsum((x * x).tolist()) * math.fsum((y * y).tolist())))


def spearman(x, y):
    """Spearman's rank correlation: the Pearson correlation of the average ranks."""
    return pearson(ranks(x), ranks(y))


def wordsim353():
    """[(word1, word2, mean human rating)], lowercased, 353 pairs."""
    path = _cached('wordsim353.zip', WS353_URL, WS353_SHA)
    with zipfile.ZipFile(path) as z:
        text = z.read('combined.tab').decode('latin-1')
    rows = [ln.split('\t') for ln in text.splitlines()[1:] if ln.strip()]
    return [(a.lower(), b.lower(), float(s)) for a, b, s in rows]


def simlex999():
    """[(word1, word2, SimLex999 rating)], 999 pairs."""
    path = _cached('SimLex-999.zip', SIMLEX_URL, SIMLEX_SHA)
    with zipfile.ZipFile(path) as z:
        text = z.read('SimLex-999/SimLex-999.txt').decode('utf-8')
    rows = [ln.split('\t') for ln in text.splitlines()[1:] if ln.strip()]
    return [(r[0].lower(), r[1].lower(), float(r[3])) for r in rows]


def covered(pairs, idx):
    """The pairs whose two words are both in the vocabulary and differ."""
    return [(a, b, s) for a, b, s in pairs if a in idx and b in idx and a != b]


def unit_rows(E):
    """Rows scaled to length 1 (dense array or sparse matrix); zero rows stay zero."""
    if sparse.issparse(E):
        nrm = np.sqrt(np.asarray(E.multiply(E).sum(1)).ravel())
        nrm[nrm == 0] = 1.0
        return (sparse.diags(1.0 / nrm) @ E).tocsr()
    E = np.asarray(E, dtype=np.float64)
    nrm = np.sqrt(np.einsum('ij,ij->i', E, E))[:, None]
    nrm[nrm == 0] = 1.0
    return E / nrm


def similarity_score(E, idx, pairs):
    """Spearman correlation between the cosine of the two rows of E and the human rating."""
    U = unit_rows(E)
    cos = []
    for a, b, _ in pairs:
        if sparse.issparse(U):
            cos.append(float(U[idx[a]].multiply(U[idx[b]]).sum()))
        else:
            cos.append(float(np.einsum('i,i->', U[idx[a]], U[idx[b]])))
    return spearman(cos, [s for _, _, s in pairs])
