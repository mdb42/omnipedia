from cranexp import *
res = {}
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
    res[term] = dict(df=df.get(term), pi=pi, l1=l1, l2=l2, obs=[obs.get(k, 0) for k in range(7)],
                     one=[round(exp1(k), 1) for k in range(7)], two=[round(exp2(k), 1) for k in range(7)])

# numbers the two-poisson-model page states (rounded as printed there)
f, sh, he, bo = res["flutter"], res["shock"], res["heat"], res["boundari"]
assert [r["df"] for r in (f, sh, he, bo)] == [56, 240, 306, 469]
assert (round(f["pi"], 3), round(f["l1"], 2), round(f["l2"], 3)) == (0.036, 5.48, 0.004)
assert round(100 * f["pi"], 1) == 3.6 and round(f["l1"], 1) == 5.5 and round(1400 * f["pi"]) == 50
assert (round(sh["pi"], 3), round(sh["l1"], 2), round(sh["l2"], 3)) == (0.121, 4.41, 0.063)
assert (round(he["pi"], 3), round(he["l1"], 2), round(he["l2"], 3)) == (0.170, 3.81, 0.065)
assert (round(bo["pi"], 3), round(bo["l1"], 2), round(bo["l2"], 3)) == (0.240, 3.71, 0.144)
assert f["obs"] == [1344, 7, 3, 8, 8, 8, 22]
assert f["one"] == [1144.6, 230.6, 23.2, 1.6, 0.1, 0.0, 0.0]
assert f["two"] == [1344.0, 7.0, 3.2, 5.7, 7.9, 8.6, 23.6]
assert (sh["two"][2], sh["obs"][2]) == (22.3, 38)
assert (bo["two"][3], bo["obs"][3], bo["two"][4], bo["obs"][4]) == (70.4, 83, 65.0, 55)
print("\nall asserts passed")
