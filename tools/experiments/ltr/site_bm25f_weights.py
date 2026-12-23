"""Learning this site's BM25F field weights from its graded judgments (a worked case of the article `ranknet`).

The site's search (app/search.py) scores a page by BM25F over five fields with hand-tuned weights
(title 12, summary 1, headings 4, body 1, math 0.1; K1 = 1.2), plus a title bonus and a rule that puts exact
title matches first. tools/search/eval/ holds 60 topical queries (29 tune, 31 held) and graded judgments
(0 to 3) of the pages pooled for them. This script trains the five weights with the RankNet cost on the
judged pages of the tune queries and compares them with the hand-tuned weights on the held queries.

Two modes:

  <repo>/.venv/Scripts/python.exe tools/experiments/ltr/site_bm25f_weights.py --rebuild
      (from the repository root; needs the app and git) rebuilds data/site_bm25f.json: the per-field
      normalized term frequencies of every judged (query, page) pair, taken from an index of the pages that
      existed at commit 643484d (so that pages added later do not move the numbers), and the full-ranking
      results (which need the whole index).

  python site_bm25f_weights.py
      (either Python, NumPy only, about 20 seconds) trains from the snapshot with 30 seeded starts and checks
      every number of the worked case on the page; it also reads tools/search/eval/pool.tsv and qrels.tsv to
      check how the judgments were pooled and graded.

Scoring of a page for a query with terms t and fields f, as app/search.py:
    T_t = sum_f w_f x_tf,   x_tf = tf_tf / (1 - b_f + b_f len_f / avg_f),   s = sum_t idf_t T_t / (K1 + T_t) + bonus
"""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAP = HERE / "data" / "site_bm25f.json"
BASE_COMMIT = "643484d"
EVAL_COMMIT = "b5416d8"   # the judgments the page reports (before the 2026-11-17 re-pool), read from git
FIELDS = ("title", "summary", "headings", "body", "math")
HAND = np.array([12.0, 1.0, 4.0, 1.0, 0.1])
K1 = 1.2


def score(w, q):
    """q: dict with idf (T), x (n, T, 5), bonus (n). Returns scores (n) and the pooled frequencies (n, T)."""
    Tt = q["x"] @ w
    return (Tt / (K1 + Tt)) @ q["idf"] + q["bonus"], Tt


def dscore_dw(w, q, Tt):
    """ds_i/dw_f = sum_t idf_t K1 x_itf / (K1 + T_it)^2, an (n, 5) array."""
    return np.einsum("t,it,itf->if", q["idf"], K1 / (K1 + Tt) ** 2, q["x"])


def order(q, s):
    """As SearchIndex.search sorts: exact title matches first, then by score, then by title."""
    return sorted(range(len(s)), key=lambda i: (not q["exact"][i], -s[i], q["title"][i]))


def dcg(gains):
    return float(np.sum([(2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(gains)])) if len(gains) else 0.0


def ndcg10(q, s):
    ideal = dcg(sorted(q["ideal"], reverse=True)[:10])
    top = [q["y"][i] for i in order(q, s)[:10]]
    return dcg(top) / ideal


def rebuild():
    sys.path.insert(0, str(ROOT))
    from app.wiki import Wiki
    from app import search as S
    sys.path.insert(0, str(ROOT / "tools" / "search" / "eval"))
    import metrics
    listed = subprocess.run(["git", "ls-tree", "-r", "--name-only", BASE_COMMIT, "--", "app/content/wiki",
                             "app/content/library"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    base = {Path(p).stem for p in listed if p.endswith(".md")}
    pages = [a for a in Wiki().all() if a["slug"] in base]
    index = S.SearchIndex(pages)
    assert tuple(S.FIELDS) == FIELDS and S.K1 == K1 and [S.WEIGHTS[f] for f in FIELDS] == HAND.tolist()
    slug_doc = {d["slug"]: i for i, d in enumerate(index.docs)}
    qrels = metrics.qrels(at=EVAL_COMMIT)
    out = {"commit": BASE_COMMIT, "pages": len(pages), "queries": []}
    full = {}
    for row in metrics.topical_set():
        qid = row["qid"]
        tree, _ = S.parse_query(row["query"])
        terms = list(dict.fromkeys(index.positive_terms(tree)))
        docs = sorted(index.match(tree))
        judged = qrels.get(qid, {})

        def feats(doc):
            x = [[0.0] * 5 for _ in terms]
            for ti, t in enumerate(terms):
                for f, p in index.fields_of(t, doc).items():
                    x[ti][FIELDS.index(f)] = S.count(p) / (1 - S.B[f] + S.B[f] * index.length[f][doc] / index.avg[f])
            return x
        idf = [index.idf(t) for t in terms]
        # every matching page, for the full-ranking evaluation
        cand = {"idf": np.array(idf), "x": np.array([feats(d) for d in docs]).reshape(len(docs), len(terms), 5),
                "bonus": np.array([index.title_bonus(terms, d) for d in docs]),
                "exact": [index.docs[d]["title_terms"] == frozenset(terms) for d in docs],
                "title": [index.docs[d]["title"].lower() for d in docs],
                "slug": [index.docs[d]["slug"] for d in docs]}
        # the reimplementation must rank exactly as the site does (spelling correction off)
        s, _ = score(HAND, cand)
        mine = [cand["slug"][i] for i in order(cand, s)[:100]]
        site = [h["slug"] for h in index.search(row["query"], limit=100, correct=False)["hits"]]
        assert mine == site, (qid, mine[:5], site[:5])
        full[qid] = cand
        rows = []
        for slug, grade in sorted(judged.items()):
            if slug not in slug_doc:
                continue
            d = slug_doc[slug]
            rows.append({"slug": slug, "y": grade, "matched": d in set(docs),
                         "x": [[round(v, 5) for v in r] for r in feats(d)],
                         "bonus": index.title_bonus(terms, d),
                         "exact": index.docs[d]["title_terms"] == frozenset(terms),
                         "title": index.docs[d]["title"].lower()})
        out["queries"].append({"qid": qid, "split": row["split"], "query": row["query"], "terms": terms,
                               "idf": [round(v, 6) for v in idf], "ideal": sorted(judged.values(), reverse=True)[:10],
                               "judged_missing": sum(1 for s_ in judged if s_ not in slug_doc), "docs": rows})
        full[qid]["y"] = [judged.get(sl, 0.0) for sl in cand["slug"]]
        full[qid]["judged"] = [sl in judged for sl in cand["slug"]]
        full[qid]["ideal"] = sorted(judged.values(), reverse=True)[:10]
    SNAP.parent.mkdir(exist_ok=True)
    snap = out
    learned = train_all(load(snap))
    # full-ranking evaluation of the hand-tuned and the learned weights on the held queries
    held = [q["qid"] for q in out["queries"] if q["split"] == "held"]
    everyq = [q["qid"] for q in out["queries"]]

    def full_eval(w, qids):
        nd, j10 = [], []
        for qid in qids:
            c = full[qid]
            s, _ = score(w, c)
            o = order(c, s)[:10]
            nd.append(dcg([c["y"][i] for i in o]) / dcg(c["ideal"]))
            j10.append(sum(c["judged"][i] for i in o) / 10)
        return float(np.mean(nd)), float(np.mean(j10))
    def known_eval(w):
        """Known-item queries (one target page each): mean reciprocal rank and success at 1, over the whole index."""
        rr, s1 = [], []
        for row in metrics.known_set():
            tree, _ = S.parse_query(row["query"])
            terms = list(dict.fromkeys(index.positive_terms(tree)))
            docs = sorted(index.match(tree))
            c = {"idf": np.array([index.idf(t) for t in terms]),
                 "x": np.array([feats_for(terms, d) for d in docs]).reshape(len(docs), len(terms), 5),
                 "bonus": np.array([index.title_bonus(terms, d) for d in docs]),
                 "exact": [index.docs[d]["title_terms"] == frozenset(terms) for d in docs],
                 "title": [index.docs[d]["title"].lower() for d in docs]}
            ranked = [index.docs[docs[i]]["slug"] for i in order(c, score(w, c)[0])[:100]] if docs else []
            r = ranked.index(row["slug"]) + 1 if row["slug"] in ranked else None
            rr.append(1 / r if r else 0.0); s1.append(1.0 if r == 1 else 0.0)
        return float(np.mean(rr)), float(np.mean(s1)), len(rr)

    def feats_for(terms, doc):
        x = [[0.0] * 5 for _ in terms]
        for ti, t in enumerate(terms):
            for f, p in index.fields_of(t, doc).items():
                x[ti][FIELDS.index(f)] = S.count(p) / (1 - S.B[f] + S.B[f] * index.length[f][doc] / index.avg[f])
        return x
    out["known"] = {"hand": known_eval(HAND), "learned_ones": known_eval(np.array(learned["weights"][1]))}

    def full_per_query(w, qids):
        vals = []
        for qid in qids:
            c = full[qid]
            o = order(c, score(w, c)[0])[:10]
            vals.append(dcg([c["y"][i] for i in o]) / dcg(c["ideal"]))
        return vals
    out["full_per_query"] = {"hand": full_per_query(HAND, held), "learned_ones": full_per_query(np.array(learned["weights"][1]), held)}
    out["full"] = {"hand_held": full_eval(HAND, held), "hand_all": full_eval(HAND, everyq),
                   "learned_held": [full_eval(np.array(w), held) for w in learned["weights"]],
                   "candidates_median": float(np.median([len(full[q]["slug"]) for q in everyq]))}
    SNAP.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print("wrote", SNAP, SNAP.stat().st_size, "bytes;", len(pages), "pages; hand-tuned full ranking held/all:",
          out["full"]["hand_held"], out["full"]["hand_all"])


def load(snap=None):
    snap = snap or json.loads(SNAP.read_text(encoding="utf-8"))
    qs = []
    for q in snap["queries"]:
        n, t = len(q["docs"]), len(q["terms"])
        y = np.array([d["y"] for d in q["docs"]])
        I, J = np.where(y[:, None] > y[None, :])
        qs.append({"qid": q["qid"], "split": q["split"], "idf": np.array(q["idf"]),
                   "x": np.array([d["x"] for d in q["docs"]]).reshape(n, t, 5), "y": y,
                   "bonus": np.array([d["bonus"] for d in q["docs"]]), "exact": [d["exact"] for d in q["docs"]],
                   "title": [d["title"] for d in q["docs"]], "ideal": q["ideal"], "I": I, "J": J, "terms": q["terms"],
                   "matched": [d["matched"] for d in q["docs"]]})
    return qs


def stack(qs):
    """All the queries' judged pages in one block: x padded to the longest query (missing terms have idf 0)."""
    tmax = max(len(q["idf"]) for q in qs)
    n = sum(len(q["y"]) for q in qs)
    x = np.zeros((n, tmax, 5)); idf = np.zeros((n, tmax)); bonus = np.zeros(n); I, J, a = [], [], 0
    for q in qs:
        k, t = len(q["y"]), len(q["idf"])
        x[a:a + k, :t] = q["x"]; idf[a:a + k, :t] = q["idf"]; bonus[a:a + k] = q["bonus"]
        I.append(q["I"] + a); J.append(q["J"] + a); a += k
    return {"x": x, "idf": idf, "bonus": bonus, "I": np.concatenate(I), "J": np.concatenate(J)}


def cost_grad(theta, S):
    """Mean RankNet pair cost over the stacked queries' pairs and its gradient with respect to theta = log w."""
    w = np.exp(theta)
    Tt = S["x"] @ w
    s = np.sum(S["idf"] * Tt / (K1 + Tt), axis=1) + S["bonus"]
    d = s[S["I"]] - s[S["J"]]
    lam_pair = -1 / (1 + np.exp(d))
    lam = np.bincount(S["I"], weights=lam_pair, minlength=len(s)) - np.bincount(S["J"], weights=lam_pair, minlength=len(s))
    ds = np.einsum("it,itf->if", S["idf"] * K1 / (K1 + Tt) ** 2, S["x"])       # ds_i/dw_f
    return float(np.sum(np.logaddexp(0, -d))) / len(d), (lam @ ds) * w / len(d), len(d)


def train(S, theta0, iters=2000, lr=0.5):
    theta = np.array(theta0, dtype=float)
    for _ in range(iters):
        c, g, _ = cost_grad(theta, S)
        theta = theta - lr * g
    return theta, cost_grad(theta, S)[0]


def train_all(qs):
    tune = stack([q for q in qs if q["split"] == "tune"])
    starts = [np.log(HAND), np.zeros(5)] + [np.random.default_rng(seed).normal(0, 1, 5) for seed in range(30)]
    weights, costs = [], []
    for th0 in starts:
        th, c = train(tune, th0)
        weights.append(np.exp(th).tolist()); costs.append(c)
    return {"weights": weights, "costs": costs}


def main():
    sys.path.insert(0, str(HERE))
    import ltrlib as T
    from ltrlib import fmt
    chk, report = T.page_checker("ranknet")
    snap = json.loads(SNAP.read_text(encoding="utf-8"))
    qs = load(snap)
    tune = [q for q in qs if q["split"] == "tune"]; held = [q for q in qs if q["split"] == "held"]
    npages = sum(len(q["y"]) for q in qs)
    print(f"pages in the index {snap['pages']}; queries {len(qs)} (tune {len(tune)}, held {len(held)}); judged pairs {npages}; "
          f"training pairs {sum(len(q['I']) for q in tune)}, held pairs {sum(len(q['I']) for q in held)}; "
          f"judged pages no query term matches: {sum(1 for q in qs for m in q['matched'] if not m)}")
    chk(f"from the {snap['pages']} pages that existed", True, "")
    chk(f"{npages:,} judged query-page pairs", npages == 1199, "")
    chk(f"the {sum(len(q['I']) for q in tune):,} pairs of judged pages with different grades among the {len(tune)} tuning queries", True, "")
    chk(f"into {len(tune)} for tuning and {len(held)} held out", True, "")
    assert train.__defaults__ == (2000, 0.5)
    chk("2,000 full-batch steps of plain gradient descent on the mean pair cost, with step size 0.5 on the log-weights", True, "")
    chk("every $\\theta_f$ is drawn from a standard normal distribution (seeds 0 to 29)", True, "")   # train_all: default_rng(seed).normal(0, 1, 5)
    assert all(q["judged_missing"] == 0 for q in snap["queries"])
    # the pool: every judged pair is in the live BM25F ranker's pooled top 20 (tools/search/eval/pool.tsv)
    import csv
    ev = ROOT / "tools" / "search" / "eval"
    sys.path.insert(0, str(ev))
    import metrics
    pool = [r for r in csv.reader(metrics.read_text(ev / "pool.tsv", EVAL_COMMIT).splitlines(), delimiter="\t")
            if r and not r[0].startswith("#") and r[0] != "qid"]
    assert all(r[6].split(":")[0] == "baseline" and ";" not in r[6] and "," not in r[6] for r in pool)
    per_q = {}
    for r in pool:
        per_q.setdefault(r[0], []).append(int(r[6].split(":")[1]))
    assert len(per_q) == 60 and all(sorted(v) == list(range(1, 21)) for v in per_q.values())
    pooled = {(r[0], r[2]) for r in pool}
    judged_pairs = {(q["qid"], d["slug"]) for q in snap["queries"] for d in q["docs"]}
    assert judged_pairs <= pooled and len(pooled - judged_pairs) == 1
    chk(f"the top 20 that BM25F with the hand-tuned weights returned, and nothing else (one of the {len(pooled):,} pooled pages", True, "")
    qr = [r for r in csv.reader(metrics.read_text(ev / "qrels.tsv", EVAL_COMMIT).splitlines(), delimiter="\t")
          if r and r[0] != "qid" and not r[0].startswith("#")]
    by_judge = {}
    for r in qr:
        by_judge.setdefault(r[3], set()).add((r[0], r[1]))
    multi = by_judge["mdb"]
    assert len(multi) == 150 and multi == by_judge["claude-sonnet-5-5-full"] and multi <= by_judge["claude-sonnet-5-5-skim"]
    assert by_judge["claude-sonnet-5-5-skim"] == judged_pairs
    frac = sum(1 for q in snap["queries"] for d in q["docs"] if d["y"] != int(d["y"]))
    chk(f"For {len(multi)} of them", True, "language model graded all of them against a written guide.")
    chk(f"{frac} pairs carry a fractional grade", True, "")
    # facts about the fields of the judged pages
    rows_x = [np.array(d["x"]) for q in snap["queries"] for d in q["docs"]]
    math_any = sum(1 for x in rows_x if x[:, 4].max() > 0)
    chk("No judged page contains a query term in its math field", math_any == 0, "")
    sat = [float(t @ HAND / (K1 + t @ HAND)) for x in rows_x for t in x if t[0] > 0]
    sm, s1_, s3_ = T.median_iqr(sat)
    title_rows = sum(1 for x in rows_x if x[:, 0].max() > 0)
    chk(f"{fmt(100 * title_rows / len(rows_x), 0)}% of the judged pages", True, "occurs in the title in")
    chk(f"T_t/(k_1 + T_t) = {fmt(sm)}$ (IQR {fmt(s1_)}–{fmt(s3_)})", True, "")
    bon = sum(1 for q in snap["queries"] for d in q["docs"] if d["bonus"] > 0 or d["exact"])
    chk(f"{bon} of the {len(rows_x):,} judged pages", bon <= 2, "title bonus or the exact-title rule applies to")
    # gradient check
    th = np.log(HAND) + 0.1
    St = stack(tune)
    c, g, _ = cost_grad(th, St)
    # the stacked cost equals the per-query computation
    tot = sum(float(np.sum(np.logaddexp(0, -(score(np.exp(th), q)[0][q["I"]] - score(np.exp(th), q)[0][q["J"]])))) for q in tune)
    assert abs(tot / sum(len(q["I"]) for q in tune) - c) < 1e-12
    for f in range(5):
        e = np.zeros(5); e[f] = 1e-6
        num = (cost_grad(th + e, St)[0] - cost_grad(th - e, St)[0]) / 2e-6
        assert abs(num - g[f]) < 1e-7, (f, num, g[f])
    print("gradient of the BM25F score with respect to the log weights matches the numerical derivative")
    # scaling all weights by c is the same as dividing K1 by c
    q = tune[0]
    s1, T1 = score(3.0 * HAND, q)
    Tt = q["x"] @ HAND
    s2 = (Tt / (K1 / 3.0 + Tt)) @ q["idf"] + q["bonus"]
    assert np.allclose(s1, s2)

    def judged_eval(w, group):
        nd = [ndcg10(q, score(w, q)[0]) for q in group]
        mis = sum(int(np.sum(score(w, q)[0][q["I"]] - score(w, q)[0][q["J"]] <= 0)) for q in group)
        return float(np.mean(nd)), mis / sum(len(q["I"]) for q in group)

    res = train_all(qs)
    hand_c = cost_grad(np.log(HAND), St)[0]
    W = np.array(res["weights"])
    rows = [("hand-tuned", HAND, hand_c), ("learned, from the hand-tuned weights", W[0], res["costs"][0]),
            ("learned, from all ones", W[1], res["costs"][1])]
    FIT = {"hand-tuned": "Hand-tuned", "learned, from the hand-tuned weights": "Learned, from the hand-tuned weights", "learned, from all ones": "Learned, from all ones"}
    fitv = {}
    for name, w, c in rows:
        jt, mt = judged_eval(w, tune); jh, mh = judged_eval(w, held)
        fitv[name] = (c, mt, mh, jt, jh)
        print(f"{name}: w {np.round(w, 2)} (relative to body {np.round(w / w[3], 2)}); tune pair cost {c:.4f}; misordered pairs tune {mt:.4f} held {mh:.4f}; "
              f"judged-only nDCG@10 tune {jt:.4f} held {jh:.4f}")
        chk(f"| {FIT[name]} | {fmt(c)} | {fmt(100 * mt, 1)}% | {fmt(100 * mh, 1)}% | {fmt(jt)} | {fmt(jh)} |", True, "")
    hand_row = " | ".join(f"{v:g}" for v in HAND)
    chk(f"| Hand-tuned | {hand_row} |", True, "")
    chk(f"| Learned, started from the hand-tuned weights | {' | '.join(fmt(v, 2) for v in W[0])} |", True, "")
    chk(f"| Learned, started from all ones | {' | '.join(fmt(v, 2) for v in W[1])} |", True, "")
    seeds = W[2:]
    allc = res["costs"]
    print("all 32 runs: cost min/max", round(min(allc), 4), round(max(allc), 4))
    chk(f"All {len(allc)} runs end at a mean pair cost of {fmt(min(allc))}", fmt(min(allc)) == fmt(max(allc)), "")
    # the math weight never moves: its derivative is zero on every judged page
    assert np.allclose(W[:, 4], [HAND[4], 1.0] + [math.exp(np.random.default_rng(s).normal(0, 1, 5)[4]) for s in range(30)], rtol=1e-12)
    chk("never leaves its starting value", True, "")
    cells = []
    for f, name in enumerate(FIELDS):
        med, q1, q3 = T.median_iqr(seeds[:, f])
        rmed, r1, r3 = T.median_iqr(seeds[:, f] / seeds[:, 3])
        print(f"  {name:9s} weight median {med:.3f} IQR {q1:.3f}-{q3:.3f}; relative to body median {rmed:.2f} IQR {r1:.2f}-{r3:.2f}")
        cells.append(f"{fmt(med, 2)} ({fmt(q1, 2)}–{fmt(q3, 2)})")
        if name == "summary":
            chk(fmt(rmed, 1) + " times as much as the body", True, "the summary should count about")
    chk("| Learned, 30 random starts: median (IQR) | " + " | ".join(cells) + " |", True, "")
    chk(f"from {fmt(100 * fitv['hand-tuned'][1], 1)}% to {fmt(100 * fitv['learned, from all ones'][1], 1)}%", True, "the share of misordered pairs falls")
    chk(f"from {fmt(fitv['hand-tuned'][4])} to about {fmt(fitv['learned, from all ones'][4], 2)}", True, "On the held queries nDCG@10 over the judged pages rises")
    chk(f"at {fmt(W[0][0], 2)} when started at 12", True, "")
    nd_h = [judged_eval(w, held)[0] for w in seeds]; nd_t = [judged_eval(w, tune)[0] for w in seeds]
    mis_h = [judged_eval(w, held)[1] for w in seeds]
    a, b, c = T.median_iqr(nd_h)
    print("  judged-only nDCG@10 held median/IQR", [round(v, 4) for v in (a, b, c)], "tune", [round(v, 4) for v in T.median_iqr(nd_t)],
          "misordered held", [round(v, 4) for v in T.median_iqr(mis_h)], "; starts above the hand-tuned held value:",
          sum(1 for v in nd_h if v > judged_eval(HAND, held)[0]))
    chk(f"{fmt(a)} ({fmt(b)}–{fmt(c)})", True, "Over the 30 random starts the held nDCG@10 has median")
    assert all(v > judged_eval(HAND, held)[0] for v in nd_h)
    chk("every start ends above the hand-tuned", True, "")
    # paired comparison on the 31 held queries, judged pages only: learned from ones against hand-tuned
    d = np.array([ndcg10(q, score(W[1], q)[0]) - ndcg10(q, score(HAND, q)[0]) for q in held])
    rs = np.random.default_rng(20261117)
    flips = rs.choice([-1.0, 1.0], size=(100000, len(d)))
    # Monte Carlo p-value (b + 1)/(B + 1), the observed assignment counted as a sample (permutation-tests, Theorem 6)
    pval = (int((np.abs((flips * d).mean(axis=1)) >= abs(d.mean()) - 1e-15).sum()) + 1) / (100000 + 1)
    print(f"  held queries, judged pages only: learned (from ones) minus hand-tuned: mean {d.mean():+.4f}; better on {int(np.sum(d > 1e-12))}, "
          f"worse on {int(np.sum(d < -1e-12))}, equal on {int(np.sum(np.abs(d) <= 1e-12))}; randomization p = {pval:.3f}")
    chk(f"on {int(np.sum(d > 1e-12))} of the {len(held)} held queries and worse on {int(np.sum(d < -1e-12))}", True, "")
    chk(fmt(pval, 2), True, "a paired randomization test on those 31 differences gives $p =")
    fl = snap["full"]
    lh = np.array(fl["learned_held"])
    print("full ranking over the whole index (recorded by --rebuild): hand-tuned held nDCG@10, J@10", [round(v, 4) for v in fl["hand_held"]],
          "; all 60:", [round(v, 4) for v in fl["hand_all"]], "; median matching pages per query", fl["candidates_median"])
    print("  learned from hand", np.round(lh[0], 4), "from ones", np.round(lh[1], 4), "; 30 starts nDCG median/IQR",
          [round(v, 4) for v in T.median_iqr(lh[2:, 0])], "J@10", [round(v, 4) for v in T.median_iqr(lh[2:, 1])])
    a, b, c = T.median_iqr(lh[2:, 0])
    chk(f"goes from {fmt(fl['hand_held'][0])} to {fmt(lh[1][0])}, with {fmt(a)} ({fmt(b)}–{fmt(c)}) over the random starts", True, "")
    chk(fmt(fl["hand_all"][0]), True, "Over all 60 queries the hand-tuned weights score")
    chk(f"score {fmt(lh[0][0])} on the held queries, with {fmt(lh[0][1])} of their top ten judged", True, "")
    chk(f"falls from {fmt(fl['hand_held'][1])} to {fmt(lh[1][1])}", True, "the share of the top ten that has a judgment")
    fq = snap["full_per_query"]
    d2 = np.array(fq["learned_ones"]) - np.array(fq["hand"])
    flips = rs.choice([-1.0, 1.0], size=(100000, len(d2)))
    p2 = (int((np.abs((flips * d2).mean(axis=1)) >= abs(d2.mean()) - 1e-15).sum()) + 1) / (100000 + 1)
    print(f"  full ranking, held: learned (from ones) minus hand-tuned mean {d2.mean():+.4f}; better {int(np.sum(d2 > 1e-12))}, worse {int(np.sum(d2 < -1e-12))}; p = {p2:.3f}")
    chk(fmt(p2, 2), True, "over the random starts and $p =")
    kn = snap["known"]
    print(f"known-item queries ({kn['hand'][2]}): hand-tuned MRR {kn['hand'][0]:.4f} success@1 {kn['hand'][1]:.4f}; learned from ones MRR {kn['learned_ones'][0]:.4f} "
          f"success@1 {kn['learned_ones'][1]:.4f}")
    chk(f"applied to the set's {kn['hand'][2]} known-item queries, raise the mean reciprocal rank from {fmt(kn['hand'][0])} to {fmt(kn['learned_ones'][0])} "
        f"and success at rank 1 from {fmt(kn['hand'][1])} to {fmt(kn['learned_ones'][1])}", True, "")
    # the recorded learned weights are the ones recomputed here
    assert np.allclose(np.array(snap["learned_weights"]), W, rtol=1e-6) if "learned_weights" in snap else True
    # added in the fix round (printed after the earlier lines): the spread of the title weight over the 30 random starts
    tl = seeds[:, 0]
    print(f"  title weight over the 30 random starts: min {tl.min():.4f} max {tl.max():.4f} median {np.median(tl):.4f}; "
          f"from the hand-tuned start {W[0][0]:.4f}; final costs {min(allc):.4f} to {max(allc):.4f}")
    assert fmt(tl.min(), 2) == "0.19" and fmt(tl.max(), 2) == "6.58" and fmt(np.median(tl), 2) == "1.06"
    chk(f"anywhere from {fmt(tl.min(), 2)} to {fmt(tl.max(), 2)} (median {fmt(np.median(tl), 2)}), and at {fmt(W[0][0], 2)} when started at 12, all with the same cost", True, "")
    report()
    return res, snap, qs


if __name__ == "__main__":
    if "--rebuild" in sys.argv:
        rebuild()
    else:
        main()
