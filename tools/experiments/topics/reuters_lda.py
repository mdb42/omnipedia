"""LDA and LSI topics on Reuters-21578.

Local only; not deployed. Requires numpy, scikit-learn, and nltk with the reuters corpus.
Set NLTK_DATA_DIR if the corpus is not in ./nltk_data.
"""
import collections, math, os, sys, time
import numpy as np
import nltk
nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters
from sklearn.decomposition import LatentDirichletAllocation, TruncatedSVD
from sklearn.feature_extraction.text import CountVectorizer, TfidfTransformer, ENGLISH_STOP_WORDS

ids = reuters.fileids()
train = [f for f in ids if f.startswith("training/")]
test = [f for f in ids if f.startswith("test/")]
stop = list(ENGLISH_STOP_WORDS | {"said", "mln", "dlrs", "pct", "reuter", "cts", "vs", "shr", "net", "lt", "inc", "corp", "year", "billion", "company", "000"})
cv = CountVectorizer(token_pattern=r"(?u)\b[a-z]{3,}\b", stop_words=stop, min_df=5, max_df=0.5)
Xtr = cv.fit_transform(reuters.raw(f).lower() for f in train)
Xte = cv.transform(reuters.raw(f).lower() for f in test)
vocab = np.array(cv.get_feature_names_out())
print(f"train {Xtr.shape[0]} docs, test {Xte.shape[0]} docs, vocabulary {len(vocab)}, train tokens {int(Xtr.sum())}")

B = (Xtr > 0).astype(np.int32).tocsc()
dfreq = np.asarray(B.sum(0)).ravel(); Ndoc = Xtr.shape[0]


def npmi(words):
    """Average normalized PMI over pairs of the topic's top words, from document co-occurrence in the training set."""
    vals = []
    for i in range(len(words)):
        for j in range(i + 1, len(words)):
            a, b = words[i], words[j]
            co = B[:, a].multiply(B[:, b]).sum()
            if co == 0: vals.append(-1.0); continue
            p_ab, p_a, p_b = co / Ndoc, dfreq[a] / Ndoc, dfreq[b] / Ndoc
            vals.append(math.log(p_ab / (p_a * p_b)) / -math.log(p_ab))
    return float(np.mean(vals))


def top(component, n=10): return np.argsort(-component)[:n]


print("\n== held-out perplexity and coherence by K (batch variational LDA, 30 passes, priors 1/K)")
models = {}
for K in (5, 10, 20, 40, 80):
    t0 = time.time()
    lda = LatentDirichletAllocation(n_components=K, learning_method="batch", max_iter=30, random_state=0)
    lda.fit(Xtr)
    coh = [npmi(top(c)) for c in lda.components_]
    models[K] = lda
    print(f"K={K:3d} test perplexity {lda.perplexity(Xte):8.1f}  train perplexity {lda.perplexity(Xtr):8.1f}  mean NPMI {np.mean(coh):.3f}  ({time.time() - t0:.0f} s)", flush=True)

K = 20; lda = models[K]
theta = lda.transform(Xtr)
cats = [reuters.categories(f) for f in train]
catcount = collections.Counter(c for cs in cats for c in cs)
print(f"\n== the {K} topics: top words, coherence, share of corpus, and the category most over-represented among documents where the topic dominates")
share = theta.sum(0) / theta.sum()
dominant = theta.argmax(1)
for k in np.argsort(-share):
    words = vocab[top(lda.components_[k])]
    docs_k = [i for i in range(len(train)) if dominant[i] == k]
    cc = collections.Counter(c for i in docs_k for c in cats[i])
    best = max(cc, key=lambda c: (cc[c] / len(docs_k)) / (catcount[c] / len(train)) if cc[c] >= 10 else 0) if docs_k else None
    lift = (cc[best] / len(docs_k)) / (catcount[best] / len(train)) if best else 0
    common, n_common = cc.most_common(1)[0] if cc else (None, 0)
    print(f"topic {k:2d} share {share[k]:.3f} NPMI {npmi(top(lda.components_[k])):.3f} dominant in {len(docs_k):4d} docs; most common {common} ({n_common / max(len(docs_k), 1):.0%}); most over-represented {best} (lift {lift:.1f}) | {' '.join(words)}")

print("\n== topic mixture of one story")
i = train.index("training/1000") if "training/1000" in train else 0
print(train[i], reuters.categories(train[i]), reuters.raw(train[i])[:300].replace("\n", " "))
for k in np.argsort(-theta[i])[:4]:
    print(f"  topic {k}: {theta[i, k]:.2f}  {' '.join(vocab[top(lda.components_[k], 6)])}")
print(f"  documents whose largest topic weight exceeds 0.5: {np.mean(theta.max(1) > 0.5):.2f}; mean number of topics above 0.1: {np.mean((theta > 0.1).sum(1)):.2f}")

print("\n== LSI on TF-IDF of the same counts: first 5 dimensions, most positive and most negative terms")
T = TfidfTransformer(sublinear_tf=True).fit_transform(Xtr)
svd = TruncatedSVD(n_components=20, random_state=0).fit(T)
for k in range(5):
    c = svd.components_[k]
    print(f"dim {k}: + {' '.join(vocab[np.argsort(-c)[:8]])} | - {' '.join(vocab[np.argsort(c)[:8]])}")
print(f"LSI top-10 NPMI over 20 dimensions (positive end): {np.mean([npmi(top(c)) for c in svd.components_]):.3f}")
