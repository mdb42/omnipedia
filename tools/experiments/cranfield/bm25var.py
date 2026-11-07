from cranexp import *
qids = sorted(queries, key=int)
def bm25v(q, idf_form="lucene", numer=True, dedup=False, k1=1.2, b=0.75):
    sc = collections.defaultdict(float)
    terms = list(dict.fromkeys(q)) if dedup else q
    for t in terms:
        if t not in postings: continue
        if idf_form == "lucene": idf = math.log(1 + (N - df[t] + 0.5) / (df[t] + 0.5))
        elif idf_form == "rsj": idf = math.log((N - df[t] + 0.5) / (df[t] + 0.5))
        else: idf = math.log(N / df[t])
        for d, c in postings[t].items():
            sc[d] += idf * c * ((k1 + 1) if numer else 1) / (c + k1 * (1 - b + b * dlen[d] / avgdl))
    return [d for d, _ in sorted(sc.items(), key=lambda x: (-x[1], int(x[0])))]
base = [ap(bm25v(queries[q]), qrels[q]) for q in qids]
print("lucene idf, (k1+1), repeats counted:", round(mean(base), 4))
for name, kw in [("RSJ idf (can be negative)", dict(idf_form="rsj")), ("log(N/df) idf", dict(idf_form="plain")), ("no (k1+1) numerator", dict(numer=False)), ("query terms deduplicated", dict(dedup=True))]:
    v = [ap(bm25v(queries[q], **kw), qrels[q]) for q in qids]
    print(f"{name:28s} MAP {mean(v):.4f} diff {mean(v)-mean(base):+.4f} p {randtest(base, v)}")
neg = [t for t in df if df[t] > N / 2]; print("terms with df > N/2:", len(neg), neg[:10])
dup = sum(1 for q in qids if len(set(queries[q])) < len(queries[q])); print("queries with repeated terms", dup)
