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

completion, reported = {}, {}
for K in (5, 10, 20, 40, 80):
    lda = LatentDirichletAllocation(n_components=K, learning_method="batch", max_iter=30, random_state=0).fit(Xtr)
    phi = lda.components_ / lda.components_.sum(1, keepdims=True)
    theta = lda.transform(A)
    P = theta @ phi
    Bc = Bh.tocoo()
    ll = float((Bc.data * np.log(P[Bc.row, Bc.col])).sum())
    completion[K], reported[K] = np.exp(-ll / Bh.sum()), lda.perplexity(Xte)
    print(f"K={K:3d} document-completion perplexity {completion[K]:8.1f}   sklearn test perplexity {reported[K]:8.1f}", flush=True)

# Asserts for the numbers the Evaluating Topic Models article takes from this run (added 21 December 2026;
# NLTK 3.10.4's Reuters, scikit-learn 1.5.2). Unrounded values compared as the article prints them.
assert len(train) == 7769 and len(test) == 3019
assert Xtr.shape[1] == 6855                                   # vocabulary
assert keep.sum() == 3017 and int(Bh.sum()) == 78587           # stories split, words scored
assert {K: round(v) for K, v in completion.items()} == {5: 1517, 10: 1339, 20: 1174, 40: 1096, 80: 1066}
assert {K: round(v) for K, v in reported.items()} == {5: 2158, 10: 2240, 20: 2376, 40: 2916, 80: 4319}
Ks = sorted(completion)
steps = [completion[a] - completion[b] for a, b in zip(Ks, Ks[1:])]
assert all(d > 0 for d in steps)                              # document completion fell at every step
assert all(d1 > d2 for d1, d2 in zip(steps, steps[1:]))       # and by less at each step
assert round(steps[0]) == 178 and round(steps[-1]) == 30       # 5 -> 10 and 40 -> 80
assert all(reported[a] < reported[b] for a, b in zip(Ks, Ks[1:]))   # scikit-learn's rose at every step
# Against the unigram model's 2,237.9 from reuters_perplexity_baselines.py (same words scored):
UNIGRAM = 2237.9
assert all(reported[K] > UNIGRAM for K in Ks if K >= 10) and reported[5] < UNIGRAM   # "from 10 topics on, no better"
assert all(completion[K] < UNIGRAM for K in Ks)               # every model well below the unigram model
assert round(1 - completion[5] / UNIGRAM, 2) == 0.32           # "cut by a third"
assert round(1 - completion[20] / UNIGRAM, 3) == 0.475         # "nearly in half"
print("asserts passed")
