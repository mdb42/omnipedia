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
models, mean_npmi = {}, {}
for K in (5, 10, 20, 40, 80):
    t0 = time.time()
    lda = LatentDirichletAllocation(n_components=K, learning_method="batch", max_iter=30, random_state=0)
    lda.fit(Xtr)
    coh = [npmi(top(c)) for c in lda.components_]
    models[K] = lda
    mean_npmi[K] = float(np.mean(coh))   # for the asserts at the end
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

# == Asserts (21 December 2026): every number the library pages take from this script, computed from unrounded
# values and rounded as the pages print them (Latent Dirichlet Allocation, Evaluating Topic Models, Latent Semantic
# Indexing, What Is Topic Modeling, Topic Models Beyond LDA). Silent except the usair count at the very end.
assert Xtr.shape == (7769, 6855) and Xte.shape[0] == 3019 and len(vocab) == 6855 and int(Xtr.sum()) == 450424
# mean NPMI by K: 0.251 at K = 20 is the maximum, 0.242 at 10, 0.122 at 80
assert [f"{mean_npmi[k]:.3f}" for k in (5, 10, 20, 40, 80)] == ["0.203", "0.242", "0.251", "0.208", "0.122"]
assert max(mean_npmi, key=mean_npmi.get) == 20
# scikit-learn's reported test perplexity (Evaluating Topic Models' table): rises at every step; from K = 10 on above
# the unigram model's 2,238 (2237.9, a literal from reuters_perplexity_baselines.py)
sk_ppl = {k: models[k].perplexity(Xte) for k in (5, 10, 20, 40, 80)}
assert [f"{sk_ppl[k]:,.0f}" for k in (5, 10, 20, 40, 80)] == ["2,158", "2,240", "2,376", "2,916", "4,319"]
assert all(sk_ppl[a] < sk_ppl[b] for a, b in [(5, 10), (10, 20), (20, 40), (40, 80)])
assert sk_ppl[5] < 2237.9 < min(sk_ppl[k] for k in (10, 20, 40, 80))
# the twenty-topic table of Latent Dirichlet Allocation, in order of average weight
TABLE = [(5, "loss profit qtr revs oper note avg shrs sales includes", "15.6%", "earn", "98%"),
         (19, "bank rate banks market money rates central dealers fed week", "7.4%", "interest", "46%"),
         (3, "unit sale acquisition agreement sell assets terms subsidiary completed purchase", "7.0%", "acq", "89%"),
         (1, "dollar japan economic government yen exchange japanese trade foreign currency", "6.4%", "money-fx", "40%"),
         (14, "april record div gold pay qtly prior march sets dividend", "6.2%", "earn", "93%"),
         (10, "january february rose rise stg december fell deficit compared surplus", "6.1%", "trade", "18%"),
         (11, "tonnes sugar wheat corn export usda production prices week grain", "5.3%", "grain", "51%"),
         (17, "quarter earnings share sales profit expects reported results income profits", "5.1%", "earn", "94%"),
         (15, "shares stock stake group common investment securities share exchange outstanding", "5.0%", "acq", "91%"),
         (18, "offer share shares merger board tender shareholders bid stock acquisition", "4.9%", "acq", "93%"),
         (9, "trade japan states united house japanese usair officials reagan countries", "4.8%", "trade", "48%"),
         (12, "francs prices new plant steel marks copper price capacity group", "4.0%", "crude", "21%"),
         (16, "stock dividend split share april board record shareholders declared common", "3.6%", "earn", "91%"),
         (0, "oil opec bpd crude gulf prices saudi strike union ecuador", "3.2%", "crude", "56%"),
         (2, "stg plc group british standard shares bid pretax royal shell", "3.0%", "earn", "42%"),
         (8, "coffee brazil cocoa prices stock producers new buffer export price", "2.9%", "coffee", "43%"),
         (13, "oil gas energy reserves production petroleum exploration prices natural barrels", "2.8%", "crude", "58%"),
         (4, "analysts futures market analyst exchange american trading new contracts shearson", "2.6%", "acq", "35%"),
         (7, "department dutch guilders credit hughes court baker bonus ccc turkey", "2.0%", "acq", "35%"),
         (6, "china soviet grain wheat union crop weather state soybean agriculture", "2.0%", "grain", "56%")]
assert np.allclose(theta.sum(1), 1) and np.allclose(share, theta.mean(0))      # "average weight": each story counts equally
assert [int(k) for k in np.argsort(-share)] == [row[0] for row in TABLE]
common_cat = {}
for k, words, pct, cat, cat_pct in TABLE:
    docs_k = [i_ for i_ in range(len(train)) if dominant[i_] == k]
    c_, n_ = collections.Counter(c for i_ in docs_k for c in cats[i_]).most_common(1)[0]
    common_cat[k] = (c_, n_ / len(docs_k))
    assert " ".join(vocab[top(lda.components_[k])]) == words and f"{share[k]:.1%}" == pct
    assert c_ == cat and f"{n_ / len(docs_k):.0%}" == cat_pct, (k, c_, n_ / len(docs_k))
# earnings as four topics (tables, dividends, splits, report prose) and acquisitions as three (by dominant stories)
assert {k for k, (c, f) in common_cat.items() if c == "earn" and f >= 0.9} == {5, 14, 16, 17}
assert {k for k, (c, f) in common_cat.items() if c == "acq" and f >= 0.85} == {3, 15, 18}
# the same count by top words (Topic Models Beyond LDA): acquisition words in three topics, coffee or cocoa in one
acq_words = {"acquisition", "merger", "takeover", "tender", "stake"}
assert {k for k in range(K) if acq_words & set(vocab[top(lda.components_[k])])} == {3, 15, 18}
assert {k for k in range(K) if {"coffee", "cocoa"} & set(vocab[top(lda.components_[k])])} == {8}
assert "bid" in vocab[top(lda.components_[18])] and "bid" in vocab[top(lda.components_[2])]
# top-ten NPMI by topic: 0.391 (Energy production) highest, 0.383 (Earnings tables) second, 0.076 (Metals and mixed)
# lowest of the rest, and -0.329 (the incoherent topic) the only negative score
t_npmi = {k: npmi(top(lda.components_[k])) for k in range(K)}
rank = sorted(t_npmi, key=t_npmi.get, reverse=True)
assert rank[:2] == [13, 5] and [f"{t_npmi[k]:.3f}" for k in rank[:2]] == ["0.391", "0.383"]
assert rank[-2:] == [12, 7] and [f"{t_npmi[k]:.3f}" for k in rank[-2:]] == ["0.076", "-0.329"]
assert [k for k in range(K) if t_npmi[k] < 0] == [7]
assert f"{np.mean(list(t_npmi.values())):.3f}" == "0.251"
# most of a topic's probability lies beyond its top ten words in 18 of the 20 topics (not in 5 and 14)
phi20 = lda.components_ / lda.components_.sum(1, keepdims=True)
mass10 = {k: float(np.sort(phi20[k])[::-1][:10].sum()) for k in range(K)}
assert {k for k in range(K) if mass10[k] >= 0.5} == {5, 14} and sum(m < 0.5 for m in mass10.values()) == 18
# the story training/1000: 35 / 33 / 19 / 12 percent in takeover bids, British companies, stock splits, earnings tables
assert train[i] == "training/1000" and reuters.categories(train[i]) == ["acq"]
assert [int(k) for k in np.argsort(-theta[i])[:4]] == [18, 2, 16, 5]
assert [f"{theta[i, k]:.2f}" for k in (18, 2, 16, 5)] == ["0.35", "0.33", "0.19", "0.12"]
assert f"{np.mean(theta.max(1) > 0.5):.2f}" == "0.71" and f"{np.mean((theta > 0.1).sum(1)):.2f}" == "2.27"
# LSI (Latent Semantic Indexing): the first dimension positive on all 6,855 terms, the other 19 each mixing signs; the
# second dimension's two ends; mean top-ten NPMI 0.097 at the positive ends (scikit-learn's sign convention) and 0.162
# taking the more coherent end of each dimension
Cs = svd.components_
assert Cs.shape == (20, 6855) and (Cs[0] > 0).all()
assert all((c > 0).any() and (c < 0).any() for c in Cs[1:])
assert " ".join(vocab[np.argsort(-Cs[1])[:8]]) == "qtly div record april pay prior dividend sets"
assert " ".join(vocab[np.argsort(Cs[1])[:8]]) == "loss revs profit avg shrs qtr oper mths"
pos_end = [npmi(top(c)) for c in Cs]; neg_end = [npmi(top(-c)) for c in Cs]
assert f"{np.mean(pos_end):.3f}" == "0.097" and f"{np.mean(np.maximum(pos_end, neg_end)):.3f}" == "0.162"

# == usair (Latent Dirichlet Allocation): a word of the "Trade policy" topic that follows acquisition stories.
# Counted in the vectorized training stories above (same tokenization and vocabulary as the model).
usair_docs = np.nonzero(Xtr[:, cv.vocabulary_["usair"]].toarray().ravel())[0]
usair_cats = collections.Counter(c for d in usair_docs for c in reuters.categories(train[d]))
print(f"\nusair: in {len(usair_docs)} training stories; labeled acq {usair_cats['acq']}, earn {usair_cats['earn']}, trade {usair_cats['trade']}")
assert len(usair_docs) == 43 and usair_cats["acq"] == 42 and usair_cats["earn"] == 1 and usair_cats["trade"] == 0
assert "usair" in vocab[top(lda.components_[9])]
