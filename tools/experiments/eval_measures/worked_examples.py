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


def implementing():
    print("\n== implementing-evaluation-measures ==")
    # the code in the article is the code in measures.py
    art = (ROOT / 'app/content/wiki/implementing-evaluation-measures.md').read_text(encoding='utf-8')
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
    # range over all orderings of the tied block
    vals = sorted({round(average_precision(["12"] + list(p) + ["11"], tq), 6) for p in itertools.permutations(["10", "7", "8", "9"])})
    print("    AP over all 24 orders of the tied block: min", vals[0], "max", vals[-1])

    # --- interpolated precision: textbook vs trec_eval on query 2 (R = 3) ---
    tb = interpolated(Q2, R2, LEVELS); te = trec_eval_iprec(Q2, R2, LEVELS)
    print("  Q2 11-pt textbook ", [r3(x) for x in tb], "mean", r3(sum(tb) / 11))
    print("  Q2 11-pt trec_eval", [r3(x) for x in te], "mean", r3(sum(te) / 11))
    tb1 = interpolated(Q1, R1, LEVELS); te1 = trec_eval_iprec(Q1, R1, LEVELS)
    print("  Q1 same?", all(abs(a - b) < 1e-12 for a, b in zip(tb1, te1)))

    # --- unjudged documents: Q1 where ranks 2 and 4 are unjudged rather than judged nonrelevant ---
    judged = {f"d{k}": r for k, r in enumerate(Q1, 1) if k not in (2, 4)}
    judged.update({"dx": 1})  # the never-retrieved relevant document
    ranking = [f"d{k}" for k in range(1, 11)]
    condensed = [d for d in ranking if d in judged]
    print("  unjudged at ranks 2 and 4: AP as nonrelevant", r3(average_precision(ranking, judged)),
          " condensed (trec_eval -J)", r3(average_precision(condensed, judged)),
          " P@5", r3(precision_at(ranking, judged, 5)), "condensed P@5", r3(precision_at(condensed, judged, 5)))

    # --- topics missing from the run: trec_eval default vs -c ---
    ap = {"1": ap_list(Q1, R1), "2": ap_list(Q2, R2), "3": 0.0}
    print("  topic 3 in qrels but absent from the run: mean over run topics", r3((ap["1"] + ap["2"]) / 2),
          " with -c", r3(sum(ap.values()) / 3))


if __name__ == "__main__":
    precision_and_recall()
    ranked()
    map_article()
    ndcg_article()
    implementing()
    print("\nall checks passed")
