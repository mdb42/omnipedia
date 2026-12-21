from cranexp import *
qids = sorted(queries, key=int)
K = 10
def rsj_weights(q, judged_rel, judged_set):
    S = len(judged_rel); w = {}
    for t in set(q):
        if t not in postings: continue
        s = sum(1 for d in judged_rel if d in postings[t])
        w[t] = math.log(((s + .5) / (S - s + .5)) / ((df[t] - s + .5) / (N - df[t] - S + s + .5)))
    return w
def score_with(w):
    sc = collections.defaultdict(float)
    for t, wt in w.items():
        for d in postings[t]: sc[d] += wt
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]
def bm25_w(q, idfw, k1=1.2, b=0.75):
    sc = collections.defaultdict(float)
    for t in q:
        if t not in idfw: continue
        for d, c in postings[t].items():
            sc[d] += idfw[t] * c * (k1 + 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]
def residual(rank, seen): return [d for d in rank if d not in seen]
def resid_qrels(q, seen): return {d: g for d, g in qrels[q].items() if d not in seen}

base_bim, fb_bim, base_bm, fb_bm, base_tf, fb_roc = [], [], [], [], [], []
noRel = 0
noRel_q = []
for q in qids:
    r0 = bim(queries[q]); seen = set(r0[:K]); rel = [d for d in r0[:K] if qrels[q].get(d, 0) > 0]
    if not rel: noRel += 1; noRel_q.append(len(base_bim))
    jq = resid_qrels(q, seen)
    base_bim.append(ap(residual(r0, seen), jq))
    fb_bim.append(ap(residual(score_with(rsj_weights(queries[q], rel, seen)), seen), jq))
    # BM25 with RSJ weight replacing idf
    r1 = bm25(queries[q]); seen1 = set(r1[:K]); rel1 = [d for d in r1[:K] if qrels[q].get(d, 0) > 0]; jq1 = resid_qrels(q, seen1)
    w = rsj_weights(queries[q], rel1, seen1)
    base_bm.append(ap(residual(r1, seen1), jq1)); fb_bm.append(ap(residual(bm25_w(queries[q], w), seen1), jq1))
    # Rocchio on lnc vectors, expanded
    r2 = tfidf(queries[q]); seen2 = set(r2[:K]); jq2 = resid_qrels(q, seen2)
    relD = [d for d in r2[:K] if qrels[q].get(d, 0) > 0]; nonD = [d for d in r2[:K] if qrels[q].get(d, 0) <= 0]
    def vec(d):
        c = collections.Counter(docs[d]); v = {t: (1 + math.log10(x)) for t, x in c.items()}; n = math.sqrt(sum(x*x for x in v.values())); return {t: x / n for t, x in v.items()}
    qtf = collections.Counter(t for t in queries[q] if t in postings)
    qv = {t: (1 + math.log10(c)) * math.log10(N / df[t]) for t, c in qtf.items()}; qn = math.sqrt(sum(x*x for x in qv.values())) or 1; qv = {t: x / qn for t, x in qv.items()}
    new = collections.defaultdict(float)
    for t, x in qv.items(): new[t] += 1.0 * x
    for d in relD:
        for t, x in vec(d).items(): new[t] += 0.75 * x * math.log10(N / df[t]) / len(relD)
    for d in nonD:
        for t, x in vec(d).items(): new[t] -= 0.15 * x * math.log10(N / df[t]) / len(nonD)
    new = {t: x for t, x in new.items() if x > 0}
    sc = collections.defaultdict(float)
    for t, wq in new.items():
        for d, c in postings[t].items(): sc[d] += (1 + math.log10(c)) / lnc_len[d] * wq
    r3 = [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]
    base_tf.append(ap(residual(r2, seen2), jq2)); fb_roc.append(ap(residual(r3, seen2), jq2))
print("queries with no relevant doc in BIM top10:", noRel)
fb_table = {}
for name, a, b in [("BIM -> RSJ feedback", base_bim, fb_bim), ("BM25 -> BM25 with RSJ weights", base_bm, fb_bm), ("TF-IDF -> Rocchio", base_tf, fb_roc)]:
    w = sum(1 for x, y in zip(a, b) if y > x); l = sum(1 for x, y in zip(a, b) if y < x)
    p = randtest(a, b)
    print(f"{name:32s} residual MAP {mean(a):.3f} -> {mean(b):.3f}  wins {w} losses {l}  p {p}")
    fb_table[name] = (f"{mean(a):.3f}", f"{mean(b):.3f}", w, l, p)
# asserts: the residual-collection table of the relevance-feedback article, as printed there
assert noRel == len(noRel_q) == 56
# with no relevant document in the top 10, RSJ reweighting falls back to IDF-like weights: residual AP unchanged
assert all(abs(fb_bim[i] - base_bim[i]) < 1e-12 for i in noRel_q)
assert fb_table == {"BIM -> RSJ feedback": ("0.095", "0.140", 111, 32, 1 / 20001),
                    "BM25 -> BM25 with RSJ weights": ("0.115", "0.157", 133, 59, 1 / 20001),
                    "TF-IDF -> Rocchio": ("0.114", "0.258", 151, 45, 1 / 20001)}, fb_table
assert round(1 / 20001, 5) == 0.00005

# pseudo relevance feedback on BM25: top k assumed relevant, add expansion terms
def prf(q, k=10, nterms=10, weight=0.5):
    r = bm25(q); top = r[:k]
    tf = collections.Counter()
    for d in top:
        c = collections.Counter(docs[d]); L = len(docs[d])
        for t, x in c.items(): tf[t] += x / L
    cand = {t: v * math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5)) for t, v in tf.items()}
    qset = set(q); exp = [t for t, _ in sorted(cand.items(), key=lambda x: -x[1]) if t not in qset][:nterms]
    sc = collections.defaultdict(float)
    def add(terms, wt):
        for t in terms:
            if t not in postings: continue
            idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
            for d, c in postings[t].items():
                sc[d] += wt * idf * c * 2.2 / (c + 1.2 * (0.25 + 0.75 * dlen[d] / avgdl))
    add(q, 1.0); add(exp, weight)
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))], exp
A = [ap(bm25(queries[q]), qrels[q]) for q in qids]
prf_table = {}
for k, nt, wt in [(10, 10, 0.5), (5, 10, 0.5), (10, 20, 0.5), (10, 10, 1.0)]:
    B = [ap(prf(queries[q], k, nt, wt)[0], qrels[q]) for q in qids]
    w = sum(1 for x, y in zip(A, B) if y > x + 1e-9); l = sum(1 for x, y in zip(A, B) if y < x - 1e-9)
    p = randtest(A, B)
    print(f"PRF k={k} terms={nt} w={wt}: MAP {mean(A):.3f} -> {mean(B):.3f} wins {w} losses {l} p {p}")
    prf_table[(k, nt, wt)] = (f"{mean(A):.3f}", f"{mean(B):.3f}", w, l, f"{p:.3f}")
q = "2"; print(" ".join(queries[q]), "->", prf(queries[q])[1])
worst = min(qids, key=lambda q: ap(prf(queries[q])[0], qrels[q]) - ap(bm25(queries[q]), qrels[q]))
print("worst", worst, " ".join(queries[worst]), "->", prf(queries[worst])[1], round(ap(bm25(queries[worst]), qrels[worst]),3), round(ap(prf(queries[worst])[0], qrels[worst]),3), "rel in top10", sum(1 for d in bm25(queries[worst])[:10] if qrels[worst].get(d,0)>0))
# asserts: the four-setting table of the pseudo-relevance-feedback article, its query 2 terms and query 134, as printed there
assert prf_table == {(10, 10, 0.5): ("0.307", "0.324", 128, 91, "0.021"), (5, 10, 0.5): ("0.307", "0.328", 130, 90, "0.002"),
                     (10, 20, 0.5): ("0.307", "0.317", 122, 99, "0.234"), (10, 10, 1.0): ("0.307", "0.316", 108, 111, "0.322")}, prf_table
assert prf(queries["2"])[1] == ["aerodynam", "thermo", "dure", "model", "research", "plant", "angular", "airplan", "wing", "control"]
assert worst == "134" and f"{ap(bm25(queries[worst]), qrels[worst]):.3f}" == "0.524" and f"{ap(prf(queries[worst])[0], qrels[worst]):.3f}" == "0.088"
assert sum(1 for d in bm25(queries[worst])[:10] if qrels[worst].get(d, 0) > 0) == 1
print("all asserts passed")
