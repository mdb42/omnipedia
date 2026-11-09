"""The two-field worked example of the bm25f article: title weight 3 and b 0.5, body weight 1 and
b 0.75, k1 = 1.2, a term with IDF 2.0. Checks the article's table and prints the comparisons the
text makes (maximum contributions, how many body occurrences one title occurrence is worth).
Imported by tools/figures/bm25f.py.

Run: python tools/experiments/search/bm25f_example.py
"""
K1, IDF = 1.2, 2.0
W = {"title": 3.0, "body": 1.0}
BF = {"title": 0.5, "body": 0.75}


def B(field, rel_len):
    """Length normalizer of a field whose length is rel_len times the field's average."""
    return 1 - BF[field] + BF[field] * rel_len


def sat(x):
    return x * (K1 + 1) / (x + K1)


def per_field_sum(tf, rel=None):
    rel = rel or {}
    return sum(W[f] * IDF * sat(tf[f] / B(f, rel.get(f, 1.0))) for f in tf)


def pseudo_tf(tf, rel=None):
    rel = rel or {}
    return sum(W[f] * tf[f] / B(f, rel.get(f, 1.0)) for f in tf)


def bm25f(tf, rel=None):
    return IDF * sat(pseudo_tf(tf, rel))


DOCS = [("X", {"title": 1, "body": 1}, None),
        ("Y", {"title": 0, "body": 4}, None),
        ("Z", {"title": 1, "body": 4}, {"body": 2.0})]

if __name__ == "__main__":
    for name, tf, rel in DOCS:
        print(f"{name}: sum {per_field_sum(tf, rel):.3f}  pseudo tf {pseudo_tf(tf, rel):.3f}  BM25F {bm25f(tf, rel):.3f}")
    print("max per-field sum", sum(W.values()) * (K1 + 1) * IDF, "max BM25F", (K1 + 1) * IDF)
    one_title = per_field_sum({"title": 1, "body": 0})
    print(f"one title occurrence, per-field sum: {one_title:.3f}; body alone can reach at most "
          f"{W['body'] * IDF * (K1 + 1):.3f}")
    for n in (1, 2, 3, 5, 10, 100):
        print(f"  body tf {n}: per-field {per_field_sum({'title': 0, 'body': n}):.3f}  BM25F {bm25f({'title': 0, 'body': n}):.3f}")
    print(f"one title occurrence, BM25F: {bm25f({'title': 1, 'body': 0}):.3f} = three body occurrences "
          f"{bm25f({'title': 0, 'body': 3}):.3f}")
    # a second title occurrence on top of the first, in each method
    for m, f in (("per-field", per_field_sum), ("BM25F", bm25f)):
        print(f"  {m}: title 1 -> 2 adds {f({'title': 2, 'body': 0}) - f({'title': 1, 'body': 0}):.3f}; "
              f"body 0 -> 1 with title 1 adds {f({'title': 1, 'body': 1}) - f({'title': 1, 'body': 0}):.3f}")
