"""pLSA by EM on the five-term example, traced step by step from a fixed start
(library page Probabilistic Latent Semantic Analysis), plus perplexities used in Evaluating Topic Models.

Writes plsa_curves.csv (log-likelihood by iteration for 20 random starts) for the figure script.
Requires numpy. Run: python plsa_trace.py
"""
import os
import numpy as np

np.set_printoptions(precision=4, suppress=True, linewidth=120)
terms = ["ship", "boat", "ocean", "voyage", "trip"]
C = np.array([[1, 0, 1, 0, 0, 0],
              [0, 1, 0, 0, 0, 0],
              [1, 1, 0, 0, 0, 0],
              [1, 0, 0, 1, 1, 0],
              [0, 0, 0, 1, 0, 1]], dtype=float)   # n(d, w), stored terms x documents
M, N = C.shape
K = 2


def loglik(pw_z, pz_d):
    return float((C * np.log(pw_z @ pz_d + 1e-300)).sum())


def em_step(pw_z, pz_d):
    joint = pw_z[:, :, None] * pz_d[None, :, :]                    # w x z x d
    den = joint.sum(1, keepdims=True)
    post = np.divide(joint, den, out=np.zeros_like(joint), where=den > 0)   # P(z | d, w)
    weighted = C[:, None, :] * post
    new_w = weighted.sum(2); new_w /= new_w.sum(0)
    new_d = weighted.sum(0); new_d /= new_d.sum(0)
    return post, weighted, new_w, new_d


def lower_bound(pw_z, pz_d, q):
    """sum n(d,w) sum_z q(z) log(P(w|z)P(z|d)/q(z)), the bound EM maximizes."""
    joint = pw_z[:, :, None] * pz_d[None, :, :]
    m = (C[:, None, :] > 0) & (q > 0)
    return float((C[:, None, :] * np.where(m, q * np.log(np.where(m, joint / np.where(q > 0, q, 1), 1)), 0)).sum())


if __name__ == "__main__":
    pw_z = np.array([[0.30, 0.15], [0.20, 0.15], [0.20, 0.20], [0.15, 0.30], [0.15, 0.20]])
    pz_d = np.full((K, N), 0.5)
    print("start P(w|z):\n", pw_z, "\nstart P(z|d): all 0.5")
    print(f"log-likelihood at start {loglik(pw_z, pz_d):.4f}")
    print("P(w|d) at start:\n", pw_z @ pz_d)
    pairs = [(w, d) for d in range(N) for w in range(M) if C[w, d] > 0]
    hist = [loglik(pw_z, pz_d)]
    for it in range(1, 3):
        post, weighted, nw, nd = em_step(pw_z, pz_d)
        print(f"\n== iteration {it}: E-step, P(z1 | d, w) for each occurrence")
        for w, d in pairs:
            num = pw_z[w] * pz_d[:, d]
            print(f"  d{d + 1} {terms[w]:7s} numerators {num[0]:.4f} {num[1]:.4f}  P(z1|d,w) {post[w, 0, d]:.4f}")
        print("M-step: expected counts by word and topic (sum over d):\n", weighted.sum(2))
        print("new P(w|z):\n", nw)
        print("expected counts by topic and document:\n", weighted.sum(0))
        print("new P(z|d):\n", nd)
        # the bound at the old parameters with q = posterior equals the log-likelihood
        print(f"bound with q = posterior at old parameters: {lower_bound(pw_z, pz_d, post):.4f} (log-likelihood {loglik(pw_z, pz_d):.4f})")
        print(f"bound at new parameters with the same q: {lower_bound(nw, nd, post):.4f}")
        pw_z, pz_d = nw, nd
        print(f"log-likelihood after iteration {it}: {loglik(pw_z, pz_d):.4f}")
        hist.append(loglik(pw_z, pz_d))
    for it in range(3, 201):
        _, _, pw_z, pz_d = em_step(pw_z, pz_d)
        hist.append(loglik(pw_z, pz_d))
    print("\nlog-likelihood by iteration 0..10:", np.round(hist[:11], 4))
    print("iterations 20, 50, 100, 200:", [round(hist[i], 4) for i in (20, 50, 100, 200)])
    print("non-decreasing:", all(b >= a - 1e-12 for a, b in zip(hist, hist[1:])))
    print("final P(w|z):\n", pw_z, "\nfinal P(z|d):\n", pz_d)
    ll = hist[-1]

    print("\n== perplexity of the training words (10 occurrences)")
    n = C.sum()
    print(f"uniform over 5 words: {5:.3f}")
    pw = C.sum(1) / n
    ll_uni = float((C.sum(1) * np.log(pw)).sum())
    print(f"unigram model P(w) = {pw}: log-likelihood {ll_uni:.4f}, perplexity {np.exp(-ll_uni / n):.3f}")
    print(f"pLSA K=2 best fit: log-likelihood {ll:.4f}, perplexity {np.exp(-ll / n):.3f}")
    Pd = C / C.sum(0)
    ll_sat = float((C * np.log(np.where(C > 0, Pd, 1))).sum())
    print(f"each document its own word distribution (K=6): log-likelihood {ll_sat:.4f}, perplexity {np.exp(-ll_sat / n):.3f}")

    print("\n== 20 random starts, 500 iterations each")
    rows = []
    for seed in range(20):
        rng = np.random.default_rng(seed)
        a = rng.random((M, K)); a /= a.sum(0)
        b = rng.random((K, N)); b /= b.sum(0)
        h = [loglik(a, b)]
        for it in range(500):
            _, _, a, b = em_step(a, b)
            h.append(loglik(a, b))
        rows.append(h)
        print(f"seed {seed:2d}: start {h[0]:.3f}  after 5 {h[5]:.3f}  final {h[-1]:.4f}")
    finals = sorted({round(r[-1], 2) for r in rows}, reverse=True)
    print("distinct final values:", finals, " counts:", [sum(round(r[-1], 2) == f for r in rows) for f in finals])
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plsa_curves.csv")
    with open(out, "w") as f:
        f.write("seed," + ",".join(f"it{i}" for i in range(501)) + "\n")
        for seed, h in enumerate(rows):
            f.write(f"{seed}," + ",".join(f"{x:.6f}" for x in h) + "\n")
    print("wrote", out)

    print('\n== Reference pass (Nov 2026)')
    import math
    f3 = lambda v: f"{v:.3f}"
    start_w = np.array([[0.30, 0.15], [0.20, 0.15], [0.20, 0.20], [0.15, 0.30], [0.15, 0.20]])
    start_d = np.full((K, N), 0.5)

    # the M-step maximizes the bound in each block: no other distributions give a larger F for the same q
    rng = np.random.default_rng(2026)
    post1, _, w1, d1 = em_step(start_w, start_d)
    F_star = lower_bound(w1, d1, post1)
    for trial in range(2000):
        a = rng.dirichlet(np.ones(M), size=K).T                 # any P(w|z)
        b = rng.dirichlet(np.ones(K), size=N).T                 # any P(z|d)
        assert lower_bound(a, d1, post1) <= F_star + 1e-12      # block P(w|z), with P(z|d) at its update
        assert lower_bound(w1, b, post1) <= F_star + 1e-12      # block P(z|d), with P(w|z) at its update
        assert lower_bound(a, b, post1) <= F_star + 1e-12
    # the bound never exceeds the log-likelihood, and the E-step makes it tight
    for trial in range(500):
        a = rng.dirichlet(np.ones(M), size=K).T; b = rng.dirichlet(np.ones(K), size=N).T
        q = rng.dirichlet(np.ones(K), size=(M, N)).transpose(0, 2, 1)   # w x z x d, any q_dw
        assert lower_bound(a, b, q) <= loglik(a, b) + 1e-12
        pq = em_step(a, b)[0]
        assert abs(lower_bound(a, b, pq) - loglik(a, b)) < 1e-10
    print(f"M-step is the maximum of the bound in each block (2,000 random alternatives); F* = {F_star:.4f}")
    assert f"{F_star:.3f}" == "-15.397"

    # the four levels reached from 20 random starts, and the solutions at each
    sols = {}
    for seed in range(20):
        r2 = np.random.default_rng(seed)
        a = r2.random((M, K)); a /= a.sum(0)
        b = r2.random((K, N)); b /= b.sum(0)
        for it in range(500):
            _, _, a, b = em_step(a, b)
        o = np.argsort(-a[0]); a, b = a[:, o], b[o]             # topic with more "ship" first
        sols.setdefault(round(loglik(a, b), 2), []).append((seed, a, b))
    levels = sorted(sols, reverse=True)
    assert levels == [-10.55, -11.37, -11.61, -12.14] and [len(sols[l]) for l in levels] == [6, 2, 6, 6]
    for l in levels:
        distinct = []
        for seed, a, b in sols[l]:
            if not any(np.allclose(a, a2, atol=1e-4) and np.allclose(b, b2, atol=1e-4) for a2, b2 in distinct):
                distinct.append((a, b))
        print(f"level {l}: {len(sols[l])} starts, {len(distinct)} distinct solution(s)")
        for a, b in distinct:
            print("   P(w|z) rows:", np.round(a.T, 4).tolist(), " P(z1|d):", np.round(b[0], 4).tolist())
        sols[l] = distinct
    assert [len(sols[l]) for l in levels[:3]] == [1, 1, 1]
    a, b = sols[-11.37][0]
    assert np.allclose(a.T, [[2 / 7, 0, 0, 3 / 7, 2 / 7], [0, 1 / 3, 2 / 3, 0, 0]], atol=1e-6)
    assert np.allclose(b[0], [2 / 3, 0, 1, 1, 1, 1], atol=1e-6)
    a, b = sols[-11.61][0]
    assert np.allclose(a.T, [[1 / 3, 0, 1 / 6, 1 / 2, 0], [0, 1 / 4, 1 / 4, 0, 1 / 2]], atol=1e-6)
    assert np.allclose(b[0], [1, 0, 1, 0.5, 1, 0], atol=1e-6)
    n1214 = len(sols[-12.14])
    print("distinct solutions at -12.14:", n1214)
    assert n1214 == 3
    for a, b in sols[-12.14]:
        assert abs(loglik(a, b) - (-12.136851176488)) < 1e-8
    # every solution found puts each word occurrence wholly in one topic: all posteriors are 0 or 1
    for l in levels:
        for a, b in sols[l]:
            p = em_step(a, b)[0]
            assert np.all((p[C[:, None, :].repeat(K, 1) > 0] < 1e-6) | (p[C[:, None, :].repeat(K, 1) > 0] > 1 - 1e-6))

    # each endpoint is a local maximum as far as random search can tell: no small perturbation raises the likelihood
    r3 = np.random.default_rng(7)
    for l in levels:
        for a, b in sols[l]:
            base = loglik(a, b)
            for eps in (1e-2, 1e-3, 1e-4):
                for trial in range(3000):
                    a2 = (1 - eps) * a + eps * r3.dirichlet(np.ones(M), size=K).T
                    b2 = (1 - eps) * b + eps * r3.dirichlet(np.ones(K), size=N).T
                    assert loglik(a2, b2) <= base + 1e-12
    print("no perturbation of any endpoint raised the log-likelihood (9,000 per endpoint)")
    # the three solutions at the lowest level have exactly the same likelihood, 1/186,624
    for a, b in sols[-12.14]:
        assert abs(math.exp(loglik(a, b)) * 186624 - 1) < 1e-9

    # From a start in which every parameter is positive, EM keeps every parameter positive: the zeros of the
    # limit are approached, not reached. The traced start after 50 iterations, and 200 random positive starts.
    # (In exact arithmetic that holds at every iteration. In double precision the smallest parameters shrink so
    # fast that they underflow to exactly 0.0; the loop records when.)
    a, b = start_w.copy(), start_d.copy()
    first_zero, mins = None, {}
    for it in range(1, 201):
        _, _, a, b = em_step(a, b)
        mins[it] = min(a.min(), b.min())
        if first_zero is None and mins[it] == 0: first_zero = it
    print("smallest parameter by iteration:", {i: f"{mins[i]:.1e}" for i in (5, 10, 15, 20, 30, 50)},
          " first exact 0.0 in double precision at iteration", first_zero)
    assert all(mins[i] > 0 for i in range(1, 15)) and first_zero == 15
    assert f"{mins[5]:.1e}" == "5.5e-04" and 1e-49 < mins[10] < 1e-48
    # the same iterations in exact rational arithmetic stay strictly positive
    from fractions import Fraction as Fr
    Cq = [[Fr(int(v)) for v in row] for row in C]
    aq = [[Fr(str(v)) for v in row] for row in start_w.tolist()]
    bq = [[Fr(1, 2)] * N for _ in range(K)]
    for it in range(6):
        cw = [[Fr(0)] * K for _ in range(M)]; cd = [[Fr(0)] * N for _ in range(K)]
        for w_ in range(M):
            for d_ in range(N):
                if Cq[w_][d_] == 0: continue
                den = sum(aq[w_][k] * bq[k][d_] for k in range(K))
                for k in range(K):
                    share = Cq[w_][d_] * aq[w_][k] * bq[k][d_] / den
                    cw[w_][k] += share; cd[k][d_] += share
        aq = [[cw[w_][k] / sum(cw[x][k] for x in range(M)) for k in range(K)] for w_ in range(M)]
        bq = [[cd[k][d_] / sum(cd[x][d_] for x in range(K)) for d_ in range(N)] for k in range(K)]
        assert all(v > 0 for row in aq for v in row) and all(v > 0 for row in bq for v in row)
    assert np.allclose(np.array(aq, dtype=float), [list(map(float, r)) for r in aq])
    a6, b6 = start_w.copy(), start_d.copy()
    for it in range(6): _, _, a6, b6 = em_step(a6, b6)
    assert np.allclose(np.array([[float(v) for v in r] for r in aq]), a6) and np.allclose(np.array([[float(v) for v in r] for r in bq]), b6)
    r4 = np.random.default_rng(3)
    for trial in range(200):
        a = r4.dirichlet(np.ones(M), size=K).T + 1e-6; a /= a.sum(0)
        b = r4.dirichlet(np.ones(K), size=N).T + 1e-6; b /= b.sum(0)
        _, _, a2, b2 = em_step(a, b)
        assert a2.min() > 0 and b2.min() > 0

    # tempered E-step (Hofmann 1999b, eq. 9) for 'ship' in d3 at iteration 2
    num = w1[0] * d1[:, 2]
    assert [f3(v) for v in num] == ["0.187", "0.042"] and f3(num[0] / num.sum()) == "0.815"
    for beta_t in (1.0, 0.75, 0.5, 0.25):
        t = num ** beta_t
        print(f"tempered posterior, beta = {beta_t}: {t[0] / t.sum():.4f}")
    t = num ** 0.5
    assert f3(t[0] / t.sum()) == "0.677"
    assert [f"{v:.4f}" for v in t] == ["0.4320", "0.2060"] and f"{t.sum():.4f}" == "0.6380" and f3(0.4320 / 0.6380) == "0.677"

    print("-- Worked problems (probabilistic-latent-semantic-analysis)")
    best_w = np.array([[0.4, 0], [0.2, 0], [0.4, 0], [0, 0.6], [0, 0.4]])
    best_d = np.array([[2 / 3, 1, 1, 0, 0, 0], [1 / 3, 0, 0, 1, 1, 1]])
    assert np.allclose(pw_z, best_w, atol=1e-6) and np.allclose(pz_d, best_d, atol=1e-6)   # the fixed start's limit
    # Problem 1: the best solution is a fixed point of EM, and its log-likelihood by hand
    _, wt, w2, d2 = em_step(best_w, best_d)
    assert np.allclose(w2, best_w) and np.allclose(d2, best_d)
    assert np.allclose(wt.sum(2), [[2, 0], [1, 0], [2, 0], [0, 3], [0, 2]])
    Pwd = best_w @ best_d
    per_doc = (C * np.log(np.where(C > 0, Pwd, 1))).sum(0)
    print("P(w|d1):", np.round(Pwd[:, 0], 4), " per-document log-likelihoods:", np.round(per_doc, 4), " total:", round(per_doc.sum(), 4))
    assert [f3(v) for v in Pwd[:, 0]] == ["0.267", "0.133", "0.267", "0.200", "0.133"]
    assert [f3(v) for v in per_doc] == ["-4.253", "-2.526", "-0.916", "-1.427", "-0.511", "-0.916"]
    assert f3(per_doc.sum()) == "-10.549" and abs(per_doc.sum() - loglik(best_w, best_d)) < 1e-12
    assert f3(2 * math.log(4 / 15) + math.log(0.2)) == "-4.253"
    # Problem 2: folding in the new document 'boat trip' with the topics fixed
    for pi0 in (0.1, 0.5, 0.9):
        pi = np.array([pi0, 1 - pi0])
        post_b = best_w[1] * pi / (best_w[1] * pi).sum()        # boat
        post_t = best_w[4] * pi / (best_w[4] * pi).sum()        # trip
        assert np.allclose(post_b, [1, 0]) and np.allclose(post_t, [0, 1])
        assert np.allclose((post_b + post_t) / 2, [0.5, 0.5])
    L = lambda p: math.log(0.2 * p) + math.log(0.4 * (1 - p))
    assert all(L(0.5) >= L(p) for p in np.linspace(0.001, 0.999, 999))
    print(f"fold-in of 'boat trip': mixture (0.5, 0.5), log-likelihood {L(0.5):.4f}, P(w|d) = {np.round(best_w @ [0.5, 0.5], 3)}")
    assert f3(L(0.5)) == "-3.912" and np.allclose(best_w @ [0.5, 0.5], [0.2, 0.1, 0.2, 0.3, 0.2])
    # Problem 3: parameter counts
    n_par = lambda k_, m_, n_: (k_ * (m_ - 1), n_ * (k_ - 1), k_ * (m_ - 1) + n_ * (k_ - 1))
    assert n_par(K, M, N) == (8, 6, 14)                         # from the shape of the six-document matrix
    # Reuters: the page's formula applied to the sizes it quotes (arithmetic, not recomputed from the corpus)
    assert n_par(20, 6855, 7769) == (137080, 147611, 284691) and n_par(20, 6855, 2 * 7769) == (137080, 295222, 432302)
    # Problem 4: a start with identical topics and identical mixtures never moves
    uni = C.sum(1) / C.sum()
    for p in (0.5, 0.3):
        a = np.stack([uni, uni], 1); b = np.vstack([np.full(N, p), np.full(N, 1 - p)])
        pst, _, a2, b2 = em_step(a, b)
        assert np.allclose(a2, a) and np.allclose(b2, b)
        assert np.allclose(pst[:, 0, :], p)
        assert f3(loglik(a, b)) == "-15.571"
    print("identical topics and mixtures are a fixed point of EM at log-likelihood", round(loglik(a, b), 4))

    print("-- Worked problems (evaluating-topic-models)")
    # Problem 1: document completion by hand with the best pLSA fit
    for first in ("ship",):
        w_i = terms.index(first)
        pi = np.array([0.5, 0.5])
        for it in range(50):
            pst = best_w[w_i] * pi / (best_w[w_i] * pi).sum(); pi = pst
        assert np.allclose(pi, [1, 0])
    p_boat, p_trip = float(best_w[1] @ pi), float(best_w[4] @ pi)
    print(f"mixture inferred from 'ship': {pi}; P(boat) = {p_boat}, perplexity {1 / p_boat}; P(trip) = {p_trip}")
    assert p_boat == 0.2 and 1 / p_boat == 5 and p_trip == 0
    # Problems 2 to 4 check the ARITHMETIC of figures the page prints (document frequencies and perplexities from
    # the Reuters scripts, and an invented panel). They do not recompute those figures from the corpus.
    # Problem 2: one pair of the incoherent topic by hand (document frequencies from reuters_coherence_hand.py)
    Nd, d_dutch, d_guild, d_both = 7769, 97, 37, 29
    pmi = math.log((d_both / Nd) / ((d_dutch / Nd) * (d_guild / Nd)))
    npmi = pmi / -math.log(d_both / Nd)
    um = math.log((d_both + 1) / d_dutch)
    print(f"dutch, guilders: ratio {(d_both * Nd) / (d_dutch * d_guild):.2f}, PMI {pmi:.3f}, -log P {-math.log(d_both / Nd):.3f}, NPMI {npmi:.3f}, UMass {um:.3f}")
    assert f"{(d_both * Nd) / (d_dutch * d_guild):.1f}" == "62.8" and f3(pmi) == "4.140" and f3(-math.log(d_both / Nd)) == "5.591"
    assert f3(npmi) == "0.740" and f3(um) == "-1.174" and f"{math.log(1 / 430):.2f}" == "-6.06"
    assert [f"{v:.5f}" for v in (d_dutch / Nd, d_guild / Nd, d_both / Nd)] == ["0.01249", "0.00476", "0.00373"]
    # first row of the page's table, for the corrected column heading: D(w_j) = 730 is 'oil', the higher-ranked word
    assert f3(math.log(208 / 730)) == "-1.256" and f3(math.log(208 / 275)) == "-0.279"
    # Problem 3: model precision and topic log odds for a hypothetical panel of eight readers
    mp = 6 / 8
    tlo = (6 * 0 + 2 * (math.log(0.002) - math.log(0.19))) / 8
    print(f"hypothetical panel: model precision {mp}, one wrong choice {math.log(0.002) - math.log(0.19):.3f}, topic log odds {tlo:.3f}")
    assert mp == 0.75 and f3(math.log(0.002) - math.log(0.19)) == "-4.554" and f3(tlo) == "-1.138"
    # Problem 4: perplexity back to log-probabilities (figures printed in the page's Reuters table)
    print(f"log 1174 = {math.log(1174):.4f}, log 2238 = {math.log(2238):.4f}, total {-78587 * math.log(1174):.0f}, ratio {2238 / 1174:.3f}")
    assert f3(math.log(1174)) == "7.068" and f3(math.log(2238)) == "7.713" and f3(math.log(6855)) == "8.833"
    assert round(-78587 * math.log(1174), -2) == -555500 and f"{2238 / 1174:.2f}" == "1.91" and f3(7.713 - 7.068) == "0.645"
    print("all reference-pass checks passed")

    # == Asserts (21 December 2026): the hand trace and the toy perplexities as Probabilistic Latent Semantic Analysis
    # and Evaluating Topic Models print them, from unrounded values. Silent.
    f4 = lambda v: f"{v:.4f}"
    assert [f3(v) for v in start_w @ start_d[:, 0]] == ["0.225", "0.175", "0.200", "0.225", "0.175"]
    assert f3(loglik(start_w, start_d)) == "-15.906"
    # iteration 1: the posteriors by word, the new topics, mixtures and totals, the bound and the log-likelihood
    p1, wt1, w1_, d1_ = em_step(start_w, start_d)
    assert all(np.allclose(p1[w, 0, C[w] > 0], p1[w, 0, np.argmax(C[w] > 0)]) for w in range(M))   # same in every document
    assert [f3(p1[w, 0, np.argmax(C[w] > 0)]) for w in range(M)] == ["0.667", "0.571", "0.500", "0.333", "0.429"]
    assert [f3(v) for v in wt1.sum(2)[0]] == ["1.333", "0.667"] and [f"{v:.1f}" for v in wt1.sum(2)[3]] == ["1.0", "2.0"]
    assert [f3(v) for v in wt1.sum((0, 2))] == ["4.762", "5.238"]
    assert [f3(v) for v in w1_[:, 0]] == ["0.280", "0.120", "0.210", "0.210", "0.180"]
    assert [f3(v) for v in w1_[:, 1]] == ["0.127", "0.082", "0.191", "0.382", "0.218"]
    assert [f3(v) for v in d1_[0]] == ["0.500", "0.536", "0.667", "0.381", "0.333", "0.429"]
    assert f3(lower_bound(start_w, start_d, p1)) == "-15.906" and f3(lower_bound(w1_, d1_, p1)) == "-15.397"
    assert f3(loglik(w1_, d1_)) == "-15.242"
    # iteration 2: the ten posteriors (ocean 0.559 in d2 beside boat, 0.524 in d1 beside voyage), the M-step, -14.678
    p2, _, w2_, d2_ = em_step(w1_, d1_)
    it2 = {(terms[w], d + 1): f3(p2[w, 0, d]) for d in range(N) for w in range(M) if C[w, d] > 0}
    assert it2 == {("ship", 1): "0.688", ("ocean", 1): "0.524", ("voyage", 1): "0.355", ("boat", 2): "0.629",
                   ("ocean", 2): "0.559", ("ship", 3): "0.815", ("voyage", 4): "0.253", ("trip", 4): "0.337",
                   ("voyage", 5): "0.216", ("trip", 6): "0.382"}
    assert [f3(v) for v in w2_[:, 0]] == ["0.316", "0.132", "0.228", "0.173", "0.151"]
    assert [f3(v) for v in w2_[:, 1]] == ["0.095", "0.071", "0.175", "0.415", "0.244"]
    assert [f3(v) for v in d2_[0]] == ["0.522", "0.594", "0.815", "0.295", "0.216", "0.382"]
    assert d2_[0, 2] == p2[0, 0, 2] and f3(loglik(w2_, d2_)) == "-14.678"
    # the rest of the run: iterations 0 to 10, settled at -10.549 by iteration 50
    assert [f3(v) for v in hist[:11]] == ["-15.906", "-15.242", "-14.678", "-13.571", "-12.050", "-10.970", "-10.650",
                                         "-10.589", "-10.571", "-10.563", "-10.558"]
    assert f3(hist[50]) == "-10.549" and all(f3(v) == "-10.549" for v in hist[50:])
    # perplexities of the ten training words: uniform 5, unigram 4.745 (-15.571), pLSA 2.872 (-10.549), each document
    # its own distribution 1.835 (-6.068)
    assert n == 10 and np.allclose(pw, [0.2, 0.1, 0.2, 0.3, 0.2])
    assert f3(ll_uni) == "-15.571" and f3(np.exp(-ll_uni / n)) == "4.745"
    assert f3(ll) == "-10.549" and f3(np.exp(-ll / n)) == "2.872"
    assert f3(ll_sat) == "-6.068" and f3(np.exp(-ll_sat / n)) == "1.835"
    assert np.exp(-ll_sat / n) < np.exp(-ll / n) < np.exp(-ll_uni / n) < 5
