"""Coherence of two Reuters LDA topics worked by hand, a word-intrusion item, and topic word
probabilities for the figures (Evaluating Topic Models and Latent Dirichlet Allocation articles).

Fits the same 20-topic model as reuters_lda.py (same vocabulary, batch variational inference,
30 passes, priors 1/K, random_state 0), then for the top five words of two topics prints the
document frequencies, co-document frequencies, UMass terms (Mimno et al. 2011, eq. 1) and NPMI
terms. Writes reuters_lda20_topics.json for tools/figures. Local only; requires numpy,
scikit-learn, and nltk with the reuters corpus (set NLTK_DATA_DIR).
"""
import json, math, os
import numpy as np
import nltk
nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters
from sklearn.decomposition import LatentDirichletAllocation
from sklearn.feature_extraction.text import CountVectorizer, ENGLISH_STOP_WORDS

HERE = os.path.dirname(os.path.abspath(__file__))
train = [f for f in reuters.fileids() if f.startswith("training/")]
stop = list(ENGLISH_STOP_WORDS | {"said", "mln", "dlrs", "pct", "reuter", "cts", "vs", "shr", "net", "lt", "inc", "corp", "year", "billion", "company", "000"})
cv = CountVectorizer(token_pattern=r"(?u)\b[a-z]{3,}\b", stop_words=stop, min_df=5, max_df=0.5)
X = cv.fit_transform(reuters.raw(f).lower() for f in train)
vocab = np.array(cv.get_feature_names_out()); vi = {w: i for i, w in enumerate(vocab)}
B = (X > 0).astype(np.int32).tocsc()
Nd = X.shape[0]
lda = LatentDirichletAllocation(n_components=20, learning_method="batch", max_iter=30, random_state=0).fit(X)
phi = lda.components_ / lda.components_.sum(1, keepdims=True)
share = lda.transform(X).mean(0)


def D(*words):
    col = np.ones(Nd, bool)
    for w in words: col &= (B[:, vi[w]].toarray().ravel() > 0)
    return int(col.sum())


def worked(words):
    print("words:", words)
    print("document frequencies:", {w: D(w) for w in words})
    umass, npmis = 0.0, []
    print("pair (higher-ranked first) | D(a) D(b) D(a,b) | UMass term log((D(a,b)+1)/D(a)) | P(a) P(b) P(a,b) PMI NPMI")
    for m in range(1, len(words)):
        for l in range(m):
            a, b = words[l], words[m]   # a ranked above b
            da, db, dab = D(a), D(b), D(a, b)
            u = math.log((dab + 1) / da); umass += u
            pa, pb, pab = da / Nd, db / Nd, dab / Nd
            if dab:
                pmi = math.log(pab / (pa * pb)); n = pmi / -math.log(pab)
            else:
                pmi, n = float("-inf"), -1.0
            npmis.append(n)
            print(f"  {a}, {b} | {da} {db} {dab} | {u:.3f} | {pa:.4f} {pb:.4f} {pab:.5f} {pmi:.3f} {n:.3f}")
    print(f"UMass coherence (sum of {len(npmis)} terms): {umass:.3f}; mean NPMI: {np.mean(npmis):.3f}")
    return umass, float(np.mean(npmis))


order = np.argsort(-share)
topics = []
for k in order:
    top = np.argsort(-phi[k])
    topics.append({"k": int(k), "share": float(share[k]), "words": vocab[top[:30]].tolist(), "p": phi[k, top[:30]].round(5).tolist(),
                   "mass10": float(phi[k, top[:10]].sum()), "mass100": float(phi[k, top[:100]].sum())})
    print(f"topic {k:2d} share {share[k]:.3f} top-10 mass {phi[k, top[:10]].sum():.3f} top-100 mass {phi[k, top[:100]].sum():.3f} | {' '.join(vocab[top[:10]])}")
m10 = [t["mass10"] for t in topics]
print(f"top-10 words carry {np.median(m10):.3f} of a topic's probability (median over 20; range {min(m10):.3f}-{max(m10):.3f})")
print(f"words with probability above 1/V = {1 / len(vocab):.6f} in a topic: median {np.median([(phi[k] > 1 / len(vocab)).sum() for k in range(20)])}")

print("\n== energy production topic")
oil = next(t for t in topics if t["words"][:2] == ["oil", "gas"])
worked(oil["words"][:5])
print("\n== the incoherent topic")
bad = next(t for t in topics if "guilders" in t["words"][:5])
worked(bad["words"][:5])

print("\n== a word-intrusion item for the oil markets topic (Chang et al. 2009, section 3.1)")
om = next(t for t in topics if t["words"][:2] == ["oil", "opec"])
k = om["k"]
low = set(vocab[np.argsort(-phi[k])[len(vocab) // 2:]])        # bottom half of this topic
cands = []
for t in topics:
    if t["k"] == k: continue
    for w in t["words"][:10]:
        if w in low: cands.append((w, t["words"][0]))
print("top five:", om["words"][:5])
print("candidate intruders (low in this topic, top ten in another):", len(cands), "including", [c for c in cands if c[0] in ("dividend", "wheat", "tonnes", "yen")])

def npmi_matrix(words):
    M = np.zeros((len(words), len(words)))
    for i in range(len(words)):
        for j in range(i + 1, len(words)):
            dab = D(words[i], words[j])
            if dab == 0: v = -1.0
            else:
                pab = dab / Nd
                v = math.log(pab / (D(words[i]) / Nd * D(words[j]) / Nd)) / -math.log(pab)
            M[i, j] = M[j, i] = v
    return M


print("\n== top-ten NPMI by topic (as in reuters_lda.py)")
for t in topics:
    M = npmi_matrix(t["words"][:10])
    t["npmi10"] = M.round(4).tolist()
    t["npmi_mean"] = float(M[np.triu_indices(10, 1)].mean())
    print(f"  {t['words'][0]:10s} {t['npmi_mean']:.3f}")
with open(os.path.join(HERE, "reuters_lda20_topics.json"), "w") as f:
    json.dump({"V": len(vocab), "topics": topics}, f, indent=1)
print("wrote reuters_lda20_topics.json")
