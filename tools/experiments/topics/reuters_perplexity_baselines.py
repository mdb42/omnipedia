"""Reference points for the Reuters perplexities (Evaluating Topic Models article).

Scores the same held-out words as reuters_perplexity.py (same vocabulary, same seeded split of
each test story into halves) under two models with no topics: the uniform distribution over the
vocabulary, and the unigram distribution of the training stories (smoothed by adding 1 to every
count so that no word has probability zero). Also prints, for one test story, the first-half
and second-half words, for the article's description of document completion.
Local only; requires numpy, scipy, scikit-learn, and nltk with the reuters corpus.
"""
import os
import numpy as np
import scipy.sparse as sp
import nltk
nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

ids = reuters.fileids()
train = [f for f in ids if f.startswith("training/")]
test = [f for f in ids if f.startswith("test/")]
stop = list(ENGLISH_STOP_WORDS | {"said", "mln", "dlrs", "pct", "reuter", "cts", "vs", "shr", "net", "lt", "inc", "corp", "year", "billion", "company", "000"})
cv = CountVectorizer(token_pattern=r"(?u)\b[a-z]{3,}\b", stop_words=stop, min_df=5, max_df=0.5)
Xtr = cv.fit_transform(reuters.raw(f).lower() for f in train)
Xte = cv.transform(reuters.raw(f).lower() for f in test)
vocab = np.array(cv.get_feature_names_out())


def split_halves(X, seed=0):   # identical to reuters_perplexity.py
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
first_kept = int(np.flatnonzero(keep)[0])
A, Bh = A[keep], Bh[keep]
n = Bh.sum()
print(f"scored words: {int(n)}; vocabulary V = {len(vocab)}")
print(f"uniform model: perplexity {len(vocab)} (exactly V)")
counts = np.asarray(Xtr.sum(0)).ravel() + 1
p = counts / counts.sum()
Bc = Bh.tocoo()
ll = float((Bc.data * np.log(p[Bc.col])).sum())
print(f"unigram model of the training stories: perplexity {np.exp(-ll / n):.1f}")
a, b = A[0].toarray().ravel(), Bh[0].toarray().ravel()
print(f"example: {test[first_kept]}: first half {int(a.sum())} words, second half {int(b.sum())} words")
print("  first half:", " ".join(w for w, c in zip(vocab, a) for _ in range(int(c))))
print("  second half:", " ".join(w for w, c in zip(vocab, b) for _ in range(int(c))))

# Asserts for the numbers the Evaluating Topic Models article takes from this run (added 21 December 2026;
# NLTK 3.10.4's Reuters, scikit-learn 1.5.2). Unrounded values compared as the article prints them.
assert len(train) == 7769 and len(test) == 3019
assert len(vocab) == 6855 and int(n) == 78587                  # uniform perplexity is V; words scored
assert round(float(np.exp(-ll / n)), 1) == 2237.9               # unigram, printed 2,238
assert test[first_kept] == "test/14826"
assert int(a.sum()) == 171 and int(b.sum()) == 171             # 342 words, halves of 171
w = list(vocab)
assert int(a[w.index("japan")]) == 8 and int(a[w.index("trade")]) == 6   # in the first half
print("asserts passed")
