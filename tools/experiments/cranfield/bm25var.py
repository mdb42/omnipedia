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
res = {}
for name, kw in [("RSJ idf (can be negative)", dict(idf_form="rsj")), ("log(N/df) idf", dict(idf_form="plain")), ("no (k1+1) numerator", dict(numer=False)), ("query terms deduplicated", dict(dedup=True))]:
    v = [ap(bm25v(queries[q], **kw), qrels[q]) for q in qids]
    res[name] = (mean(v), mean(v) - mean(base), randtest(base, v))
    print(f"{name:28s} MAP {mean(v):.4f} diff {mean(v)-mean(base):+.4f} p {res[name][2]}")
neg = [t for t in df if df[t] > N / 2]; print("terms with df > N/2:", len(neg), neg[:10])
dup = sum(1 for q in qids if len(set(queries[q])) < len(queries[q])); print("queries with repeated terms", dup)

# Every number the implementing-bm25 page prints from this script (variant table, as printed there).
assert f"{mean(base):.4f}" == "0.3066"
expect = {"RSJ idf (can be negative)": ("0.3020", "-0.0046", "0.048"),
          "log(N/df) idf": ("0.3065", "-0.0001", "0.75"),
          "no (k1+1) numerator": ("0.3066", "0.0000", "1.0"),
          "query terms deduplicated": ("0.3063", "-0.0003", "0.87")}
for name, (m, d, p) in expect.items():
    got = res[name]
    assert f"{got[0]:.4f}" == m and f"{got[1]:.4f}".replace("-0.0000", "0.0000") == d, (name, got)
    assert f"{got[2]:.{len(p.split('.')[1])}f}" == p, (name, got[2])
assert neg == ["flow"] and dup == 66
print("bm25var.py: all asserts passed")
