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

    print('\n== Reference pass (Nov 2026)')
    close = lambda a, b, tol=5e-4: abs(a - b) < tol

    # --- the numbers the bm25f page prints for the X, Y, Z table and the one-title-word example (Dec 2026) ---
    table = {name: (per_field_sum(tf, rel), pseudo_tf(tf, rel), bm25f(tf, rel)) for name, tf, rel in DOCS}
    for name, want in (("X", (8.000, 4.000, 3.385)), ("Y", (3.385, 4.000, 3.385)), ("Z", (8.885, 5.286, 3.586))):
        assert all(f"{g:.3f}" == f"{w:.3f}" for g, w in zip(table[name], want)), (name, table[name])
    assert f"{table['Z'][0] / table['X'][0]:.2f}" == "1.11"                     # "about 11 percent above X"
    assert f"{IDF * sat(4 / B('body', 2.0)):.3f}" == "2.885" and f"{4 / B('body', 2.0):.3f}" == "2.286"
    assert close(sum(W.values()) * (K1 + 1) * IDF, 17.6, 1e-9)                # 8.8 times the IDF of 2
    assert close(per_field_sum({"title": 1, "body": 0}), 6.0, 1e-9)
    assert f"{per_field_sum({'title': 0, 'body': 100}):.3f}" == "4.348"
    assert all(per_field_sum({"title": 0, "body": n}) < W["body"] * IDF * (K1 + 1) for n in range(1, 10001))
    assert f"{per_field_sum({'title': 2, 'body': 0}) - per_field_sum({'title': 1, 'body': 0}):.3f}" == "2.250"
    assert f"{bm25f({'title': 2, 'body': 0}) - bm25f({'title': 1, 'body': 0}):.3f}" == "0.524"
    assert close(per_field_sum({"title": 0, "body": 1}), 2.0, 1e-12)
    assert close(bm25f({"title": 1, "body": 0}), bm25f({"title": 0, "body": 3}), 1e-12)

    # --- No weighted sum of per-field BM25 scores ranks like BM25F (documents W, X, Y) ---
    Wd, Xd, Yd = {"title": 2, "body": 0}, {"title": 1, "body": 1}, {"title": 0, "body": 4}
    print("BM25F: W", round(bm25f(Wd), 3), "X", round(bm25f(Xd), 3), "Y", round(bm25f(Yd), 3))
    assert close(bm25f(Wd), 3.667) and close(bm25f(Xd), 3.385) and close(bm25f(Yd), 3.385)
    assert bm25f(Wd) > bm25f(Xd) and abs(bm25f(Xd) - bm25f(Yd)) < 1e-12
    s = lambda x: IDF * sat(x)                      # one field's BM25 score at average length
    print("per-field scores s(1), s(2), s(4):", round(s(1), 3), round(s(2), 3), round(s(4), 3))
    assert close(s(1), 2.0) and close(s(2), 2.75) and close(s(4), 3.385)
    # a*s_title + c*s_body: Y >= X needs a <= (s(4)-s(1))/s(1) * c; W > X needs a > s(1)/(s(2)-s(1)) * c
    upper, lower = (s(4) - s(1)) / s(1), s(1) / (s(2) - s(1))
    print(f"Y >= X needs a/c <= {upper:.4f}; W > X needs a/c > {lower:.4f}")
    assert close(upper, 0.6923, 5e-5) and close(lower, 2.6667, 5e-5) and upper < lower
    grid = [i / 100 for i in range(0, 2001)]
    ok = [(a, c) for a in grid for c in grid if (a or c)
          and a * s(2) > a * s(1) + c * s(1) and c * s(4) >= a * s(1) + c * s(1) - 1e-12]
    print("weight pairs (a, c) on a 0.01 grid up to 20 that order W > X and Y >= X:", len(ok))
    assert not ok
    # The proof is for one shared saturation. If the body's field score has its own, much larger k1,
    # weights exist: Y level with X needs a = (s_b(4) - s_b(1)) / s_t(1) * c, and W > X then holds.
    s_k = lambda x, k: IDF * x * (k + 1) / (x + k)
    for kb in (1.2, 30, 32, 33, 1000):
        a_ = (s_k(4, kb) - s_k(1, kb)) / s_k(1, K1)          # with c = 1
        Xs, Ys, Ws = a_ * s_k(1, K1) + s_k(1, kb), s_k(4, kb), a_ * s_k(2, K1)
        print(f"   body k1 {kb}: a/c {a_:.3f}  X {Xs:.3f}  Y {Ys:.3f}  W {Ws:.3f}  W > X: {Ws > Xs + 1e-12}")
        assert abs(Xs - Ys) < 1e-12 and (Ws > Xs + 1e-12) == (kb > 32)
    a_ = (s_k(4, 1000) - s_k(1, 1000)) / s_k(1, K1)
    assert close(a_, 2.988) and close(s_k(4, 1000), 7.976) and close(a_ * s_k(2, K1), 8.217)
    # the mixed second difference: zero for any g(title) + h(body), not zero for BM25F
    F = lambda t, b: bm25f({"title": t, "body": b})
    G = lambda t, b: per_field_sum({"title": t, "body": b})
    mixed = F(1, 1) - F(1, 0) - F(0, 1) + F(0, 0)
    print(f"mixed difference: BM25F {mixed:.3f}, per-field sum {G(1, 1) - G(1, 0) - G(0, 1) + G(0, 0):.3f}")
    assert close(mixed, -1.758) and abs(G(1, 1) - G(1, 0) - G(0, 1) + G(0, 0)) < 1e-12
    # The threshold in closed form: with the title's s(1) = 2 and s(2) - s(1) = 0.75, weights exist exactly when
    # s_b(4) > (11/3) s_b(1), and for a BM25 curve with constant k that is 4/(4+k) > (11/3)/(1+k), i.e. k > 32.
    assert close(s(2) - s(1), 0.75, 1e-12) and close(s(1), 2.0, 1e-12)
    for i in range(1, 20001):
        k = i / 100                                                             # k from 0.01 to 200
        weights_exist = (s_k(4, k) - s_k(1, k)) / s(1) > s_k(1, k) / (s(2) - s(1)) + 1e-12
        closed_form = 4 / (4 + k) > (11 / 3) / (1 + k) + 1e-12
        assert weights_exist == closed_form == (k > 32), k
    # Scale invariance: weights and k1 all times c leave every ranking unchanged (with the (k1 + 1) factor every score
    # changes by the same constant (c k1 + 1)/(k1 + 1)).
    def bm25f_scaled(tf, c, rel=None):
        rel = rel or {}
        x = sum(c * W[f] * tf[f] / B(f, rel.get(f, 1.0)) for f in tf)
        return IDF * x * (c * K1 + 1) / (x + c * K1)
    four = [{"title": 2, "body": 0}, {"title": 1, "body": 1}, {"title": 0, "body": 4}, {"title": 1, "body": 4}]
    rels = [None, None, None, {"body": 2.0}]
    for c in (0.5, 2.0, 10.0):
        ratios = [bm25f_scaled(d, c, r) / bm25f(d, r) for d, r in zip(four, rels)]
        assert all(close(q, (c * K1 + 1) / (K1 + 1), 1e-12) for q in ratios), (c, ratios)
    print("closed-form threshold and scale invariance: asserted")
    assert close(F(1, 0), 3.143) and close(F(0, 1), 2.0)

    # --- the site trace: what the rounded average title length gives ---
    for avg in (3.8, 583 / 152, 584 / 152):
        Bt = 0.5 + 0.5 * 1 / avg
        print(f"title of 1 token, average {avg:.4f}: B = {Bt:.4f}, 12/B = {12 / Bt:.2f}")
    # The November snapshot of the index cannot be rebuilt, so the five lines below have no data to test:
    # they check the arithmetic the page displays for the rounded and candidate unrounded averages.
    assert close(12 / (0.5 + 0.5 / 3.8), 19.00, 5e-3)
    assert f"{12 / (0.5 + 0.5 * 152 / 583):.2f}" == "19.04" and f"{12 / (0.5 + 0.5 * 152 / 584):.2f}" == "19.04"
    assert f"{12 / (0.5 + 0.5 * 152 / 582):.2f}" == "19.03" and f"{12 / (0.5 + 0.5 * 152 / 585):.2f}" == "19.05"
    assert f"{583 / 152:.2f}" == "3.84" and f"{584 / 152:.2f}" == "3.84" and f"{0.5 + 0.5 * 152 / 583:.3f}" == "0.630"
    assert close(19.04 + 2.60 + 3.55 + 26.88, 52.07, 1e-9) and close(52.07 / 53.27, 0.977)

    print("\nWorked problems")
    # 1. two title occurrences in a long title, three body occurrences in a short body
    tf1, rel1 = {"title": 2, "body": 3}, {"title": 1.5, "body": 0.5}
    Bt, Bb = B("title", 1.5), B("body", 0.5)
    print(f"1. B_title {Bt}, B_body {Bb}, pseudo tf {pseudo_tf(tf1, rel1):.3f}, BM25F {bm25f(tf1, rel1):.3f}, "
          f"per-field sum {per_field_sum(tf1, rel1):.3f}")
    assert Bt == 1.25 and Bb == 0.625 and close(pseudo_tf(tf1, rel1), 9.6)
    assert close(bm25f(tf1, rel1), 3.911) and close(per_field_sum(tf1, rel1), 11.063)
    assert f"{per_field_sum(tf1, rel1) / bm25f(tf1, rel1):.1f}" == "2.8"          # "about 2.8 times the BM25F score"
    assert f"{per_field_sum(tf1, rel1) / (IDF * (K1 + 1)):.1f}" == "2.5"         # "2.5 times the ceiling of 4.4"
    assert close(W["title"] * IDF * sat(2 / 1.25), 7.543) and close(IDF * sat(3 / 0.625), 3.520)

    # 2. the simple (2004) version equals BM25 on a document with the title copied three times
    def bm25_plain(tf, L, avg, b=0.75):
        return IDF * tf / (tf + K1 * (1 - b + b * L / avg))          # eq. 3.15 form, no (k1 + 1)
    title, body = ["flutter"] + ["x"] * 3, ["flutter"] * 2 + ["y"] * 94
    avg_title, avg_body = 5, 120
    tf_w = 3 * title.count("flutter") + body.count("flutter")
    dl_w, avdl_w = 3 * len(title) + len(body), 3 * avg_title + avg_body
    simple = bm25_plain(tf_w, dl_w, avdl_w)
    copied = title * 3 + body
    replicated = bm25_plain(copied.count("flutter"), len(copied), avdl_w)
    print(f"2. weighted tf {tf_w}, weighted length {dl_w}, weighted average {avdl_w}, "
          f"B {0.25 + 0.75 * dl_w / avdl_w:.2f}, simple BM25F {simple:.3f}, BM25 on the copied document {replicated:.3f}")
    assert (tf_w, dl_w, avdl_w) == (5, 108, 135) and close(1 - 0.75 + 0.75 * dl_w / avdl_w, 0.85, 1e-12)
    assert abs(simple - replicated) < 1e-12 and close(simple, 1.661)

    # 3. the k1 rescaling of Robertson and Zaragoza (2009, eq. 5.1) for those averages
    factor = (3 * avg_title + avg_body) / (avg_title + avg_body)
    print(f"3. factor {factor:.2f}, k1 {K1 * factor:.3f}")
    assert close(factor, 1.08, 1e-12) and close(K1 * factor, 1.296, 1e-12)

    # 4. one occurrence in a title half the average length, in body occurrences
    eq_avg = W["title"] * 1 / B("title", 0.5)
    n_long = eq_avg * B("body", 2.0)
    print(f"4. B_title {B('title', 0.5)}, worth {eq_avg:.0f} occurrences in an average body, "
          f"{n_long:.0f} in a body of twice the average length (B = {B('body', 2.0)})")
    assert B("title", 0.5) == 0.75 and eq_avg == 4 and n_long == 7
    assert close(bm25f({"title": 1, "body": 0}, {"title": 0.5}), bm25f({"title": 0, "body": 7}, {"body": 2.0}), 1e-12)
    assert close(bm25f({"title": 1, "body": 0}, {"title": 0.5}), 3.385)
