"""Held-out perplexity for LDA on Reuters by document completion.

scikit-learn's perplexity() is computed from a variational bound that includes a corpus-wide
term for the topic-word distributions, which grows with K and is divided by the number of
words scored. Document completion avoids it: each test story's words are split in half at
random, the story's topic proportions are inferred from the first half, and the second half
is scored with p(w | d) = sum_k theta_dk phi_kw.

Local only; not deployed. Requires numpy, scikit-learn, and nltk with the reuters corpus.
"""
import os
import numpy as np
import scipy.sparse as sp
import nltk
nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

ids = reuters.fileids()
train = [f for f in ids if f.startswith("training/")]
test = [f for f in ids if f.startswith("test/")]
stop = list(ENGLISH_STOP_WORDS | {"said", "mln", "dlrs", "pct", "reuter", "cts", "vs", "shr", "net", "lt", "inc", "corp", "year", "billion", "company", "000"})
cv = CountVectorizer(token_pattern=r"(?u)\b[a-z]{3,}\b", stop_words=stop, min_df=5, max_df=0.5)
Xtr = cv.fit_transform(reuters.raw(f).lower() for f in train)
Xte = cv.transform(reuters.raw(f).lower() for f in test)


def split_halves(X, seed=0):
    rng = np.random.default_rng(seed)
    a_rows, b_rows = [], []
    for i in range(X.shape[0]):
        row = X.getrow(i)
        tokens = np.repeat(row.indices, row.data.astype(int))
        rng.shuffle(tokens)
        h = len(tokens) // 2
        a_rows.append(np.bincount(tokens[:h], minlength=X.shape[1]))
        b_rows.append(np.bincount(tokens[h:], minlength=X.shape[1]))
    return sp.csr_matrix(np.array(a_rows)), sp.csr_matrix(np.array(b_rows))


A, Bh = split_halves(Xte)
keep = (np.asarray(A.sum(1)).ravel() > 0) & (np.asarray(Bh.sum(1)).ravel() > 0)
A, Bh = A[keep], Bh[keep]
print(f"test stories with words in both halves: {keep.sum()} of {len(keep)}; scored words: {int(Bh.sum())}")

for K in (5, 10, 20, 40, 80):
    lda = LatentDirichletAllocation(n_components=K, learning_method="batch", max_iter=30, random_state=0).fit(Xtr)
    phi = lda.components_ / lda.components_.sum(1, keepdims=True)
    theta = lda.transform(A)
    P = theta @ phi
    Bc = Bh.tocoo()
    ll = float((Bc.data * np.log(P[Bc.row, Bc.col])).sum())
    print(f"K={K:3d} document-completion perplexity {np.exp(-ll / Bh.sum()):8.1f}   sklearn test perplexity {lda.perplexity(Xte):8.1f}", flush=True)
