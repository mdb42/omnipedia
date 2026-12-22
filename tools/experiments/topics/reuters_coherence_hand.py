"""Coherence of two Reuters LDA topics worked by hand, a word-intrusion item, and topic word
probabilities for the figures (library pages Evaluating Topic Models and Latent Dirichlet Allocation).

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

# == Asserts (21 December 2026): the numbers Latent Dirichlet Allocation, Evaluating Topic Models and What Is Topic
# Modeling take from this script, computed from unrounded values and rounded as the pages print them. Silent; they run
# after the JSON is written and change nothing in it.
assert Nd == 7769 and len(vocab) == 6855
# how much of a topic its top ten words hold: median 0.171 (17 percent), range 0.094 ("Currencies and Japan", 9
# percent) to 0.554 ("Earnings tables", 55 percent); under one-half in 18 of the 20 topics
assert f"{np.median(m10):.3f}" == "0.171" and f"{min(m10):.3f}" == "0.094" and f"{max(m10):.3f}" == "0.554"
assert min(topics, key=lambda t: t["mass10"])["words"][0] == "dollar" and max(topics, key=lambda t: t["mass10"])["words"][0] == "loss"
assert [f"{v:.0%}" for v in (np.median(m10), min(m10), max(m10))] == ["17%", "9%", "55%"]
assert sum(m < 0.5 for m in m10) == 18 and sorted(f"{m:.3f}" for m in m10 if m >= 0.5) == ["0.502", "0.554"]
# about 870 words above the uniform probability 1/V in a typical topic (median 871.5)
assert np.median([(phi[k] > 1 / len(vocab)).sum() for k in range(20)]) == 871.5
# "Energy production", led by "oil" at about 0.09, puts under a quarter of its probability on its top ten words
assert f"{oil['mass10']:.3f}" == "0.244" and oil["mass10"] < 0.25
assert oil["words"][0] == "oil" and f"{phi[oil['k']].max():.2f}" == "0.09"


def pair_rows(words):
    """(pair, D(a), D(b), D(a,b), UMass term, PMI, NPMI) for each pair, higher-ranked word first, as worked() prints."""
    rows = []
    for m in range(1, len(words)):
        for l in range(m):
            a, b = words[l], words[m]
            da, db, dab = D(a), D(b), D(a, b)
            pab = dab / Nd
            pmi = math.log(pab / (da / Nd * db / Nd)) if dab else float("-inf")
            rows.append((a, b, da, db, dab, math.log((dab + 1) / da), pmi, pmi / -math.log(pab) if dab else -1.0))
    return rows


# the "Energy production" table, every cell, and its sums
E = pair_rows(oil["words"][:5])
assert [(a, b, da, db, dab, f"{u:.3f}", f"{p:.3f}", f"{n:.3f}") for a, b, da, db, dab, u, p, n in E] == [
    ("oil", "gas", 730, 275, 207, "-1.256", "2.081", "0.574"), ("oil", "energy", 730, 237, 147, "-1.596", "1.887", "0.476"),
    ("gas", "energy", 275, 237, 84, "-1.174", "2.304", "0.509"), ("oil", "reserves", 730, 274, 74, "-2.276", "1.056", "0.227"),
    ("gas", "reserves", 275, 274, 51, "-1.666", "1.660", "0.330"), ("energy", "reserves", 237, 274, 22, "-2.333", "0.968", "0.165"),
    ("oil", "production", 730, 515, 169, "-1.457", "1.251", "0.327"), ("gas", "production", 275, 515, 74, "-1.299", "1.401", "0.301"),
    ("energy", "production", 237, 515, 76, "-1.124", "1.576", "0.341"), ("reserves", "production", 274, 515, 49, "-1.701", "0.992", "0.196")]
assert f"{sum(r[5] for r in E):.2f}" == "-15.88" and f"{np.mean([r[7] for r in E]):.3f}" == "0.344"
# the first row by hand: P(oil) 0.0940, P(gas) 0.0354, P(oil, gas) 0.0266, ratio 8.0, -log P 3.625
assert [f"{v:.4f}" for v in (730 / Nd, 275 / Nd, 207 / Nd)] == ["0.0940", "0.0354", "0.0266"]
assert f"{(207 / Nd) / (730 / Nd * 275 / Nd):.1f}" == "8.0" and f"{-math.log(207 / Nd):.3f}" == "3.625"
assert f"{math.log(208 / 730):.3f}" == "-1.256" and f"{max(r[7] for r in E):.3f}" == "0.574"
# the incoherent topic: document frequencies, the four pairs that never share a story, its sums
I = pair_rows(bad["words"][:5])
assert bad["words"][:5] == ["department", "dutch", "guilders", "credit", "hughes"]
assert {w: D(w) for w in bad["words"][:5]} == {"department": 430, "dutch": 97, "guilders": 37, "credit": 342, "hughes": 19}
assert {frozenset((a, b)) for a, b, *_r in I if _r[2] == 0} == {frozenset(p) for p in [("department", "guilders"),
        ("dutch", "hughes"), ("guilders", "hughes"), ("credit", "hughes")]}
assert f"{sum(r[5] for r in I):.2f}" == "-37.50" and f"{np.mean([r[7] for r in I]):.3f}" == "-0.282"
dg = next(r for r in I if r[:2] == ("dutch", "guilders"))
assert dg[4] == 29 and f"{dg[7]:.3f}" == "0.740" and max(r[7] for r in I) == dg[7] and dg[7] > max(r[7] for r in E)
lowest = min(I, key=lambda r: r[5])
assert lowest[:2] == ("department", "guilders") and f"{lowest[5]:.2f}" == "-6.06" == f"{math.log(1 / 430):.2f}"
# the word-intrusion item: the oil markets topic's top five, 89 candidates, and dividend among them through the
# dividend ("april ...") and stock-split ("stock ...") topics
assert om["words"][:5] == ["oil", "opec", "bpd", "crude", "gulf"] and len(cands) == 89
assert "dividend" in low and {t0 for w, t0 in cands if w == "dividend"} == {"april", "stock"}
# top-ten NPMI by topic: 0.391 and -0.329 for the two worked topics, -0.329 the only negative score, 0.076 the lowest
# of the rest; the incoherent topic is one of the two smallest, each with average weight 2.0%
assert f"{oil['npmi_mean']:.3f}" == "0.391" and f"{bad['npmi_mean']:.3f}" == "-0.329"
assert [t["words"][0] for t in topics if t["npmi_mean"] < 0] == ["department"]
assert f"{min(t['npmi_mean'] for t in topics if t is not bad):.3f}" == "0.076"
assert f"{np.mean([t['npmi_mean'] for t in topics]):.3f}" == "0.251"
small = sorted(topics, key=lambda t: t["share"])[:2]
assert bad in small and [f"{t['share']:.1%}" for t in small] == ["2.0%", "2.0%"] and {t["words"][0] for t in small} == {"department", "china"}
# the pair matrices: every pair of "Energy production" positive; in the incoherent topic 21 of 45 pairs at -1, the
# groups department/credit/bonus/ccc/turkey, hughes/baker/court and dutch/guilders with every within-group pair
# positive, every -1 pair joining two groups, and department with court positive across groups
ME = np.array(oil["npmi10"]); MI = np.array(bad["npmi10"]); iu = np.triu_indices(10, 1)
assert (ME[iu] > 0).all() and ((ME[iu] >= 0.2) & (ME[iu] <= 0.7)).sum() == 42   # most (42 of 45) between 0.2 and 0.7
assert bad["words"][:10] == ["department", "dutch", "guilders", "credit", "hughes", "court", "baker", "bonus", "ccc", "turkey"]
assert int((MI[iu] == -1).sum()) == 21
groups = [{"department", "credit", "bonus", "ccc", "turkey"}, {"hughes", "baker", "court"}, {"dutch", "guilders"}]
gid = {w: g for g, ws in enumerate(groups) for w in ws}
W10 = bad["words"][:10]
within = [(i_, j_) for i_, j_ in zip(*iu) if gid[W10[i_]] == gid[W10[j_]]]
across = [(i_, j_) for i_, j_ in zip(*iu) if gid[W10[i_]] != gid[W10[j_]]]
assert len(within) == 14 and all(MI[i_, j_] > 0 for i_, j_ in within)
assert all(gid[W10[i_]] != gid[W10[j_]] for i_, j_ in zip(*iu) if MI[i_, j_] == -1)
assert len(across) == 31 and sum(MI[i_, j_] == -1 for i_, j_ in across) == 21
assert sum(MI[i_, j_] != -1 for i_, j_ in across) == 10 and sum(MI[i_, j_] > 0 for i_, j_ in across) == 8   # 8 of the 10 other cross-group pairs
assert MI[W10.index("department"), W10.index("court")] > 0 and MI[W10.index("hughes"), W10.index("baker")] > 0
