"""Nonnegative matrix factorization topics on Reuters, for comparison with LDA (reuters_lda.py).

Local only; not deployed. Requires numpy, scikit-learn, and nltk with the reuters corpus.
"""
import math, os
import numpy as np
import nltk
nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters
from sklearn.decomposition import NMF
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer, ENGLISH_STOP_WORDS

train = [f for f in reuters.fileids() if f.startswith("training/")]
stop = list(ENGLISH_STOP_WORDS | {"said", "mln", "dlrs", "pct", "reuter", "cts", "vs", "shr", "net", "lt", "inc", "corp", "year", "billion", "company", "000"})
cv = CountVectorizer(token_pattern=r"(?u)\b[a-z]{3,}\b", stop_words=stop, min_df=5, max_df=0.5)
X = cv.fit_transform(reuters.raw(f).lower() for f in train)
vocab = np.array(cv.get_feature_names_out())
B = (X > 0).astype(np.int32).tocsc(); dfreq = np.asarray(B.sum(0)).ravel(); N = X.shape[0]


def npmi(words):
    vals = []
    for i in range(len(words)):
        for j in range(i + 1, len(words)):
            co = B[:, words[i]].multiply(B[:, words[j]]).sum()
            if co == 0: vals.append(-1.0); continue
            p = co / N
            vals.append(math.log(p / (dfreq[words[i]] / N * dfreq[words[j]] / N)) / -math.log(p))
    return float(np.mean(vals))


T = TfidfTransformer(sublinear_tf=True).fit_transform(X)
nmf = NMF(n_components=20, init="nndsvd", random_state=0, max_iter=400).fit(T)
scores = []
for k, c in enumerate(nmf.components_):
    top = np.argsort(-c)[:10]; scores.append(npmi(top))
    print(f"topic {k:2d} NPMI {scores[-1]:.3f} | {' '.join(vocab[top])}")
print(f"NMF (K=20) mean NPMI {np.mean(scores):.3f}, lowest {min(scores):.3f}")

# Asserts for the numbers the Topic Models Beyond LDA article takes from this run (added 21 December 2026;
# NLTK 3.10.4's Reuters, scikit-learn 1.5.2). Unrounded values compared as the article prints them.
tops = [list(vocab[np.argsort(-c)[:10]]) for c in nmf.components_]
assert X.shape == (7769, 6855)
assert f"{np.mean(scores):.3f}" == "0.288" and f"{min(scores):.3f}" == "0.020"
div = [k for k, w in enumerate(tops) if w[:5] == ["qtly", "div", "pay", "record", "prior"]]
assert len(div) == 1 and f"{scores[div[0]]:.3f}" == "0.476"
assert not any(w in ("coffee", "cocoa") for t in tops for w in t)        # no component for coffee and cocoa
ACQ = {"acquisition", "merger", "takeover", "tender", "stake"}          # the article's acquisition words
assert sum(any(w in ACQ for w in t) for t in tops) == 1                  # one component led by them
