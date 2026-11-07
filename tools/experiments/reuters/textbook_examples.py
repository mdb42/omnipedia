"""Worked examples from Manning, Raghavan, and Schütze (2008), ch. 13, recomputed."""
import math
train = [("Chinese Beijing Chinese", "c"), ("Chinese Chinese Shanghai", "c"), ("Chinese Macao", "c"), ("Tokyo Japan Chinese", "j")]
test = "Chinese Chinese Chinese Tokyo Japan"
V = sorted({w for d, _ in train for w in d.split()}); B = len(V)
print("vocabulary", V)
for model in ("multinomial", "bernoulli"):
    scores = {}
    for c in ("c", "j"):
        docs = [d.split() for d, y in train if y == c]; prior = len(docs) / len(train)
        if model == "multinomial":
            toks = [w for d in docs for w in d]
            cond = {w: (toks.count(w) + 1) / (len(toks) + B) for w in V}
            s = prior * math.prod(cond[w] for w in test.split())
            print(model, c, "prior", prior, {w: f"{cond[w]:.4f}" for w in ("Chinese", "Tokyo", "Japan")})
        else:
            cond = {w: (sum(w in d for d in docs) + 1) / (len(docs) + 2) for w in V}
            present = set(test.split())
            s = prior * math.prod(cond[w] if w in present else 1 - cond[w] for w in V)
            print(model, c, "prior", prior, {w: f"{cond[w]:.4f}" for w in V})
        scores[c] = s
    print(model, {c: f"{s:.6f}" for c, s in scores.items()}, "->", max(scores, key=scores.get))

# poultry / export (IIR section 13.5.1)
N11, N10, N01, N00 = 49, 27652, 141, 774106
N = N11 + N10 + N01 + N00
mi = sum(n / N * math.log2(N * n / (a * b)) for n, a, b in
         ((N11, N11 + N10, N11 + N01), (N01, N01 + N00, N11 + N01), (N10, N11 + N10, N10 + N00), (N00, N01 + N00, N10 + N00)))
chi2 = N * (N11 * N00 - N10 * N01) ** 2 / ((N11 + N01) * (N11 + N10) * (N10 + N00) * (N01 + N00))
print("export/poultry N", N, "MI", f"{mi:.7f}", "chi2", f"{chi2:.1f}", "E11", f"{N*(N11+N10)/N*(N11+N01)/N:.2f}")
