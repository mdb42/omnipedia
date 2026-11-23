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

# ---------------------------------------------------------------- review pass
print('\n== Review pass (Nov 2026)')
import math  # noqa: E402
from decimal import Decimal, ROUND_HALF_UP  # noqa: E402


def rnd(v, nd):
    """Round half up from the exact decimal expansion of the float."""
    return float(Decimal(float(v)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))


# Numbers already on the page, re-asserted.
assert rnd(pairs['1-2'], 2) == 0.75 and pairs['1-3'] == 0 and pairs['2-3'] == 0
assert (len(names), n_raw, n_lines, n_words, len(freq)) == (500, 1161192, 57340, 981716, 40234)
assert M.nnz == 969270
assert [x for x, _ in nn['monday']] == ['friday', 'tuesday', 'wednesday', 'sunday', 'night']
assert rnd(pc_['wonderful-terrible'], 2) == 0.51 and rnd(pc_['good-bad'], 2) == 0.64 and rnd(pc_['film-movie'], 2) == 0.31
assert rank == 95 and order[:5] == ['shelley', 'lewis', 'katie', 'jane', 'marriage']

# Worked problem 1: TF-IDF weighting of the three reviews.
print('Problem 1: TF-IDF cosines of the three reviews, idf = log(N / df)')
docs = [bow(s) for s in S]
df_ = Counter(w for d in docs for w in d)
idf = {w: math.log(len(docs) / df_[w]) for w in df_}


def tfidf_cos(a, b):
    keys = set(a) | set(b)
    va = [a.get(k, 0) * idf[k] for k in keys]
    vb = [b.get(k, 0) * idf[k] for k in keys]
    dot = math.fsum(x * y for x, y in zip(va, vb))
    return dot / math.sqrt(math.fsum(x * x for x in va)) / math.sqrt(math.fsum(y * y for y in vb))


tf = {'1-2': tfidf_cos(docs[0], docs[1]), '1-3': tfidf_cos(docs[0], docs[2]), '2-3': tfidf_cos(docs[1], docs[2])}
print('  df', dict(df_), ' cosines', {k: round(v, 4) for k, v in tf.items()})
closed = 3 * math.log(1.5) ** 2 / (3 * math.log(1.5) ** 2 + math.log(3) ** 2)
assert abs(tf['1-2'] - closed) < 1e-12 and rnd(tf['1-2'], 3) == 0.290 and tf['1-3'] == 0 and tf['2-3'] == 0
print(f'  closed form 3 ln(1.5)^2 / (3 ln(1.5)^2 + ln(3)^2) = {closed:.4f}; ln(1.5)^2 = {math.log(1.5) ** 2:.4f}, ln(3)^2 = {math.log(3) ** 2:.4f}')

# Worked problem 2: why attention divides by sqrt(d_k).
print('Problem 2: variance of q.k and the softmax with and without scaling (d_k = 64, 10 keys)')
rng_a = np.random.default_rng(7)
dk, nkeys, trials = 64, 10, 2000
q_ = rng_a.normal(size=(trials, dk))
k_ = rng_a.normal(size=(trials, nkeys, dk))
dots = np.einsum('td,tkd->tk', q_, k_)
print(f'  variance of q.k over {trials * nkeys} pairs: {dots.var():.2f} (theory {dk})')


def sm(z):
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


att = {}
for name, z in (('unscaled', dots), ('scaled', dots / math.sqrt(dk))):
    w = sm(z)
    ent = -(w * np.log2(np.clip(w, 1e-300, None))).sum(1)
    att[name] = dict(maxw=float(np.median(w.max(1))), ent=float(np.median(ent)), share99=float(np.mean(w.max(1) > 0.99)))
    print(f"  {name:8s}: median largest weight {att[name]['maxw']:.3f}, median entropy {att[name]['ent']:.2f} bits "
          f"(uniform {math.log2(nkeys):.2f}), share with a weight above 0.99: {att[name]['share99']:.3f}")

# Worked problem 3: Levy and Goldberg's shift. Shifted PPMI = max(PMI - log2 k, 0) with k = 5.
print('Problem 3: shifted PPMI, k = 5, same SVD')
shift_k = math.log2(5)
keep_s = pmi > shift_k
SP = sparse.csr_matrix((pmi[keep_s] - shift_k, (Mc.row[keep_s], Mc.col[keep_s])), shape=M.shape)
Us = TruncatedSVD(n_components=100, algorithm='arpack', random_state=0).fit_transform(SP)
Es = Us / np.linalg.norm(Us, axis=1, keepdims=True)


def nb_s(w, k=5):
    s_ = Es @ Es[idx[w]]
    return [(V[i], float(s_[i])) for i in np.argsort(-s_) if V[i] != w][:k]


print(f'  nonzero cells: PPMI {PPMI.nnz}, shifted {SP.nnz}')
nn_s = {w: nb_s(w) for w in ('monday', 'walked', 'red', 'boy', 'king')}
for w, v in nn_s.items():
    print(f'  {w:8s}:', ', '.join(f'{x} {s:.2f}' for x, s in v))
pc_s = {f'{a}-{b}': float(Es[idx[a]] @ Es[idx[b]]) for a, b in PAIRS}
print('  pair cosines', {k: round(v, 2) for k, v in pc_s.items()})
tg = Es[idx['king']] - Es[idx['man']] + Es[idx['woman']]
o_s = [V[i] for i in np.argsort(-(Es @ (tg / np.linalg.norm(tg)))) if V[i] not in ('king', 'man', 'woman')]
rank_s = o_s.index('queen') + 1
print('  king - man + woman: top 5', o_s[:5], 'rank of queen', rank_s)

assert rnd(math.log(1.5) ** 2, 4) == 0.1644 and rnd(math.log(3) ** 2, 4) == 1.2069
assert rnd(dots.var(), 2) == 64.22
assert rnd(att['unscaled']['maxw'], 3) == 0.949 and rnd(att['scaled']['maxw'], 3) == 0.294
assert rnd(att['unscaled']['ent'], 2) == 0.33 and rnd(att['scaled']['ent'], 2) == 2.84
assert rnd(att['unscaled']['share99'], 3) == 0.334 and att['scaled']['share99'] == 0
assert PPMI.nnz == 855905 and SP.nnz == 537964
assert [x for x, _ in nn_s['monday']] == ['wednesday', 'sunday', 'saturday', 'november', 'tuesday']
assert [x for x, _ in nn_s['red']] == ['coats', 'walnut', 'sox', 'hoover', 'lifting']
assert [rnd(pc_s[k], 2) for k in ('wonderful-terrible', 'good-bad', 'film-movie')] == [0.35, 0.53, 0.19]
assert rank_s == 199
# Independent review follow-up: which cells does the shift remove? Cells with 0 < PMI <= log2 5,
# against cells kept; the counts behind each cell, and the frequency of each cell's row word.
removed = (pmi > 0) & ~keep_s
cnt = Mc.data
rowf = np.array([freq[V[i]] for i in Mc.row])
SH = dict(n_removed=int(removed.sum()), n_kept=int(keep_s.sum()),
          med_count_removed=float(np.median(cnt[removed])), med_count_kept=float(np.median(cnt[keep_s])),
          med_rowf_removed=float(np.median(rowf[removed])), med_rowf_kept=float(np.median(rowf[keep_s])),
          share_once_removed=float(np.mean(cnt[removed] == 1)), share_once_kept=float(np.mean(cnt[keep_s] == 1)))
print('  removed by the shift vs kept:', {k: round(v, 3) for k, v in SH.items()})
assert SH['n_removed'] == 317941 and SH['n_removed'] + SH['n_kept'] == PPMI.nnz
assert SH['med_rowf_removed'] == 418 and SH['med_rowf_kept'] == 69
assert rnd(SH['share_once_removed'], 2) == 0.53 and rnd(SH['share_once_kept'], 2) == 0.82
print('Review pass checks passed.')

# Page strings: the numbers above as they appear on the page.
_page = (Path(__file__).resolve().parents[3] / 'app' / 'content' / 'library' / 'natural-language-processing.md').read_text(encoding='utf-8')
for _s in ['= 0.290$', '0.1644', '1.2069', 'variance 64.22', 'median largest attention weight is 0.949', '0.33 bits', '33.4%', 'largest weight is 0.294', '2.84 bits', '855,905 of the 969,270', 'falls to 537,964', '317,941', 'frequency of 418', 'against 69', '82%', '53%', 'from 95th to 199th', 'from 0.51 to 0.35', 'from 0.64 to 0.53', 'from 0.31 to 0.19', '| monday | wednesday 0.85, sunday 0.85, saturday 0.81, november 0.81, tuesday 0.80 |', '| red | coats 0.72, walnut 0.69, sox 0.67, hoover 0.67, lifting 0.66 |']:
    assert _s in _page, _s
print('Page strings checked.')
