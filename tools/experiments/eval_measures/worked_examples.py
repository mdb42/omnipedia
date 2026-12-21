"""Every number in the worked examples of the Retrieval Evaluation measure articles:
precision-and-recall, ranked-retrieval-evaluation, mean-average-precision, ndcg,
implementing-evaluation-measures. Run with any Python 3; prints sections per article and
asserts the values the articles state (rounded to 3 decimals unless noted).

    python worked_examples.py
"""
import itertools
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measures import (read_qrels, read_run, evaluate, precision_at, average_precision, ndcg_at,  # noqa: E402
                      pr_points, interpolated, ap_list, r_precision, f_beta, dcg, ndcg_list)

ROOT = Path(__file__).resolve().parents[3]
LEVELS = [i / 10 for i in range(11)]


def r3(x):
    return f"{x:.3f}"


def check(name, got, want, tol=5e-4):
    ok = abs(got - want) <= tol
    print(f"  {'ok ' if ok else 'BAD'} {name}: {got:.4f} (article {want})")
    if not ok:
        raise SystemExit(f"mismatch in {name}")


# The running example: query 1, 10 results, 5 relevant documents, relevant at ranks 1, 3, 6, 9.
Q1 = [1, 0, 1, 0, 0, 1, 0, 0, 1, 0]
R1 = 5
# Query 2: 3 relevant documents, retrieved at ranks 2, 5 and 8 of 10.
Q2 = [0, 1, 0, 0, 1, 0, 0, 1, 0, 0]
R2 = 3


def precision_and_recall():
    print("\n== precision-and-recall ==")
    TP, FP, FN, N = 16, 24, 4, 10000
    TN = N - TP - FP - FN
    P, R = TP / (TP + FP), TP / (TP + FN)
    print("TN", TN, "P", P, "R", R, "accuracy", (TP + TN) / N, "accuracy of retrieving nothing", (N - 20) / N)
    for b in (1, 0.5, 2):
        print(f"  F_{b} = {f_beta(P, R, b):.4f}   count form = {(1 + b*b) * TP / ((1 + b*b) * TP + b*b * FN + FP):.4f}")
    check("F1 = 2TP/(2TP+FP+FN)", 2 * TP / (2 * TP + FP + FN), 0.533)
    # alpha form equals beta form
    for a in (0.2, 0.5, 0.8):
        b2 = (1 - a) / a
        lhs = 1 / (a / P + (1 - a) / R)
        rhs = (b2 + 1) * P * R / (b2 * P + R)
        assert abs(lhs - rhs) < 1e-12
        print(f"  alpha={a}: beta={math.sqrt(b2):.3f}  alpha form {lhs:.4f}  beta form {rhs:.4f}")
    check("alpha 0.2 gives F_2", 1 / (0.2 / P + 0.8 / R), 0.667)
    check("alpha 0.8 gives F_0.5", 1 / (0.8 / P + 0.2 / R), 0.444)
    # the thesis student's six Arctic documents (what-is-information-retrieval): B, C, D serve the need
    for name, p, r in (("AND (A, B)", 1 / 2, 1 / 3), ("OR (A, B, C, E, F)", 2 / 5, 2 / 3)):
        print(f"  Arctic {name}: P {p:.3f} R {r:.3f} F1 {f_beta(p, r):.3f} F0.5 {f_beta(p, r, 0.5):.3f}")
    check("Arctic AND F1", f_beta(1 / 2, 1 / 3), 0.400)
    check("Arctic OR F1", f_beta(2 / 5, 2 / 3), 0.500)
    # means of P and R
    print("  means: system           P      R      arith  geom   harm(F1)")
    for name, p, r in [("example", 0.4, 0.8), ("balanced", 0.5, 0.5), ("retrieve all", 0.002, 1.0),
                       ("one result, relevant", 1.0, 0.05), ("lopsided", 0.9, 0.1)]:
        print(f"  {name:22s} {p:.3f}  {r:.3f}  {(p+r)/2:.3f}  {math.sqrt(p*r):.3f}  {f_beta(p, r):.3f}")
    # the beta derivation: dF/dP = dF/dR exactly where R/P = beta
    for beta in (0.5, 1, 2):
        P0 = 0.3
        R0 = beta * P0
        h = 1e-7
        dP = (f_beta(P0 + h, R0, beta) - f_beta(P0 - h, R0, beta)) / (2 * h)
        dR = (f_beta(P0, R0 + h, beta) - f_beta(P0, R0 - h, beta)) / (2 * h)
        print(f"  beta={beta}: at P={P0}, R={R0:.2f}: dF/dP={dP:.5f} dF/dR={dR:.5f}")
        assert abs(dP - dR) < 1e-6
    # averaging over two queries: macro (mean of per-query values) and micro (pooled counts)
    qs = [(16, 24, 4), (1, 9, 1)]
    per = [(tp / (tp + fp), tp / (tp + fn)) for tp, fp, fn in qs]
    for (tp, fp, fn), (p, r) in zip(qs, per):
        print(f"  query TP={tp} FP={fp} FN={fn}: P {p:.3f} R {r:.3f} F1 {f_beta(p, r):.3f}")
    mP = sum(p for p, _ in per) / 2; mR = sum(r for _, r in per) / 2
    mF = sum(f_beta(p, r) for p, r in per) / 2
    TP = sum(q[0] for q in qs); FP = sum(q[1] for q in qs); FN = sum(q[2] for q in qs)
    print(f"  macro: P {mP:.3f} R {mR:.3f} mean F1 {mF:.3f} F1(macro P, macro R) {f_beta(mP, mR):.3f}")
    print(f"  micro: P {TP/(TP+FP):.3f} R {TP/(TP+FN):.3f} F1 {f_beta(TP/(TP+FP), TP/(TP+FN)):.3f}")
    # F_beta = c contours: (P - a)(R - b) = ab; ends of the F2 = 0.5 contour inside the square; vertex on R = beta P
    for beta, cval in ((2, 0.5), (0.5, 0.5), (1, 0.5)):
        b2 = beta * beta; a = cval / (1 + b2); b = cval * b2 / (1 + b2)
        p_at_r1 = a * 1 / (1 - b) if b < 1 else float('nan')   # R = 1: (P - a)(1 - b) = ab
        r_at_p1 = b / (1 - a)                                      # P = 1
        vp, vr = a + math.sqrt(a * b), b + math.sqrt(a * b)
        print(f"  F_{beta} = {cval}: P at R=1 {p_at_r1:.4f}, R at P=1 {r_at_p1:.4f}, vertex ({vp:.4f}, {vr:.4f}) ratio {vr/vp:.4f}")
        assert abs(f_beta(p_at_r1, 1, beta) - cval) < 1e-12 and abs(f_beta(1, r_at_p1, beta) - cval) < 1e-12
        assert abs(f_beta(vp, vr, beta) - cval) < 1e-12 and abs(vr / vp - beta) < 1e-12
    # F1 contour: on F1 = 0.5 the (P, R) pairs
    for p in (0.3, 0.5, 1.0):
        r = 0.5 * p / (2 * p - 0.5) if 2 * p > 0.5 else float('inf')
        print(f"  F1=0.5 needs R={r:.3f} when P={p}")


def ranked():
    print("\n== ranked-retrieval-evaluation ==")
    pts = pr_points(Q1, R1)
    print("  k rel hits P@k R@k  interp(at this point's recall)  running max from the bottom")
    run_max = [0.0] * len(pts)
    m = 0.0
    for i in range(len(pts) - 1, -1, -1):
        m = max(m, pts[i][2]); run_max[i] = m
    for (k, h, p, r), rel, mx in zip(pts, Q1, run_max):
        print(f"  {k:2d} {'R' if rel else 'N'} {h} {p:.3f} {r:.1f} max(P@j, j>={k}) = {mx:.3f}")
    ip = interpolated(Q1, R1, LEVELS)
    print("  11-point:", [r3(x) for x in ip], "mean", r3(sum(ip) / 11))
    check("11-point average", sum(ip) / 11, 0.566)
    check("R-precision", r_precision(Q1, R1), 0.4)
    # where P@k = R@k
    print("  ranks with P@k == R@k:", [k for k, h, p, r in pts if abs(p - r) < 1e-12])
    # MRR example across queries
    firsts = [1, 2, 5, None]
    rr = [1 / f if f else 0 for f in firsts]
    print("  reciprocal ranks", rr, "MRR", sum(rr) / len(rr), "harmonic mean rank of the found",
          3 / sum(1 / f for f in firsts if f))
    check("MRR four queries", sum(rr) / 4, 0.425)
    # second query PR points (for the implementing article)
    print("  Q2 points", [(k, r3(p), r3(r)) for k, h, p, r in pr_points(Q2, R2)])
    print("  Q2 11-point textbook", [r3(x) for x in interpolated(Q2, R2, LEVELS)])


def map_article():
    print("\n== mean-average-precision ==")
    pts = pr_points(Q1, R1)
    contrib = [(k, p, p / R1) for (k, h, p, r), rel in zip(pts, Q1) if rel]
    for k, p, c in contrib:
        print(f"  rank {k}: P={p:.4f} contributes P/R = {c:.4f}")
    check("AP q1", ap_list(Q1, R1), 0.522)
    check("AP q1 divided by retrieved", sum(p for _, p, _ in contrib) / 4, 0.653)
    check("AP q2", ap_list(Q2, R2), 0.425)
    check("MAP", (ap_list(Q1, R1) + ap_list(Q2, R2)) / 2, 0.474)
    # area under the step function P(r) over recall: sum over relevant docs of P * (1/R)
    area = sum(p * (1 / R1) for _, p, _ in contrib)
    print("  area of rectangles", r3(area))
    # swaps
    s23 = Q1[:]; s23[1], s23[2] = s23[2], s23[1]
    s910 = Q1[:]; s910[8], s910[9] = s910[9], s910[8]
    check("swap 2,3", ap_list(s23, R1), 0.589)
    check("swap 9,10", ap_list(s910, R1), 0.513)
    # moving each relevant document up by one place: the change in AP
    print("  effect of moving one relevant document up one rank:")
    for k in [3, 6, 9]:
        q = Q1[:]; q[k - 2], q[k - 1] = q[k - 1], q[k - 2]
        print(f"    from {k} to {k-1}: AP {ap_list(q, R1):.4f} (change {ap_list(q, R1) - ap_list(Q1, R1):+.4f})")
    # the missing fifth relevant document found at rank 11..20, or 1000
    for k in (11, 20, 100, 1000):
        q = Q1 + [0] * (k - 11) + [1]
        print(f"    5th relevant at rank {k}: AP {ap_list(q, R1):.4f}")
    # Robertson's interpretation: expected precision at a random relevant document
    print("  Robertson: mean over the 5 relevant docs of P at its rank (0 if missing) =",
          r3(sum([p for _, p, _ in contrib] + [0]) / 5))
    # GMAP table
    A = [0.40, 0.40, 0.40, 0.02]; B = [0.38, 0.38, 0.38, 0.20]
    gm = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs))
    print("  MAP/GMAP A", r3(sum(A) / 4), r3(gm(A)), "B", r3(sum(B) / 4), r3(gm(B)))
    # AP if an unjudged document at rank 2 were actually relevant (R becomes 6)
    q = Q1[:]; q[1] = 1
    print("  if rank 2 were a sixth relevant doc: AP", r3(ap_list(q, 6)))


def ndcg_article():
    print("\n== ndcg ==")
    sys_g = [3, 2, 3, 0, 1, 2]
    pool = [3, 2, 3, 0, 1, 2]
    ideal = sorted(pool, reverse=True)
    print("  rank disc  sys  lin   exp   | ideal lin   exp  | cumulative DCG lin, IDCG lin, nDCG@k lin; exp")
    cd = ci = cde = cie = 0.0
    for i, (g, gi) in enumerate(zip(sys_g, ideal), 1):
        d = 1 / math.log2(i + 1)
        cd += g * d; ci += gi * d; cde += (2 ** g - 1) * d; cie += (2 ** gi - 1) * d
        print(f"  {i}  {d:.3f}  {g}  {g*d:.3f} {(2**g-1)*d:.3f} | {gi}  {gi*d:.3f} {(2**gi-1)*d:.3f} | "
              f"{cd:.3f} {ci:.3f} {cd/ci:.3f} ; {cde:.3f} {cie:.3f} {cde/cie:.3f}")
    check("DCG lin", dcg(sys_g), 6.861)
    check("DCG exp", dcg(sys_g, gain='exp'), 13.848)
    check("IDCG lin", dcg(ideal), 7.141)
    check("IDCG exp", dcg(ideal, gain='exp'), 14.595)
    check("nDCG lin", ndcg_list(sys_g, pool), 0.961)
    check("nDCG exp", ndcg_list(sys_g, pool, gain='exp'), 0.949)
    print("  discount at rank 10:", r3(1 / math.log2(11)))
    # discount variants
    print("  discount variants, nDCG@6 linear / exponential:")
    for name, disc in [("log2(i+1)", 'log2'), ("ln(i+1)", ('log', math.e)), ("log10(i+1)", ('log', 10)),
                       ("JK b=2", ('jk', 2)), ("JK b=10", ('jk', 10))]:
        print(f"    {name:12s} DCG {dcg(sys_g, discount=disc):.3f} IDCG {dcg(ideal, discount=disc):.3f} "
              f"nDCG {ndcg_list(sys_g, pool, discount=disc):.3f} / {ndcg_list(sys_g, pool, gain='exp', discount=disc):.3f}")
    # Jarvelin and Kekalainen (2002), section 2.2: G' = 3,2,3,0,0,1,2,2,3,0 with b = 2 gives
    # DCG' = 3, 5, 6.89, 6.89, 6.89, 7.28, 7.99, 8.66, 9.61, 9.61
    G = [3, 2, 3, 0, 0, 1, 2, 2, 3, 0]
    jk = [round(dcg(G, k, discount=('jk', 2)), 2) for k in range(1, 11)]
    print("  JK 2002 example DCG' with b=2:", jk)
    assert jk == [3, 5, 6.89, 6.89, 6.89, 7.28, 7.99, 8.66, 9.61, 9.61]
    # base invariance check
    assert abs(ndcg_list(sys_g, pool, discount=('log', 10)) - ndcg_list(sys_g, pool)) < 1e-12
    # Linear vs exponential gain disagreeing: two rankings of the same pool
    X = [3, 0, 0, 2, 2, 1]
    Y = [2, 2, 1, 3, 0, 0]
    for nm, rk in (("X", X), ("Y", Y)):
        print(f"  ranking {nm} {rk}: nDCG@6 lin {ndcg_list(rk, pool):.3f} exp {ndcg_list(rk, pool, gain='exp'):.3f}"
              f"  nDCG@3 lin {ndcg_list(rk, pool, 3):.3f} exp {ndcg_list(rk, pool, 3, gain='exp'):.3f}"
              f"  DCG@2 lin {dcg(rk, 2):.3f} exp {dcg(rk, 2, gain='exp'):.3f}")
    # Binary AP vs graded nDCG disagreeing
    U = [1, 1, 1, 3, 0, 0]  # three marginal documents first, the highly relevant one fourth
    V = [3, 0, 1, 1, 1, 0]
    pool2 = [3, 1, 1, 1, 0, 0]
    for nm, rk in (("U", U), ("V", V)):
        b = [1 if g > 0 else 0 for g in rk]
        print(f"  ranking {nm} {rk}: AP {ap_list(b, 4):.3f}  P@3 {sum(b[:3])/3:.3f}  nDCG@6 lin {ndcg_list(rk, pool2):.3f}"
              f" exp {ndcg_list(rk, pool2, gain='exp'):.3f}")
    # ideal from the retrieved documents only
    pool3 = [3, 3, 2, 1, 0, 0]
    ret = [1, 0]
    print("  retrieved grades [1, 0]: nDCG@2 correct", r3(ndcg_list(ret, pool3, 2)),
          "ideal-from-retrieved", r3(ndcg_list(ret, ret, 2)))
    # graded relevance and which ranking is ideal under each gain: count permutations where the
    # two gains order a pair of rankings differently
    perms = sorted(set(itertools.permutations(pool)))
    dis = sum(1 for a, b in itertools.combinations(perms, 2)
              if (ndcg_list(list(a), pool) - ndcg_list(list(b), pool)) *
              (ndcg_list(list(a), pool, gain='exp') - ndcg_list(list(b), pool, gain='exp')) < -1e-12)
    print(f"  distinct orderings of the pool: {len(perms)}; pairs ordered differently by the two gains: {dis} "
          f"of {len(perms) * (len(perms) - 1) // 2}")
    npairs = len(perms) * (len(perms) - 1) // 2
    assert (len(perms), npairs, dis) == (180, 16110, 1002)
    check("share of pairs ordered differently (percent)", 100 * dis / npairs, 6.2, 0.05)
    # the article's tables, value by value
    check("weight at rank 10", 1 / math.log2(11), 0.289)
    for i, (w, lin, ex) in enumerate(((1.000, 3.000, 7.000), (0.631, 1.262, 1.893), (0.500, 1.500, 3.500),
                                      (0.431, 0, 0), (0.387, 0.387, 0.387), (0.356, 0.712, 1.069)), 1):
        d = 1 / math.log2(i + 1)
        check(f"weight at rank {i}", d, w)
        check(f"worked ranking, rank {i}, linear", sys_g[i - 1] * d, lin)
        check(f"worked ranking, rank {i}, exponential", (2 ** sys_g[i - 1] - 1) * d, ex)
    for i, (lin, ex) in enumerate(((3.000, 7.000), (1.893, 4.417), (1.000, 1.500), (0.861, 1.292), (0.387, 0.387), (0, 0)), 1):
        d = 1 / math.log2(i + 1)
        check(f"ideal, rank {i}, linear", ideal[i - 1] * d, lin)
        check(f"ideal, rank {i}, exponential", (2 ** ideal[i - 1] - 1) * d, ex)
    for k, (dl, il, nl, ne) in enumerate(((3.000, 3.000, 1.000, 1.000), (4.262, 4.893, 0.871, 0.779),
                                          (5.762, 5.893, 0.978, 0.959), (5.762, 6.754, 0.853, 0.872),
                                          (6.149, 7.141, 0.861, 0.876), (6.861, 7.141, 0.961, 0.949)), 1):
        check(f"DCG@{k} linear", dcg(sys_g, k), dl); check(f"IDCG@{k} linear", dcg(ideal, k), il)
        check(f"nDCG@{k} linear", ndcg_list(sys_g, pool, k), nl)
        check(f"nDCG@{k} exponential", ndcg_list(sys_g, pool, k, gain='exp'), ne)
    for name, disc, wd, wi, wl, we in (("ln", ('log', math.e), 9.899, 10.302, 0.961, 0.949),
                                       ("log10", ('log', 10), 22.792, 23.722, 0.961, 0.949),
                                       ("JK b=2", ('jk', 2), 8.097, 8.693, 0.932, 0.898),
                                       ("JK b=10", ('jk', 10), 11.000, 11.000, 1.000, 1.000)):
        check(f"{name}: DCG@6", dcg(sys_g, discount=disc), wd); check(f"{name}: IDCG@6", dcg(ideal, discount=disc), wi)
        check(f"{name}: nDCG@6 linear", ndcg_list(sys_g, pool, discount=disc), wl)
        check(f"{name}: nDCG@6 exponential", ndcg_list(sys_g, pool, gain='exp', discount=disc), we)
    # Jarvelin and Kekalainen's base argument (2002) with rank 1 undivided and rank i >= 2 divided by log_b i:
    # a change of base can reorder two rankings (grades 2, 0, 0 against 0, 1, 1; ideal 2, 1, 1)
    def jk_from_2(grades, b):
        return sum(g * (1.0 if i == 1 else 1 / math.log(i, b)) for i, g in enumerate(grades, 1))
    for b, w1, w2 in ((2, 0.551, 0.449), (10, 0.270, 0.730)):
        n1, n2 = jk_from_2([2, 0, 0], b) / jk_from_2([2, 1, 1], b), jk_from_2([0, 1, 1], b) / jk_from_2([2, 1, 1], b)
        check(f"base {b}: grades 2, 0, 0", n1, w1); check(f"base {b}: grades 0, 1, 1", n2, w2)
    assert jk_from_2([2, 0, 0], 2) > jk_from_2([0, 1, 1], 2) and jk_from_2([2, 0, 0], 10) < jk_from_2([0, 1, 1], 10)
    # X and Y at nDCG@6 (nDCG@3 is checked step by step in the reference pass)
    for rk, wl, we in ((X, 0.699, 0.672), (Y, 0.708, 0.576)):
        check(f"{rk}: nDCG@6 linear", ndcg_list(rk, pool), wl); check(f"{rk}: nDCG@6 exponential", ndcg_list(rk, pool, gain='exp'), we)
    check("X: nDCG@3 exponential", ndcg_list(X, pool, 3, gain='exp'), 0.542)
    check("Y: nDCG@3 linear", ndcg_list(Y, pool, 3), 0.638)
    # U and V: binary AP against graded nDCG
    for rk, wap, wp3, wl, we in ((U, 1.000, 1.000, 0.750, 0.601), (V, 0.804, 0.667, 0.946, 0.971)):
        b = [1 if g > 0 else 0 for g in rk]
        check(f"{rk}: AP", ap_list(b, 4), wap); check(f"{rk}: P@3", sum(b[:3]) / 3, wp3)
        check(f"{rk}: nDCG@6 linear", ndcg_list(rk, pool2), wl); check(f"{rk}: nDCG@6 exponential", ndcg_list(rk, pool2, gain='exp'), we)
    # the ideal built from the retrieved documents only
    check("retrieved 1, 0: nDCG@2 against all judged", ndcg_list(ret, pool3, 2), 0.204)
    check("retrieved 1, 0: nDCG@2 against the retrieved", ndcg_list(ret, ret, 2), 1.000)
    # Problem 2: binary DCG@5 of the worked ranking; Problem 3: Cranfield query 1, binary
    check("Problem 2: binary DCG@5", dcg(Q1, 5), 1.500)
    check("Problem 3: binary DCG@10, relevant at 1, 3, 4", dcg([1, 0, 1, 1, 0, 0, 0, 0, 0, 0]), 1.931)
    check("Problem 3: binary IDCG@10, ten relevant", dcg([1] * 10), 4.544)
    check("Problem 3: binary nDCG@10", dcg([1, 0, 1, 1]) / dcg([1] * 10), 0.425)


def trec_eval_iprec(rels, R, levels):
    """trec_eval's iprec_at_recall (m_iprec_at_recall.c): level -> lround(level * R) relevant docs."""
    num_ret = len(rels); num_rel_ret = sum(rels)
    cut = [math.floor(l * R + 0.5) for l in levels]      # lround for non-negative values
    out = [0.0] * len(levels)
    cc = len(levels) - 1
    while cc >= 0 and cut[cc] > num_rel_ret:
        cc -= 1
    ip = num_rel_ret / num_ret
    so_far = num_rel_ret
    i = num_ret
    while i > 0 and so_far > 0:
        p = so_far / i
        ip = max(ip, p)
        if rels[i - 1]:
            while cc >= 0 and so_far == cut[cc]:
                out[cc] = ip; cc -= 1
            so_far -= 1
        i -= 1
    while cc >= 0:
        out[cc] = ip; cc -= 1
    return out


def trec_eval_iprec_v9(rels, R, levels):
    """trec_eval 9.0.8's iprec_at_recall: level -> (long)(level * R + 0.9) relevant docs, in doubles
    (float_cutoff_array is declared double). 0.7 * 3 is stored just under 2.1, so it truncates to 2."""
    num_ret = len(rels); num_rel_ret = sum(rels)
    cut = [int(l * R + 0.9) for l in levels]               # C's (long) cast truncates toward zero
    out = [0.0] * len(levels)
    cc = len(levels) - 1
    while cc >= 0 and cut[cc] > num_rel_ret:
        cc -= 1
    ip = num_rel_ret / num_ret
    so_far = num_rel_ret
    i = num_ret
    while i > 0 and so_far > 0:
        ip = max(ip, so_far / i)
        if rels[i - 1]:
            while cc >= 0 and so_far == cut[cc]:
                out[cc] = ip; cc -= 1
            so_far -= 1
        i -= 1
    while cc >= 0:
        out[cc] = ip; cc -= 1
    return out


def implementing():
    print("\n== implementing-evaluation-measures ==")
    # the code in the article is the code in measures.py
    art = (ROOT / 'app/content/library/implementing-evaluation-measures.md').read_text(encoding='utf-8')
    block = re.search(r"```python\n(.*?)```", art, re.S).group(1).strip()
    src = (Path(__file__).resolve().parent / 'measures.py').read_text(encoding='utf-8')
    mine = src.split('# ---- verbatim from implementing-evaluation-measures.md ----')[1].split('# ---- additional')[0].strip()
    head = "import math\nfrom collections import defaultdict"
    assert block == head + "\n\n\n" + mine, "article code differs from measures.py"
    print("  article code block == measures.py")
    # qrels and run for the two example queries
    qrels_lines = []
    run_lines = []
    for t, rels, R in (("1", Q1, R1), ("2", Q2, R2)):
        for k, r in enumerate(rels, 1):
            doc = f"d{t}-{k:02d}"
            qrels_lines.append(f"{t} 0 {doc} {r}")
            run_lines.append(f"{t} Q0 {doc} {k} {20 - k} demo")
        missing = R - sum(rels)
        for j in range(missing):
            qrels_lines.append(f"{t} 0 d{t}-x{j} 1")
    qrels = read_qrels(qrels_lines); run = read_run(run_lines)
    per, means = evaluate(qrels, run, k=5)
    for t, s in per.items():
        print("  topic", t, {m: r3(v) for m, v in s.items()})
    print("  mean", {m: r3(v) for m, v in means.items()})
    check("nDCG@5 topic 1", per["1"]["nDCG@5"], 0.509)
    check("nDCG@5 topic 2", per["2"]["nDCG@5"], 0.478)
    check("MRR", means["RR"], 0.75)
    # the rest of the topic table at k = 5
    for t, wp5, wr5, wap, wrr in (("1", 0.400, 0.400, 0.522, 1.000), ("2", 0.400, 0.667, 0.425, 0.500)):
        check(f"topic {t} P@5", per[t]["P@5"], wp5); check(f"topic {t} R@5", per[t]["R@5"], wr5)
        check(f"topic {t} AP", per[t]["AP"], wap); check(f"topic {t} RR", per[t]["RR"], wrr)
    check("mean P@5", means["P@5"], 0.400); check("mean R@5", means["R@5"], 0.533)
    check("MAP", means["AP"], 0.474); check("mean nDCG@5", means["nDCG@5"], 0.493)
    j = {f"g{i}": g for i, g in enumerate([3, 2, 3, 0, 1, 2])}
    check("graded lin", ndcg_at(list(j), j, 6), 0.961)
    check("graded exp", ndcg_at(list(j), j, 6, exponential=True), 0.949)

    # --- ties: four documents share one score; relevant ones are 10 and 7 ---
    print("  tie example:")
    tq = {"10": 1, "7": 1, "8": 0, "9": 0, "12": 1}
    tied = [("12", 3.0), ("10", 2.0), ("7", 2.0), ("8", 2.0), ("9", 2.0), ("11", 1.0)]
    orders = {
        "as written (rank column)": [d for d, _ in tied],
        "trec_eval (score, then docno descending as strings)": [d for d, _ in sorted(sorted(tied, key=lambda x: x[0], reverse=True), key=lambda x: -x[1])],
        "article code (score, then docno ascending as strings)": [d for d, _ in sorted(tied, key=lambda x: (-x[1], x[0]))],
        "numeric docno ascending": [d for d, _ in sorted(tied, key=lambda x: (-x[1], int(x[0])))],
    }
    for name, o in orders.items():
        print(f"    {name:55s} {o} AP {average_precision(o, tq):.4f} P@3 {precision_at(o, tq, 3):.3f}")
    # the tie table: order of the tied block, AP and P@3 for each convention
    for o, want_tied, wap, wp3 in zip(orders.values(), (["10", "7", "8", "9"], ["9", "8", "7", "10"],
                                                         ["10", "7", "8", "9"], ["7", "8", "9", "10"]),
                                      (1.000, 0.700, 1.000, 0.867), (1.000, 0.333, 1.000, 0.667)):
        assert o[1:5] == want_tied and o[0] == "12" and o[5] == "11", o
        check(f"tie table {want_tied}: AP", average_precision(o, tq), wap)
        check(f"tie table {want_tied}: P@3", precision_at(o, tq, 3), wp3)
    # range over all orderings of the tied block
    vals = sorted({round(average_precision(["12"] + list(p) + ["11"], tq), 6) for p in itertools.permutations(["10", "7", "8", "9"])})
    print("    AP over all 24 orders of the tied block: min", vals[0], "max", vals[-1])
    check("lowest AP over the 24 orders", vals[0], 0.700); check("highest AP over the 24 orders", vals[-1], 1.000)

    # --- interpolated precision: textbook vs trec_eval on query 2 (R = 3) ---
    tb = interpolated(Q2, R2, LEVELS); te = trec_eval_iprec(Q2, R2, LEVELS)
    print("  Q2 11-pt textbook ", [r3(x) for x in tb], "mean", r3(sum(tb) / 11))
    print("  Q2 11-pt trec_eval", [r3(x) for x in te], "mean", r3(sum(te) / 11))
    tb1 = interpolated(Q1, R1, LEVELS); te1 = trec_eval_iprec(Q1, R1, LEVELS)
    print("  Q1 same?", all(abs(a - b) < 1e-12 for a, b in zip(tb1, te1)))
    for got, want in zip(tb, [0.500] * 4 + [0.400] * 3 + [0.375] * 4):
        check("Q2 textbook row", got, want)
    for got, want in zip(te, [0.500] * 5 + [0.400] * 4 + [0.375] * 2):
        check("Q2 trec_eval 10.0 row", got, want)
    check("Q2 textbook 11-point mean", sum(tb) / 11, 0.427); check("Q2 trec_eval 10.0 11-point mean", sum(te) / 11, 0.441)
    assert all(abs(a - b) < 1e-12 for a, b in zip(tb1, te1)), "Q1: trec_eval 10.0 differs from the textbook"
    # trec_eval 9.0.8: (long)(level * R + 0.9) in doubles
    v9 = trec_eval_iprec_v9(Q2, R2, LEVELS)
    print("  Q2 11-pt trec_eval 9.0.8", [r3(x) for x in v9], "counts", [int(l * R2 + 0.9) for l in LEVELS])
    assert [LEVELS[i] for i in range(11) if abs(v9[i] - tb[i]) > 1e-12] == [0.7] and abs(v9[7] - 0.400) < 1e-12
    assert all(abs(a - b) < 1e-12 for a, b in zip(trec_eval_iprec_v9(Q1, R1, LEVELS), tb1))
    assert all(b >= a - 1e-12 for a, b in zip(tb, v9))

    # --- unjudged documents: Q1 where ranks 2 and 4 are unjudged rather than judged nonrelevant ---
    judged = {f"d{k}": r for k, r in enumerate(Q1, 1) if k not in (2, 4)}
    judged.update({"dx": 1})  # the never-retrieved relevant document
    ranking = [f"d{k}" for k in range(1, 11)]
    condensed = [d for d in ranking if d in judged]
    print("  unjudged at ranks 2 and 4: AP as nonrelevant", r3(average_precision(ranking, judged)),
          " condensed (trec_eval -J)", r3(average_precision(condensed, judged)),
          " P@5", r3(precision_at(ranking, judged, 5)), "condensed P@5", r3(precision_at(condensed, judged, 5)))
    check("unjudged as nonrelevant: AP", average_precision(ranking, judged), 0.522)
    check("unjudged removed (-J): AP", average_precision(condensed, judged), 0.664)
    check("unjudged as nonrelevant: P@5", precision_at(ranking, judged, 5), 0.400)
    check("unjudged removed (-J): P@5", precision_at(condensed, judged, 5), 0.600)
    assert [k + 1 for k, d in enumerate(condensed) if judged.get(d, 0) > 0] == [1, 2, 4, 7]

    # --- topics missing from the run: trec_eval default vs -c ---
    ap = {"1": ap_list(Q1, R1), "2": ap_list(Q2, R2), "3": 0.0}
    print("  topic 3 in qrels but absent from the run: mean over run topics", r3((ap["1"] + ap["2"]) / 2),
          " with -c", r3(sum(ap.values()) / 3))
    check("missing topic: trec_eval 9.0.8 default", (ap["1"] + ap["2"]) / 2, 0.474)
    check("missing topic: -c, and this page's code", sum(ap.values()) / 3, 0.316)
    check("missing topic: the sum", sum(ap.values()), 0.947)


# ---------------------------------------------------------------------------------------------
# Reference pass (Nov 2026): the numbers added to the nine Retrieval Evaluation articles when
# they were converted to the reference style (worked problems, completed derivations, bpref).
# Hand-sized numbers for test-collections, relevance-judgments and significance-testing are here
# too, because their own scripts in ../cranfield need ir_datasets and scipy together.
# ---------------------------------------------------------------------------------------------

def t_two_sided_p(t, df, steps=200000):
    """Two-sided p-value of Student's t by Simpson's rule on the density (no scipy needed)."""
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    a, b = 0.0, abs(t)
    h = (b - a) / steps
    s = f(a) + f(b) + sum((4 if i % 2 else 2) * f(a + i * h) for i in range(1, steps))
    return 1 - 2 * s * h / 3


def binom_two_sided(wins, n):
    """Exact two-sided sign-test p-value: twice the upper tail of Binomial(n, 1/2) from max(wins, n - wins)."""
    w = max(wins, n - wins)
    return min(1.0, 2 * sum(math.comb(n, j) for j in range(w, n + 1)) / 2 ** n)


def paired_t(d):
    n = len(d)
    m = sum(d) / n
    s = math.sqrt(sum((x - m) ** 2 for x in d) / (n - 1))
    t = m / (s / math.sqrt(n))
    return m, s, t, t_two_sided_p(t, n - 1)


def randomization_exact(d):
    n = len(d)
    obs = abs(sum(d))
    cnt = sum(1 for signs in itertools.product((1, -1), repeat=n)
              if abs(sum(s * x for s, x in zip(signs, d))) >= obs - 1e-12)
    return cnt, 2 ** n


def midranks(absd):
    order = sorted(range(len(absd)), key=lambda i: absd[i])
    ranks = [0.0] * len(absd)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and abs(absd[order[j + 1]] - absd[order[i]]) < 1e-12:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def wilcoxon_exact(d):
    """(W-, W+, number of sign patterns whose smaller rank sum is <= the observed one, 2^n)."""
    ranks = midranks([abs(x) for x in d])
    wm = sum(r for r, x in zip(ranks, d) if x < 0)
    wp = sum(r for r, x in zip(ranks, d) if x > 0)
    obs = min(wm, wp)
    total = sum(ranks)
    cnt = 0
    pats = []
    for signs in itertools.product((1, -1), repeat=len(d)):
        neg = sum(r for r, s in zip(ranks, signs) if s < 0)
        if min(neg, total - neg) <= obs + 1e-12:
            cnt += 1
            pats.append(signs)
    return wm, wp, cnt, 2 ** len(d), ranks, pats


def reference_pass():
    from measures import rbp, rbp_residual, err, bpref
    print('\n== Reference pass (Nov 2026)')

    # ------------------------------------------------------------------ test-collections
    print("\n-- test-collections")
    assert 225 * 1400 == 315000
    check("share of relevant pairs", 1612 / 315000, 0.0051, 5e-5)
    check("relevant per query", 1612 / 225, 7.2, 0.05)
    assert 1250 + 592 + 119 == 1961 and 592 + 119 == 711
    check("authors' citations share", 1250 / 1961, 0.637)
    check("students' share of the additional documents", 517 / 711, 0.727)
    check("the same, in percent", 100 * 517 / 711, 73, 0.5)
    check("authors' citations share, in percent", 100 * 1250 / 1961, 64, 0.5)
    check("share the citations missed, in percent", 100 * (1 - 1250 / 1961), 36, 0.5)
    assert 711 - 517 == 194 and 592 - 75 == 517            # the students' screening missed 194
    assert 13 + 158 == 171                                  # grade-1 judgments: basic and supplementary questions
    check("marking every pair nonrelevant is right (percent)", 100 * (1 - 1612 / 315000), 99.5, 0.05)
    arctic = {"A": 0, "B": 1, "C": 1, "D": 1, "E": 0, "F": 0}
    for name, got, P, R in (("AND", "AB", 1 / 2, 1 / 3), ("OR", "ABCEF", 2 / 5, 2 / 3)):
        tp = sum(arctic[d] for d in got)
        assert abs(tp / len(got) - P) < 1e-12 and abs(tp / 3 - R) < 1e-12
        print(f"  Arctic {name}: retrieved {len(got)}, relevant among them {tp}, P {tp/len(got):.3f} R {tp/3:.3f}")
    assert 7 * 5 == 35
    check("held-out share of the tuning-half gain (medians)", 0.0020 / 0.0071, 0.28, 5e-3)
    check("default to best-of-35 gain", 0.312 - 0.307, 0.005, 1e-9)

    # ------------------------------------------------------------------ precision-and-recall
    print("\n-- precision-and-recall")
    # alpha form = beta form, F in counts, the two partial derivatives, HM <= GM <= AM: on a grid
    grid = [i / 20 for i in range(1, 21)]
    for P in grid:
        for R in grid:
            am, gm, hm = (P + R) / 2, math.sqrt(P * R), 2 * P * R / (P + R)
            assert hm <= gm + 1e-12 <= am + 2e-12
            assert abs(gm * gm - am * hm) < 1e-12                 # GM^2 = AM * HM
            for beta in (0.5, 1, 2, 3):
                b2 = beta * beta
                a = 1 / (b2 + 1)
                assert abs(1 / (a / P + (1 - a) / R) - (b2 + 1) * P * R / (b2 * P + R)) < 1e-12
                dP = (1 + b2) * R * R / (b2 * P + R) ** 2
                dR = (1 + b2) * b2 * P * P / (b2 * P + R) ** 2
                h = 1e-6
                assert abs((f_beta(P + h, R, beta) - f_beta(P - h, R, beta)) / (2 * h) - dP) < 1e-6
                assert abs((f_beta(P, R + h, beta) - f_beta(P, R - h, beta)) / (2 * h) - dR) < 1e-6
    for tp, fp, fn in ((16, 24, 4), (1, 9, 1), (5, 4, 19), (8, 10, 12)):
        P, R = tp / (tp + fp), tp / (tp + fn)
        for beta in (0.5, 1, 2):
            b2 = beta * beta
            assert abs(f_beta(P, R, beta) - (1 + b2) * tp / ((1 + b2) * tp + b2 * fn + fp)) < 1e-12
        # van Rijsbergen's E with alpha = 1/2 is the normalized symmetric difference; F1 is Dice
        A, B = tp + fn, tp + fp
        assert abs((1 - f_beta(P, R)) - (A + B - 2 * tp) / (A + B)) < 1e-12
        assert abs(f_beta(P, R) - 2 * tp / (A + B)) < 1e-12
    # contour algebra: F1 = c <=> R = cP/(2P - c);  F_beta = c <=> R = c beta^2 P / ((1+beta^2) P - c)
    for c in (0.3, 0.5, 0.7):
        for P in (0.4, 0.6, 0.9, 1.0):
            if 2 * P > c:
                assert abs(f_beta(P, c * P / (2 * P - c)) - c) < 1e-12
            for beta in (0.5, 2):
                b2 = beta * beta
                if (1 + b2) * P > c:
                    assert abs(f_beta(P, c * b2 * P / ((1 + b2) * P - c), beta) - c) < 1e-12
    print("  identities hold on the grid: alpha form = beta form, count form, derivatives, HM <= GM <= AM, E, Dice, contours")
    # Problem 1 (adapted from Exercise 8.1, new numbers): 6 relevant and 14 nonrelevant retrieved, 15 relevant in all
    tp, fp, fn = 6, 14, 15 - 6
    assert 2 * tp + fp + fn == 35
    check("Problem 1 precision", tp / (tp + fp), 0.300)
    check("Problem 1 recall", tp / (tp + fn), 0.400)
    check("Problem 1 F1 (count form 12/35)", 2 * tp / (2 * tp + fp + fn), 0.343)
    assert abs(2 * tp / (2 * tp + fp + fn) - 12 / 35) < 1e-12
    # the 40-document system (TP 16, FP 24, FN 4) in a collection of 10,000 with 20 relevant
    TP, FP, FN, N = 16, 24, 4, 10000
    TN = N - TP - FP - FN
    assert TN == 10000 - 16 - 24 - 4 == 9956 and TP + TN == 9972 and N - 20 == 9980
    check("accuracy of the 40-document system", (TP + TN) / N, 0.9972, 5e-5)
    check("accuracy of retrieving nothing", (N - 20) / N, 0.998)
    check("E with equal weights, (4 + 24)/(20 + 40)", (FN + FP) / (20 + 40), 0.467)
    check("1 - E is F1", 1 - (FN + FP) / (20 + 40), 0.533)
    check("F2 count form 80/120", 5 * TP / (5 * TP + 4 * FN + FP), 0.667)
    # the table of means: arithmetic, geometric, harmonic (F1)
    for p, r, wa, wg, wh in ((0.4, 0.8, 0.600, 0.566, 0.533), (0.002, 1.0, 0.501, 0.045, 0.004),
                             (1.0, 0.05, 0.525, 0.224, 0.095), (0.9, 0.1, 0.500, 0.300, 0.180)):
        check(f"means of P={p} R={r}: arithmetic", (p + r) / 2, wa)
        check(f"means of P={p} R={r}: geometric", math.sqrt(p * r), wg)
        check(f"means of P={p} R={r}: harmonic", f_beta(p, r), wh)
    check("0.566^2 = 0.320", math.sqrt(0.4 * 0.8) ** 2, 0.320)
    check("0.600 x 0.533 = 0.320", 0.6 * f_beta(0.4, 0.8), 0.320)
    # macro- and micro-averaging: A (16, 24, 4) and B (1, 9, 1)
    qs = [(16, 24, 4), (1, 9, 1)]
    per = [(tp / (tp + fp), tp / (tp + fn)) for tp, fp, fn in qs]
    check("query B precision", per[1][0], 0.100); check("query B recall", per[1][1], 0.500)
    check("query B F1", f_beta(*per[1]), 0.167)
    mP, mR = sum(p for p, _ in per) / 2, sum(r for _, r in per) / 2
    check("macro P", mP, 0.250); check("macro R", mR, 0.650)
    check("macro mean F1", sum(f_beta(p, r) for p, r in per) / 2, 0.350)
    check("F1 of macro P and R", f_beta(mP, mR), 0.361)
    sTP, sFP, sFN = (sum(q[i] for q in qs) for i in range(3))
    assert (sTP, sFP, sFN) == (17, 33, 5)
    check("micro P", sTP / (sTP + sFP), 0.340); check("micro R", sTP / (sTP + sFN), 0.773)
    check("micro F1", f_beta(sTP / (sTP + sFP), sTP / (sTP + sFN)), 0.472)
    # ends of the F2 = 0.5 contour inside the unit square: P = 1/6 at R = 1, R = 4/9 at P = 1
    a, b = 0.5 / 5, 0.5 * 4 / 5
    check("F2 = 0.5 contour: P at R = 1", a / (1 - b), 1 / 6, 1e-12)
    check("F2 = 0.5 contour: R at P = 1", b / (1 - a), 4 / 9, 1e-12)
    check("F2 = 0.5 contour: R at P = 1, printed", b / (1 - a), 0.444)
    assert abs(f_beta(1 / 6, 1, 2) - 0.5) < 1e-12 and abs(f_beta(1, 4 / 9, 2) - 0.5) < 1e-12
    # Exercise 8.2: arithmetic mean of the retrieve-everything system
    check("retrieve everything: arithmetic mean", (0.002 + 1) / 2, 0.501)
    check("retrieve everything: F1", f_beta(0.002, 1.0), 0.004)
    # Cranfield query 2 at k = 9 in counts
    check("Cranfield q2 k=9 F1 = 10/33", 2 * 5 / (2 * 5 + 4 + 19), 0.303)
    # the beta at which the two Arctic queries tie: (1+b2)/(2+3 b2) = 2(1+b2)/(5+3 b2) at b2 = 1/3
    b2 = 1 / 3
    f_and = (1 + b2) * 1 / ((1 + b2) * 1 + b2 * 2 + 1)
    f_or = (1 + b2) * 2 / ((1 + b2) * 2 + b2 * 1 + 3)
    assert abs(f_and - f_or) < 1e-12 and abs(f_and - 4 / 9) < 1e-12
    check("Arctic tie beta", math.sqrt(b2), 0.577)
    check("Arctic tie value", f_and, 0.444)
    check("Arctic AND F0.5", f_beta(1 / 2, 1 / 3, 0.5), 0.455)
    check("Arctic OR F0.5", f_beta(2 / 5, 2 / 3, 0.5), 0.435)

    # ------------------------------------------------------------------ ranked-retrieval-evaluation
    print("\n-- ranked-retrieval-evaluation")
    # interpolated precision never increases with the recall level (all 2^10 rankings of 10 with R = 5..10)
    fine = [i / 100 for i in range(101)]
    for bits in itertools.product((0, 1), repeat=8):
        rels = list(bits)
        ip = interpolated(rels, max(sum(rels), 1) + 1, fine)
        assert all(a >= b - 1e-12 for a, b in zip(ip, ip[1:]))
    # precision rises at a relevant document, falls at a nonrelevant one
    for h in range(0, 6):
        for k in range(max(h, 1), 12):
            assert (h + 1) / (k + 1) >= h / k and h / (k + 1) <= h / k
    # the demo's first suggestion: rank 2 marked relevant and rank 9 nonrelevant
    moved = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]
    check("AP with relevant at 1, 2, 3, 6", ap_list(moved, R1), 0.733)
    check("P@10 unchanged", sum(moved) / 10, 0.4)
    check("AP change", ap_list(moved, R1) - ap_list(Q1, R1), 0.211)
    # the second: no unretrieved relevant document, R = 4
    ip4 = interpolated(Q1, 4, LEVELS)
    print("  R = 4: 11-point", [r3(x) for x in ip4])
    check("R = 4: interpolated precision at recall 1", ip4[-1], 0.444)
    check("R = 4: 11-point mean", sum(ip4) / 11, 0.667)
    check("R = 4: AP", ap_list(Q1, 4), 0.653)
    # recall at k, success at k, and the ceiling a reranker of the top 10 inherits
    pts = pr_points(Q1, R1)
    check("recall@5", pts[4][3], 0.4)
    check("recall@10", pts[9][3], 0.8)
    best = sorted(Q1, reverse=True)
    check("AP after a perfect rerank of the top 10", ap_list(best, R1), 0.8)
    check("AP of the second query after a perfect rerank", ap_list(sorted(Q2, reverse=True), R2), 1.0)
    succ = lambda rels, k: 1 if any(rels[:k]) else 0
    assert [succ(Q1, 1), succ(Q2, 1), succ(Q2, 2)] == [1, 0, 1]
    # Exercise 8.4: h/k is the interpolated precision at recall 0 of k - h nonrelevant then h relevant
    for k in range(1, 9):
        for h in range(1, k + 1):
            rels = [0] * (k - h) + [1] * h
            assert abs(interpolated(rels, h, [0.0])[0] - h / k) < 1e-12
    assert interpolated([0, 0, 0], 2, [0.0])[0] == 0.0
    # Exercise 8.5: P@k = R@k exactly when no relevant document is in the top k, or k = R
    for bits in itertools.product((0, 1), repeat=7):
        for R in range(max(sum(bits), 1), 9):
            for k, h, p, rc in pr_points(list(bits), R):
                assert (abs(p - rc) < 1e-12) == (h == 0 or k == R)
    # Exercise 8.6: at the break-even point F1 equals the common value
    for b in (0.2, 0.4, 0.75):
        assert abs(f_beta(b, b) - b) < 1e-12
    check("F1 at rank 5 of the worked ranking", f_beta(pts[4][2], pts[4][3]), 0.4)
    # Problem 3: the break-even value is not the largest F1; at rank 3, P = 0.667 and R = 0.4
    check("Problem 3: P at rank 3", pts[2][2], 0.667); check("Problem 3: R at rank 3", pts[2][3], 0.4)
    check("Problem 3: F1 at rank 3", f_beta(pts[2][2], pts[2][3]), 0.5, 1e-12)
    # Problem 4 (adapted from Exercise 8.9 (a)-(d), new ranking): R = 10
    P4 = [1 if c == 'R' else 0 for c in "NRRNNNNNRNNRNRNNRNNR"]
    assert len(P4) == 20 and [k for k, r in enumerate(P4, 1) if r] == [2, 3, 9, 12, 14, 17, 20]
    p4 = pr_points(P4, 10)
    check("Problem 4a precision at 20", p4[19][2], 0.350)
    check("Problem 4b recall at 20", p4[19][3], 0.7, 1e-12)
    check("Problem 4b F1 at 20", f_beta(p4[19][2], p4[19][3]), 0.467)
    assert abs(f_beta(p4[19][2], p4[19][3]) - 14 / 30) < 1e-12
    at20 = [(k, p) for k, h, p, rc in p4 if abs(rc - 0.2) < 1e-12]
    print("  Problem 4c ranks at recall 0.2 with their precision:", [(k, r3(p)) for k, p in at20])
    assert [k for k, _ in at20] == list(range(3, 9))
    for (k, p), want in zip(at20, (0.667, 0.5, 0.4, 0.333, 0.286, 0.25)):
        check(f"Problem 4c precision at rank {k}", p, want)
    assert abs(at20[0][1] - 2 / 3) < 1e-12 and abs(at20[-1][1] - 1 / 4) < 1e-12
    assert not any(0.2 < rc < 0.3 for _, _, _, rc in p4)
    for k, want in ((9, 0.333), (12, 0.333), (14, 0.357), (17, 0.353), (20, 0.350)):
        check(f"Problem 4d precision at rank {k}", p4[k - 1][2], want)
    check("Problem 4d interpolated precision at recall 0.25", interpolated(P4, 10, [0.25])[0], 0.357)
    assert abs(interpolated(P4, 10, [0.25])[0] - 5 / 14) < 1e-12
    check("Problem 4e R-precision", r_precision(P4, 10), 0.3, 1e-12)
    assert abs(p4[9][3] - r_precision(P4, 10)) < 1e-12            # = recall at rank 10
    # MRR is not the reciprocal of the mean rank: first relevant at 1, 2, 5 (and a fourth query never)
    check("reciprocal of the mean rank (1 + 2 + 5)/3", 3 / (1 + 2 + 5), 0.375)
    check("mean rank", (1 + 2 + 5) / 3, 2.67, 5e-3)
    check("MRR of the three that found something, 1.7/3", (1 + 1 / 2 + 1 / 5) / 3, 0.567)
    check("harmonic mean of the ranks", 3 / (1 + 1 / 2 + 1 / 5), 1.76, 5e-3)
    check("rank 9 to 10 lowers RR by 1/90", 1 / 9 - 1 / 10, 1 / 90, 1e-12)

    # ------------------------------------------------------------------ mean-average-precision
    print("\n-- mean-average-precision")
    # one-place moves: up past a nonrelevant document +j/(R k (k-1)); down past one -j/(R k (k+1));
    # past a relevant document no change. Checked on every ranking of 8 results.
    for bits in itertools.product((0, 1), repeat=8):
        rels = list(bits)
        R = sum(rels) + 1
        base = ap_list(rels, R)
        for k in range(1, 8):                       # swap ranks k and k+1 (1-based)
            sw = rels[:]
            sw[k - 1], sw[k] = sw[k], sw[k - 1]
            j_up = sum(rels[:k + 1])                # ordinal of the relevant document at rank k+1
            if rels[k - 1] == rels[k]:
                assert abs(ap_list(sw, R) - base) < 1e-12
            elif rels[k] == 1:                      # relevant moves up from k+1 to k
                assert abs(ap_list(sw, R) - base - j_up / (R * (k + 1) * k)) < 1e-12
            else:                                   # relevant moves down from k to k+1
                j = sum(rels[:k])
                assert abs(ap_list(sw, R) - base + j / (R * k * (k + 1))) < 1e-12
    check("rank 9 to 10: change 4/(5*9*10)", 4 / (5 * 9 * 10), 0.009)
    # the same move near the top and near the bottom (results paragraph and the one-place table)
    a0 = ap_list(Q1, R1)
    moved = {}
    for k in (3, 6, 9):
        q = Q1[:]; q[k - 2], q[k - 1] = q[k - 1], q[k - 2]
        moved[k] = ap_list(q, R1)
    for k, j in ((3, 2), (6, 3), (9, 4)):
        assert abs(moved[k] - a0 - j / (5 * k * (k - 1))) < 1e-12
    check("one-place move up from rank 3: gain", moved[3] - a0, 0.067)
    check("one-place move up from rank 3: new AP", moved[3], 0.589)
    check("one-place move up from rank 6: gain", moved[6] - a0, 0.020)
    check("one-place move up from rank 6: new AP", moved[6], 0.542)
    check("one-place move up from rank 9: gain", moved[9] - a0, 0.011)
    check("one-place move up from rank 9: new AP", moved[9], 0.533)
    s910 = Q1[:]; s910[8], s910[9] = s910[9], s910[8]
    assert (moved[3] - a0) / (a0 - ap_list(s910, R1)) > 7          # "more than seven times"
    # the fifth relevant document found at rank 11, 20, 100 or 1,000
    for k, want in ((11, 0.613), (20, 0.572), (100, 0.532), (1000, 0.523)):
        check(f"fifth relevant at rank {k}", ap_list(Q1 + [0] * (k - 11) + [1], R1), want)
    check("fifth relevant at rank 1,000: gain", ap_list(Q1 + [0] * 989 + [1], R1) - a0, 0.001)
    # rank 2 in fact relevant, R = 6
    check("AP if rank 2 were a sixth relevant document", ap_list([1, 1, 1, 0, 0, 1, 0, 0, 1, 0], 6), 0.704)
    # Robertson's expectation: 2.611/5
    rob = sum(p for (k, h, p, rc), r in zip(pr_points(Q1, R1), Q1) if r)
    check("sum of precisions at the relevant ranks", rob, 2.611); check("its fifth", rob / 5, 0.522)
    # the four-query MAP and GMAP example
    A4 = [0.40, 0.40, 0.40, 0.02]; B4 = [0.38, 0.38, 0.38, 0.20]
    gm = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs))
    check("System A MAP", sum(A4) / 4, 0.305); check("System A GMAP", gm(A4), 0.189)
    check("System B MAP", sum(B4) / 4, 0.335); check("System B GMAP", gm(B4), 0.324)
    check("MAP prefers B by", sum(B4) / 4 - sum(A4) / 4, 0.030); check("GMAP prefers B by", gm(B4) - gm(A4), 0.135)
    # Problem 4: the product under the square root
    check("Problem 4: 0.522 x 0.425", ap_list(Q1, R1) * ap_list(Q2, R2), 0.2219, 5e-5)
    # Problem 1 (adapted from Exercise 8.8, new rankings): R = 5
    S1 = [1 if c == 'R' else 0 for c in "RRNNNNNNNRRR"]
    S2 = [1 if c == 'R' else 0 for c in "NNRRRRRNNNNN"]
    sum1 = sum(p for (k, h, p, rc), r in zip(pr_points(S1, 5), S1) if r)
    sum2 = sum(p for (k, h, p, rc), r in zip(pr_points(S2, 5), S2) if r)
    check("Problem 1 sum, system 1", sum1, 3.0803, 5e-5); check("Problem 1 sum, system 2", sum2, 2.8143, 5e-5)
    check("Problem 1 AP system 1", ap_list(S1, 5), 0.616)
    check("Problem 1 AP system 2", ap_list(S2, 5), 0.563)
    check("Problem 1 R-precision system 1", r_precision(S1, 5), 0.4, 1e-12)
    check("Problem 1 R-precision system 2", r_precision(S2, 5), 0.6, 1e-12)
    assert sum(S1) / 12 == sum(S2) / 12 == 5 / 12
    check("Problem 1: first two of system 1 contribute", (1 + 1) / 5, 0.400)
    check("Problem 1: last three of system 1 contribute", (3 / 10 + 4 / 11 + 5 / 12) / 5, 0.216)
    assert 0.400 > 2 / 3 * ap_list(S2, 5)                           # "more than two thirds"
    # Problem 2 (adapted from Exercise 8.9 (e)-(h), new ranking): relevant at 1, 3, 4, 8, 15; R = 7; N = 5,000
    P2 = [0] * 15
    for k in (1, 3, 4, 8, 15):
        P2[k - 1] = 1
    e = ap_list(P2, 7)
    f = ap_list(P2 + [1, 1], 7)
    g = ap_list(P2 + [0] * (5000 - 17) + [1, 1], 7)
    check("Problem 2a sum", e * 7, 3.2500, 5e-5); check("Problem 2a AP", e, 0.4643, 5e-5)
    check("Problem 2b term at rank 16", 6 / 16, 0.3750, 5e-5); check("Problem 2b term at rank 17", 7 / 17, 0.4118, 5e-5)
    check("Problem 2b sum", f * 7, 4.0368, 5e-5); check("Problem 2b largest AP", f, 0.5767, 5e-5)
    check("Problem 2c term at rank 4,999", 6 / 4999, 0.0012, 5e-5); check("Problem 2c term at rank 5,000", 7 / 5000, 0.0014, 5e-5)
    check("Problem 2c the two terms", 6 / 4999 + 7 / 5000, 0.0026, 5e-5)
    check("Problem 2c smallest AP", g, 0.4647, 5e-5)
    check("Problem 2d largest error", f - e, 0.1124, 5e-5)
    check("Problem 2d smallest error", g - e, 0.0004, 5e-5)
    check("Problem 2d largest error relative to the reported value", (f - e) / e, 0.242)
    # a topic with no relevant documents; the geometric mean of the two worked queries
    a1, a2 = ap_list(Q1, R1), ap_list(Q2, R2)
    check("MAP, empty topic skipped", (a1 + a2) / 2, 0.474)
    check("MAP, empty topic scored 0", (a1 + a2 + 0) / 3, 0.316)
    check("GMAP of the two worked queries", math.sqrt(a1 * a2), 0.471)
    # Robertson (2008): stopping at the first relevant document gives reciprocal rank
    assert pr_points(Q1, R1)[0][2] == 1.0 and abs(pr_points(Q2, R2)[1][2] - 0.5) < 1e-12

    # ------------------------------------------------------------------ ndcg
    print("\n-- ndcg")
    # the running ranking with binary gains
    check("binary nDCG@5 of the worked ranking", ndcg_list(Q1, Q1 + [1], 5), 0.509)
    check("binary DCG@10", dcg(Q1), 2.157)
    check("binary IDCG@10 (five relevant)", dcg([1] * 5 + [0] * 5), 2.948)
    check("binary nDCG@10", ndcg_list(Q1, Q1 + [1], 10), 0.732)
    # nDCG with no cutoff is nDCG at the length of the judged pool when the ranking holds all of it
    sys_g = [3, 2, 3, 0, 1, 2]
    assert abs(ndcg_list(sys_g, sys_g) - ndcg_list(sys_g, sys_g, 6)) < 1e-15
    # ties in the ideal ranking do not matter: every ordering of equal grades has the same DCG
    assert abs(dcg([3, 3, 2, 2, 1, 0]) - dcg(sorted(sys_g, reverse=True))) < 1e-15
    # nDCG@3 of X and Y step by step
    X, Y = [3, 0, 0, 2, 2, 1], [2, 2, 1, 3, 0, 0]
    check("DCG@3 X linear", dcg(X, 3), 3.000)
    check("DCG@3 Y linear", dcg(Y, 3), 3.762)
    check("IDCG@3 linear", dcg([3, 3, 2], 3), 5.893)
    check("DCG@3 X exp", dcg(X, 3, gain='exp'), 7.000)
    check("DCG@3 Y exp", dcg(Y, 3, gain='exp'), 5.393)
    check("IDCG@3 exp", dcg([3, 3, 2], 3, gain='exp'), 12.917)
    check("nDCG@3 X linear", dcg(X, 3) / dcg([3, 3, 2], 3), 0.509)
    check("nDCG@3 Y exp", dcg(Y, 3, gain='exp') / dcg([3, 3, 2], 3, gain='exp'), 0.418)

    # ------------------------------------------------------------------ relevance-judgments
    print("\n-- relevance-judgments")
    check("working years for 50 million judgments at 3 s", 50e6 * 3 / 3600 / 2000, 20.8, 0.05)
    for swaps, want in ((1, 0.97), (2, 0.94), (3, 0.91), (4, 0.88), (19, 0.42)):
        check(f"tau with {swaps} discordant pairs of 66", (66 - 2 * swaps) / 66, want, 5e-3)
    # the unequal-rates kappa example: judge 1 marks 70 of 400, judge 2 marks 10, all among the 70
    pa = (10 + 330) / 400
    pe_c = 0.175 * 0.025 + 0.825 * 0.975
    pe_p = 0.1 ** 2 + 0.9 ** 2
    check("P(A)", pa, 0.85)
    check("Cohen P(E)", pe_c, 0.80875, 1e-9)
    check("pooled P(E)", pe_p, 0.82, 1e-9)
    check("Cohen kappa", (pa - pe_c) / (1 - pe_c), 0.216)
    check("pooled kappa", (pa - pe_p) / (1 - pe_p), 0.167)
    # bpref (Buckley and Voorhees, 2004) on the worked ranking
    full = Q1[:]                                       # complete judgments
    part = [1, None, 1, None, 0, 1, 0, 0, 1, 0]        # ranks 2 and 4 unjudged
    check("bpref, complete judgments", bpref(full, R1), 0.44)
    check("bpref, ranks 2 and 4 unjudged", bpref(part, R1), 0.64)
    check("bpref, trec_eval's denominator, complete", bpref(full, R1, 'trec_eval'), 0.44)
    check("bpref, trec_eval's denominator, two unjudged", bpref(part, R1, 'trec_eval'), 0.60)
    check("bpref-10, complete", bpref(full, R1, 'bpref-10'), 0.68)
    check("bpref-10, two unjudged", bpref(part, R1, 'bpref-10'), 0.747)
    # bpref as a count of preserved preferences when at most R nonrelevant documents are judged
    def pref_fraction(rels, R):
        pos = [i for i, r in enumerate(rels) if r == 1]
        neg = [i for i, r in enumerate(rels) if r == 0][:R]
        kept = sum(1 for p in pos for n in neg if p < n)
        return (kept + len(pos) * (R - len(neg))) / (R * R)
    assert abs(pref_fraction(part, R1) - bpref(part, R1)) < 1e-12
    assert abs(pref_fraction(full, R1) - bpref(full, R1)) < 1e-12
    # condensed list: unjudged documents removed, then AP (Sakai, 2007); AP with unjudged as nonrelevant
    condensed = [r for r in part if r is not None]
    check("AP on the condensed list", ap_list(condensed, R1), 0.664)
    check("AP, unjudged as nonrelevant", ap_list([r or 0 for r in part], R1), 0.522)
    check("AP if both unjudged documents are relevant (R = 7)", ap_list([1, 1, 1, 1, 0, 1, 0, 0, 1, 0], 7), 0.786)
    check("bpref of the second query, complete", bpref(Q2, R2), 0.222)
    # Problem 1 (adapted from an exercise of MRS §8.5.1, new judgments): two judges, ten documents, a system's set
    j1 = [1, 1, 1, 1, 1, 0, 0, 0, 0, 0]
    j2 = [1, 1, 1, 0, 0, 1, 0, 0, 0, 0]
    pa = sum(1 for a, b in zip(j1, j2) if a == b) / 10
    p1, p2 = sum(j1) / 10, sum(j2) / 10
    pe_coh = p1 * p2 + (1 - p1) * (1 - p2)
    p_pool = (sum(j1) + sum(j2)) / 20
    pe_pool = p_pool ** 2 + (1 - p_pool) ** 2
    check("Problem 1 P(A)", pa, 0.7, 1e-12)
    check("Problem 1 p1", p1, 0.5, 1e-12); check("Problem 1 p2", p2, 0.4, 1e-12)
    check("Problem 1 Cohen P(E)", pe_coh, 0.5, 1e-12)
    check("Problem 1 Cohen kappa", (pa - pe_coh) / (1 - pe_coh), 0.40, 5e-3)
    check("Problem 1 pooled p", p_pool, 0.45, 1e-12)
    check("Problem 1 pooled P(E)", pe_pool, 0.505, 1e-12)
    check("Problem 1 pooled kappa", (pa - pe_pool) / (1 - pe_pool), 0.394)
    ret = {2, 3, 5, 6, 8}
    both = {i + 1 for i in range(10) if j1[i] and j2[i]}
    either = {i + 1 for i in range(10) if j1[i] or j2[i]}
    assert both == {1, 2, 3} and either == {1, 2, 3, 4, 5, 6}
    for name, rel, wP, wR, wF in (("strict", both, 0.4, 0.667, 0.5), ("lenient", either, 0.8, 0.667, 0.727)):
        tp = len(ret & rel)
        P, R = tp / len(ret), tp / len(rel)
        check(f"Problem 1 {name}: P", P, wP); check(f"Problem 1 {name}: R", R, wR)
        check(f"Problem 1 {name}: F1", f_beta(P, R), wF)
    # judging everything: fifty million decisions at three seconds each
    check("hours for 50 million judgments at 3 s", 50e6 * 3 / 3600, 41700, 50)
    # a pool of three runs: AP against the pool and against the full judgments
    runs = {"A": [3, 7, 12, 5, 9], "B": [7, 3, 15, 22, 5], "C": [12, 40, 3, 7, 18]}
    pool_docs = sorted(set(d for r in runs.values() for d in r))
    assert pool_docs == [3, 5, 7, 9, 12, 15, 18, 22, 40]
    relevant = {3, 7, 15, 40, 60}                      # 60 is retrieved by no run
    want = {"A": (0.500, 0.400), "B": (0.750, 0.600), "C": (0.479, 0.383)}
    for name, r in runs.items():
        rels = [1 if d in relevant else 0 for d in r]
        ap_pool, ap_full = ap_list(rels, len(relevant & set(pool_docs))), ap_list(rels, len(relevant))
        check(f"pool problem, run {name}: AP against the pool", ap_pool, want[name][0])
        check(f"pool problem, run {name}: AP against all judgments", ap_full, want[name][1])
        assert abs(ap_pool / ap_full - 5 / 4) < 1e-12

    # ------------------------------------------------------------------ significance-testing
    print("\n-- significance-testing")
    A = [0.42, 0.31, 0.55, 0.28, 0.61, 0.47, 0.35, 0.52, 0.39, 0.44]
    B = [0.45, 0.36, 0.54, 0.33, 0.66, 0.49, 0.41, 0.58, 0.37, 0.51]
    d = [round(b - a, 2) for a, b in zip(A, B)]
    m, s, t, p = paired_t(d)
    check("ten topics: t", t, 3.72, 5e-3)
    check("ten topics: two-sided p from the t distribution with 9 df", p, 0.0048, 5e-5)
    check("p at the tabulated critical value 3.690", t_two_sided_p(3.690, 9), 0.005, 5e-5)
    check("p at the tabulated critical value 2.262", t_two_sided_p(2.262, 9), 0.05, 5e-5)
    wm, wp, cnt, tot, ranks, pats = wilcoxon_exact(d)
    assert (wm, wp, cnt, tot) == (3.5, 51.5, 12, 1024)
    # the twelve patterns: the negative (or, mirrored, the positive) ranks are one of six sets
    sets = sorted({tuple(sorted(r for r, sg in zip(ranks, pat) if sg < 0)) for pat in pats
                   if sum(r for r, sg in zip(ranks, pat) if sg < 0) <= 3.5})
    print("  Wilcoxon: sets of negative ranks with sum <= 3.5:", sets)
    assert sets == [(), (1.0,), (1.0, 2.5), (2.5,)]     # (2.5,) and (1, 2.5) each arise from topic 6 or topic 9
    assert sum(1 for pat in pats if sum(r for r, sg in zip(ranks, pat) if sg < 0) <= 3.5) == 6
    cnt_r, tot_r = randomization_exact(d)
    assert (cnt_r, tot_r) == (14, 1024)
    check("sign test, 8 of 10", binom_two_sided(8, 10), 0.109)
    # the unpaired t statistic of the Cranfield stemming comparison from its inputs: the unrounded
    # values that ../cranfield/significance.py stores in data/significance.json
    DBAR, SD_STEM, SD_NOSTEM, S_D = 0.024341580272093502, 0.2393518358741409, 0.2277469026217551, 0.10933431914980772
    se_unpaired = math.sqrt(SD_STEM ** 2 / 225 + SD_NOSTEM ** 2 / 225)
    t_unpaired = DBAR / se_unpaired
    check("unpaired standard error", se_unpaired, 0.02203, 5e-6)
    check("unpaired t", t_unpaired, 1.1051, 5e-5)
    n80_stem = (1.959964 + 0.841621) ** 2 * (S_D / DBAR) ** 2
    check("topics for 80% power, stemming, unrounded inputs", n80_stem, 158.4, 0.05)
    check("the same from the four-figure values printed in the article", (1.959964 + 0.841621) ** 2 * (0.1093 / 0.0243) ** 2, 158.8, 0.05)
    check("sign test on Cranfield, 129 wins of 212", binom_two_sided(129, 212), 0.0019, 5e-5)
    # a second example: nine small gains and one large loss
    d2 = [0.01] * 9 + [-0.20]
    m2, s2, t2, p2 = paired_t(d2)
    check("second example: mean difference", m2, -0.011, 1e-9)
    check("second example: s_d", s2, 0.0664, 5e-5)
    check("second example: t", t2, -0.524)
    check("second example: t-test p", p2, 0.613)
    check("second example: sign test p (9 of 10)", binom_two_sided(9, 10), 0.021)
    c2, n2 = randomization_exact(d2)
    assert (c2, n2) == (1024, 1024)
    wm2, wp2, cnt2, tot2, ranks2, _ = wilcoxon_exact(d2)
    assert (wm2, wp2, cnt2) == (10.0, 45.0, 94)
    check("second example: Wilcoxon p", cnt2 / tot2, 0.092)
    # a 95% interval for the second example
    check("second example: standard error", s2 / math.sqrt(10), 0.0210)
    check("second example: interval low", m2 - 2.262 * s2 / math.sqrt(10), -0.059)
    check("second example: interval high", m2 + 2.262 * s2 / math.sqrt(10), 0.037)
    # five variants
    check("family-wise rate, five tests at 0.05", 1 - 0.95 ** 5, 0.226)
    check("Bonferroni level for five", 0.05 / 5, 0.01, 1e-12)
    check("Sakai: ten systems, 45 pairs at 0.05", 1 - 0.95 ** 45, 0.90, 5e-3)
    # the article's randomization_test with seed 0 (the code block, run as printed)
    sig = (ROOT / 'app/content/library/significance-testing.md').read_text(encoding='utf-8')
    code = re.search(r"```python\n(import random\n.*?)```", sig, re.S).group(1)
    ns = {}
    exec(code, ns)
    check("the article's randomization_test, seed 0", ns['randomization_test'](A, B), 0.0146, 5e-5)
    # why the shifted bootstrap's null distribution is narrower: the two spreads, ten-topic example
    n = len(d)
    sum_sq = sum(x * x for x in d)
    scatter = sum((x - m) ** 2 for x in d)
    check("sum of d_i^2", sum_sq, 0.0214, 5e-5)
    check("scatter term", scatter, 0.00844, 5e-6)
    check("extra term n * dbar^2", n * m * m, 0.01296, 5e-6)
    assert abs(sum_sq - (scatter + n * m * m)) < 1e-12
    check("extra term over scatter term", n * m * m / scatter, 1.54, 5e-3)
    assert abs(n * m * m / scatter - n / (n - 1) * (m / s) ** 2) < 1e-12
    check("dbar / s_d", m / s, 1.18, 5e-3)
    check("s_d of the ten differences", s, 0.0306, 5e-5)
    check("randomization null SD", math.sqrt(sum_sq) / n, 0.0146, 5e-5)
    check("shifted bootstrap null SD", math.sqrt(scatter) / n, 0.0092, 5e-5)
    # Cranfield stemming: dbar/s_d and the extra term (about 5% of the scatter term)
    check("Cranfield dbar / s_d", DBAR / S_D, 0.22, 5e-3)
    check("Cranfield extra term over scatter term", 225 / 224 * (DBAR / S_D) ** 2, 0.05, 5e-3)
    # the edge of significance at ten and at fifty topics
    def t_crit(df):
        lo, hi = 1.0, 4.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if t_two_sided_p(mid, df, 20000) > 0.05 else (lo, mid)
        return (lo + hi) / 2
    tc9, tc49 = t_crit(9), t_crit(49)
    check("critical t, 9 df", tc9, 2.262); check("critical t, 49 df", tc49, 2.010)
    check("dbar/s_d at the edge, ten topics", tc9 / math.sqrt(10), 0.72, 5e-3)
    check("dbar/s_d at the edge, fifty topics", tc49 / math.sqrt(50), 0.28, 5e-3)
    check("extra term at the edge, ten topics", tc9 ** 2 / 9, 0.57, 5e-3)
    check("extra term at the edge, fifty topics", tc49 ** 2 / 49, 0.08, 5e-3)
    # "Pairing shrinks the scatter": AP's standard deviation across queries is 0.24 with the stemmer and 0.23 without
    check("standard deviation of AP, stemmed", SD_STEM, 0.24, 5e-3)
    check("standard deviation of AP, unstemmed", SD_NOSTEM, 0.23, 5e-3)
    assert 9 <= SD_NOSTEM / DBAR and SD_STEM / DBAR <= 11
    # ---- the significance article's own text: every number of its worked problems and of the passages
    # added in the reference pass is formatted from the computed value and must appear in the Markdown
    closing = '\n## A test answers the question its statistic asks\n'
    assert '\n## Worked problems\n' in sig and closing in sig, "the article's headings changed: update the split"
    wp = sig.split('## Worked problems')[1].split(closing)[0]

    def stated(text, where, *strings):
        for st in strings:
            if st not in text:
                raise SystemExit(f"the article ({where}) does not state {st!r}")
        print(f"  ok  article states ({where}):", ", ".join(strings))

    stated(sig, "unpaired t", f"= {t_unpaired:.3f},", f"{se_unpaired:.5f}", f"rounds to {t_unpaired:.2f}",
           f"({t_unpaired:.4f} before rounding", f"{SD_STEM:.4f}^2", f"{SD_NOSTEM:.4f}^2", f"{DBAR:.5f}")
    stated(sig, "planning", f"script gives {n80_stem:.1f}", f"product is {(1.959964 + 0.841621) ** 2 * (0.1093 / 0.0243) ** 2:.1f}")
    stated(sig, "t-test p", f"is {p:.4f}", "critical value for 9 degrees of freedom is 3.690")
    stated(sig, "sign test", "56/1024", f"p = 112/1024 = {binom_two_sided(8, 10):.3f}")
    stated(sig, "Wilcoxon list", f"{cnt}/1024 = {cnt / 1024:.3f}", "Six and six make 12")
    # Problem 1
    stated(wp, "problem 1", f"$p = {binom_two_sided(9, 10):.3f}$", f"22/1024 = {22 / 1024:.3f}",
           f"= {m2:.3f}$", f"s_d = {s2:.4f}$", f"= {s2 / math.sqrt(10):.4f}$", f"= {t2:.3f}$", f"$p = {p2:.2f}$",
           f"[{m2 - 2.262 * s2 / math.sqrt(10):.3f}, {m2 + 2.262 * s2 / math.sqrt(10):.3f}]",
           f"W^- = {wm2:.0f}$", f"W^+ = {wp2:.0f}$", f"{cnt2 // 2} patterns", f"{cnt2}/1024 = {cnt2 / tot2:.3f}",
           f"{sum((x - m2) ** 2 for x in d2):.5f}", "$p = 1$")
    assert c2 == n2
    # Problem 2
    zz = (128.5 - 106) / (math.sqrt(212) / 2)
    stated(wp, "problem 2", f"$p = {binom_two_sided(129, 212):.4f}$", f"= {math.sqrt(212) / 2:.2f}$", f"= {zz:.2f}$",
           f"two-sided tail of {math.erfc(zz / math.sqrt(2)):.4f}")
    # Problem 4
    stated(wp, "problem 4", f"= {1 - 0.95 ** 5:.3f}$", f"= {0.95 ** 5:.3f}$", f"= {1 - 0.99 ** 5:.3f}$", "0.05/5 = 0.01")
    # negative grades in ndcg_at: gain 0, never a subtraction
    check("ndcg_at with a negative grade", ndcg_at(['x', 'y'], {'x': -1, 'y': 2}, 2), 1 / math.log2(3) , 1e-12)
    assert ndcg_at(['x', 'y'], {'x': -1, 'y': 2}, 2) == ndcg_at(['x', 'y'], {'x': 0, 'y': 2}, 2)
    assert ndcg_at(['x', 'y'], {'x': -1, 'y': 2}, 2, exponential=True) == ndcg_at(['x', 'y'], {'x': 0, 'y': 2}, 2, exponential=True)

    # ------------------------------------------------------------------ implementing-evaluation-measures
    print("\n-- implementing-evaluation-measures")
    art = (ROOT / 'app/content/library/implementing-evaluation-measures.md').read_text(encoding='utf-8')
    block = re.search(r"```python\n(.*?)```", art, re.S).group(1)
    n_lines = len(block.rstrip('\n').split('\n'))
    print("  lines in the article's code block:", n_lines)
    assert n_lines == 73
    # the second worked query evaluated at k = 3
    qrels = read_qrels([f"2 0 d{k:02d} {r}" for k, r in enumerate(Q2, 1)])
    run = read_run([f"2 Q0 d{k:02d} {k} {20 - k} demo" for k in range(1, 11)])
    per, _ = evaluate(qrels, run, k=3)
    print("  query 2 at k = 3:", {mname: r3(v) for mname, v in per["2"].items()})
    check("P@3", per["2"]["P@3"], 0.333); check("R@3", per["2"]["R@3"], 0.333)
    check("nDCG@3", per["2"]["nDCG@3"], 0.296); check("AP", per["2"]["AP"], 0.425); check("RR", per["2"]["RR"], 0.5)
    # interpolation with R = 4: relevant at ranks 1, 4, 5 and 10
    Q4 = [1, 0, 0, 1, 1, 0, 0, 0, 0, 1]
    tb, te = interpolated(Q4, 4, LEVELS), trec_eval_iprec(Q4, 4, LEVELS)
    print("  R = 4 textbook ", [r3(x) for x in tb], "mean", r3(sum(tb) / 11))
    print("  R = 4 trec_eval", [r3(x) for x in te], "mean", r3(sum(te) / 11))
    assert all(b >= a - 1e-12 for a, b in zip(tb, te))
    # Problem 2: both rows, their means, 10.0's counts, where they differ; 9.0.8 equals the textbook
    assert tb == [1, 1, 1, 0.6, 0.6, 0.6, 0.6, 0.6, 0.4, 0.4, 0.4]
    assert te == [1, 1, 1, 1, 0.6, 0.6, 0.6, 0.6, 0.6, 0.4, 0.4]
    check("Problem 2 textbook 11-point mean", sum(tb) / 11, 0.655)
    check("Problem 2 trec_eval 10.0 11-point mean", sum(te) / 11, 0.709)
    assert [math.floor(l * 4 + 0.5) for l in LEVELS] == [0, 0, 1, 1, 2, 2, 2, 3, 3, 4, 4]
    assert [LEVELS[i] for i in range(11) if tb[i] != te[i]] == [0.3, 0.8]
    assert [int(l * 4 + 0.9) for l in LEVELS] == [math.ceil(round(l * 4, 9)) for l in LEVELS]
    assert trec_eval_iprec_v9(Q4, 4, LEVELS) == tb
    # GMAP with trec_eval's floor when one topic scores zero
    aps = [ap_list(Q1, R1), ap_list(Q2, R2), 0.0]
    gmap = math.exp(sum(math.log(max(x, 1e-5)) for x in aps) / 3)
    check("GMAP with a zero topic (floor 0.00001)", gmap, 0.013)
    check("MAP of the same three topics", sum(aps) / 3, 0.316)
    # the tie example: mean AP over the 24 equally likely orders of the tied block
    tq = {"10": 1, "7": 1, "8": 0, "9": 0, "12": 1}
    vals = [average_precision(["12"] + list(pm) + ["11"], tq) for pm in itertools.permutations(["10", "7", "8", "9"])]
    print("  tie example: distinct AP values", sorted({round(v, 3) for v in vals}), "mean", r3(sum(vals) / 24))
    check("expected AP under a random tie-break", sum(vals) / 24, 0.841)
    # the measures added to measures.py
    check("RBP p = 0.8 of the worked ranking", rbp(Q1, 0.8), 0.427)
    check("its residual at depth 10", rbp_residual(Q1, 0.8), 0.107)
    check("ERR of the graded example", err([3, 2, 3, 0, 1, 2], 3), 0.922)

    # ------------------------------------------------------------------ numbers that need Cranfield
    print("\n-- Cranfield (needs nltk and the cached Cranfield files)")
    try:
        from cranruns import Cranfield
        c = Cranfield()
    except Exception as ex:                                  # noqa: BLE001
        print("  skipped:", type(ex).__name__, ex)
        return
    qids = c.qids()
    nrel = {q: sum(1 for g in c.qrels[q].values() if g > 0) for q in qids}
    ceiling = sum(min(nrel[q], 10) / 10 for q in qids) / len(qids)
    check("P@10 ceiling = mean of min(R_q, 10)/10", ceiling, 0.605)
    assert sum(1 for q in qids if nrel[q] < 10) == 173
    rank = {q: c.ranking('BM25', q) for q in qids}
    isrel = lambda q, d: c.qrels[q].get(d, 0) > 0
    p10 = sum(sum(isrel(q, d) for d in rank[q][:10]) / 10 for q in qids) / len(qids)
    check("BM25 mean P@10", p10, 0.234)
    check("share of the ceiling", p10 / ceiling, 0.387)
    for k in (10, 100, 1000):
        rk = sum(sum(isrel(q, d) for d in rank[q][:k]) / nrel[q] for q in qids) / len(qids)
        sk = sum(1 for q in qids if any(isrel(q, d) for d in rank[q][:k])) / len(qids)
        print(f"  BM25 mean recall@{k} {rk:.3f}   success@{k} {sk:.3f}")
        want_r, want_s = {10: (0.397, 0.858), 100: (0.737, 0.969), 1000: (0.952, 0.982)}[k]
        check(f"BM25 recall@{k}", rk, want_r); check(f"BM25 success@{k}", sk, want_s)
    missing = [q for q in qids if not any(isrel(q, d) for d in rank[q])]
    assert missing == ['13', '22', '31', '44']
    scored = {q: c.scores('BM25', q) for q in missing}
    assert [any(d in scored[q] for d, g in c.qrels[q].items() if g > 0) for q in missing] == [False, False, True, False]
    full31 = c.ranking('BM25', '31', depth=5000)
    assert [full31.index(d) + 1 for d, g in c.qrels['31'].items() if g > 0] == [1171]
    s1 = sum(1 for q in qids if isrel(q, rank[q][0]))
    assert s1 == 73
    check("success@1", s1 / 225, 0.324)
    # nDCG@10 of BM25 on query 1, gain 5 - grade
    g = lambda q, d: (5 - c.raw_qrels[q][d]) if c.raw_qrels[q].get(d, 0) > 0 else 0
    top = [g('1', d) for d in rank['1'][:10]]
    pool = sorted((g('1', d) for d in c.raw_qrels['1']), reverse=True)
    print("  query 1, BM25 top ten gains:", top, " judged gains:", collections_counter(pool))
    print(f"  DCG@10 {dcg(top):.3f}  IDCG@10 {dcg(pool, 10):.3f}  nDCG@10 {dcg(top) / dcg(pool, 10):.3f}"
          f"   binary: DCG {dcg([1 if x else 0 for x in top]):.3f} IDCG {dcg([1] * 10):.3f}"
          f" nDCG {dcg([1 if x else 0 for x in top]) / dcg([1] * 10):.3f}")
    assert top == [2, 0, 3, 2, 0, 0, 0, 0, 0, 0] and collections_counter(pool) == {3: 7, 2: 14, 1: 7, 0: 1}
    check("query 1 DCG@10", dcg(top), 4.361); check("query 1 IDCG@10", dcg(pool, 10), 12.725)
    check("query 1 nDCG@10", dcg(top) / dcg(pool, 10), 0.343)
    check("query 1 binary nDCG@10", dcg([1 if x else 0 for x in top]) / dcg([1] * 10), 0.425)
    # topics for 80% power, TF-IDF against the BIM
    apq = {m_: [average_precision(c.ranking(m_, q), c.qrels[q]) for q in qids] for m_ in ('TF-IDF', 'BIM')}
    dd = [a - b for a, b in zip(apq['TF-IDF'], apq['BIM'])]
    md, sd_, td, _ = paired_t(dd)
    n80 = (1.959964 + 0.841621) ** 2 * (sd_ / md) ** 2
    print(f"  TF-IDF - BIM: mean {md:.4f} s_d {sd_:.4f} effect size {md / sd_:.3f} topics for 80% power {n80:.1f}")
    check("TF-IDF - BIM mean difference", md, 0.0737, 5e-5); check("its s_d", sd_, 0.1579, 5e-5)
    check("topics for 80% power, TF-IDF against BIM", n80, 36.0, 0.05)
    sig = (ROOT / 'app/content/library/significance-testing.md').read_text(encoding='utf-8')
    wp3 = sig.split('**Problem 3')[1].split('**Problem 4')[0]
    for st in (f"{md:.4f}", f"{sd_:.4f}", f"= {md / sd_:.3f}$", f"= {n80:.1f}."):
        assert st in wp3, f"the article (problem 3) does not state {st!r}"
    print("  ok  article states (problem 3) the mean, s_d, effect size and topic count")


def inferred_ap(rels, R):
    """Inferred AP (Yilmaz and Aslam, 2006) without smoothing, every result taken to be in the pool:
    for a judged relevant document at rank k, 1/k + ((k-1)/k) * rel/(rel + nonrel) over the judged
    documents above it (1/k alone when none above is judged). Unretrieved relevant documents add 0."""
    total = 0.0
    for k, r in enumerate(rels, 1):
        if r == 1:
            above = [x for x in rels[:k - 1] if x is not None]
            frac = sum(above) / len(above) if above else 0.0
            total += 1 / k + (k - 1) / k * frac
    return total / R


def reference_pass_extra():
    print('\n== Reference pass (Nov 2026), further checks')
    part = [1, None, 1, None, 0, 1, 0, 0, 1, 0]
    terms = []
    for k in (1, 3, 6, 9):
        above = [x for x in part[:k - 1] if x is not None]
        terms.append(1 / k + (k - 1) / k * (sum(above) / len(above) if above else 0.0))
    for got, want in zip(terms, (1.0, 1.0, 0.722, 0.556)):
        check("inferred AP term", got, want)
    check("inferred AP, ranks 2 and 4 unjudged", inferred_ap(part, R1), 0.656)
    check("inferred AP with complete judgments is AP", inferred_ap(Q1, R1), ap_list(Q1, R1), 1e-12)
    # AP and R-precision can order two rankings differently (R = 4)
    a, b = [1, 0, 0, 0, 1, 1, 1], [0, 1, 1, 1]
    check("AP, relevant at 1, 5, 6, 7", ap_list(a, 4), 0.618); check("AP, relevant at 2, 3, 4", ap_list(b, 4), 0.479)
    assert r_precision(a, 4) == 0.25 and r_precision(b, 4) == 0.75
    # ideal built from the retrieved documents only (binary worked ranking)
    check("IDCG@10 from the four retrieved relevant documents", dcg([1] * 4), 2.562)
    check("inflated nDCG@10", dcg(Q1) / dcg([1] * 4), 0.842)
    disc = [1 / math.log2(i + 1) for i in range(1, 11)]
    check("sum of the first seven discount factors", sum(disc[:7]), 3.638)
    check("sum of discount factors 8 to 10", sum(disc[7:]), 0.906)
    # sign test on Cranfield: normal approximation with continuity correction
    z = (128.5 - 106) / (math.sqrt(212) / 2)
    check("z", z, 3.09, 5e-3)
    check("two-sided normal tail", math.erfc(z / math.sqrt(2)), 0.0020, 5e-5)
    check("five independent tests at 0.01", 1 - 0.99 ** 5, 0.049)
    check("ratio of topic counts", 158.4 / 36.0, 4.4, 0.05); check("squared ratio of effect sizes", (0.467 / 0.223) ** 2, 4.4, 0.05)
    # GMAP floors
    prod = ap_list(Q1, R1) * ap_list(Q2, R2)
    check("GMAP with floor 0.001", (prod * 1e-3) ** (1 / 3), 0.061)
    check("GMAP ratio", math.sqrt(prod) / (prod * 1e-5) ** (1 / 3), 36, 0.5)
    # the six equally likely AP values of the tie example
    six = sorted((1 + 2 / i + 3 / j) / 3 for i, j in itertools.combinations((2, 3, 4, 5), 2))
    assert [round(v, 3) for v in six] == [0.7, 0.756, 0.806, 0.867, 0.917, 1.0]
    check("their mean", sum(six) / 6, 0.841)
    # test-collections one-liners
    check("pairs per relevant pair", 315000 / 1612, 195, 0.5)
    # the line count of measures.py quoted in implementing-evaluation-measures
    n_file = len((Path(__file__).resolve().parent / 'measures.py').read_text(encoding='utf-8').rstrip('\n').split('\n'))
    art = (ROOT / 'app/content/library/implementing-evaluation-measures.md').read_text(encoding='utf-8')
    print("  measures.py lines:", n_file)
    assert f"({n_file} lines in all)" in art, "update the line count quoted in the article"


def collections_counter(xs):
    out = {}
    for x in xs:
        out[x] = out.get(x, 0) + 1
    return out


if __name__ == "__main__":
    precision_and_recall()
    ranked()
    map_article()
    ndcg_article()
    implementing()
    reference_pass_extra()
    reference_pass()
    print("\nall checks passed")
