"""Singular values of the Cranfield term-document matrix used in cranfield_lsi.py.

Writes cranfield_singular_values.csv (one value per line, largest first) for the figure in the
Latent Semantic Indexing article. Local only; requires numpy, nltk, and ir_datasets, and
reuses ../cranfield/cranexp.py exactly as cranfield_lsi.py does.
"""
import math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "cranfield"))
from cranexp import docs, df, N

doc_ids = sorted(docs, key=int)
vocab = sorted(df); vi = {t: i for i, t in enumerate(vocab)}
idf = np.array([math.log10(N / df[t]) for t in vocab])


def vec(terms):
    v = np.zeros(len(vocab))
    for t in terms:
        if t in vi: v[vi[t]] += 1
    nz = v > 0
    v[nz] = (1 + np.log10(v[nz])) * idf[nz]
    n = np.linalg.norm(v)
    return v / n if n else v


D = np.array([vec(docs[d]) for d in doc_ids]).T
s = np.linalg.svd(D, compute_uv=False)
print(f"matrix {D.shape}, squared Frobenius norm {np.sum(D ** 2):.1f} (= number of nonzero columns)")
print("largest singular values:", np.round(s[:5], 3), " sigma_100", round(float(s[99]), 3), " sigma_500", round(float(s[499]), 3))
e = np.cumsum(s ** 2) / np.sum(s ** 2)
for k in (1, 10, 50, 100, 200, 300, 500, 800):
    print(f"top {k:4d}: {e[k - 1]:.3f} of the squared Frobenius norm; relative error of C_k {math.sqrt(1 - e[k - 1]):.3f}")
for share in (0.5, 0.9):
    print(f"dimensions needed for {share:.0%}: {int(np.searchsorted(e, share) + 1)}")
with open(os.path.join(HERE, "cranfield_singular_values.csv"), "w") as f:
    f.write("\n".join(f"{x:.6f}" for x in s) + "\n")
