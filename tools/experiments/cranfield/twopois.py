from cranexp import *
def pois(k, lam): return math.exp(-lam) * lam ** k / math.factorial(k)
for term in ["flutter", "boundari", "heat", "shock"]:
    tfs = [collections.Counter(docs[d])[term] for d in docs]
    n = len(tfs); lam = sum(tfs) / n
    obs = collections.Counter(min(x, 6) for x in tfs)
    # EM for 2-Poisson mixture
    pi, l1, l2 = 0.1, max(lam * 5, 1.0), lam * 0.3 + 1e-3
    for _ in range(500):
        r = []
        for x in tfs:
            a = pi * pois(x, l1); b = (1 - pi) * pois(x, l2); r.append(a / (a + b))
        pi = sum(r) / n
        l1 = sum(ri * x for ri, x in zip(r, tfs)) / sum(r)
        l2 = sum((1 - ri) * x for ri, x in zip(r, tfs)) / sum(1 - ri for ri in r)
    def exp1(k): return n * (pois(k, lam) if k < 6 else 1 - sum(pois(j, lam) for j in range(6)))
    def exp2(k):
        f = lambda L: pois(k, L) if k < 6 else 1 - sum(pois(j, L) for j in range(6))
        return n * (pi * f(l1) + (1 - pi) * f(l2))
    print(f"\n{term}: df {df.get(term)} mean tf {lam:.3f}  2-Poisson: elite fraction {pi:.3f}, lambda_elite {l1:.2f}, lambda_nonelite {l2:.3f}")
    print(" tf:      " + " ".join(f"{k if k<6 else '6+':>7}" for k in range(7)))
    print(" observed " + " ".join(f"{obs.get(k,0):7d}" for k in range(7)))
    print(" 1-Poisson" + " ".join(f"{exp1(k):7.1f}" for k in range(7)))
    print(" 2-Poisson" + " ".join(f"{exp2(k):7.1f}" for k in range(7)))
