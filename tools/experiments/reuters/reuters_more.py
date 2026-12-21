"""Further Reuters-21578 experiments for the text classification pages.

Same documents, text processing and classifiers as reuters_nb.py, recomputed with sparse
matrices so that many settings can be swept quickly. The script first checks that it
reproduces reuters_nb.py's headline numbers. Writes data/reuters_more.json.

    python reuters_more.py      (set NLTK_DATA_DIR if the data is elsewhere)

Contents: collection statistics; per-category counts for multinomial NB; feature selection
curves (MI, chi-square, frequency, and MI restricted to positively associated terms) for
multinomial and Bernoulli NB; the 2x2 tables of a few grain terms; MI against chi-square for
every term of grain; the smoothing constant alpha on a development split; calibration of NB's
posteriors; the largest linear weights for grain; a precision-recall trade-off by threshold;
a single-label multiclass confusion matrix; a hand-written rule for grain; 10-fold
cross-validation on the training set. At the end, asserts for every number the text classification pages take
from these results (as the pages round them), and the test stories that copy a training story exactly or as a bag
of terms.
"""
import collections
import json
import math
import random
from pathlib import Path

import numpy as np
from scipy import sparse

from reuters_nb import TOP10, labels, test_ids, tokens, train_ids
from nltk.corpus import reuters

OUT = {}
vocab = sorted({t for f in train_ids for t in tokens[f]})
idx = {t: i for i, t in enumerate(vocab)}
Vn = len(vocab)


def count_matrix(ids):
    rows, cols, vals = [], [], []
    for r, f in enumerate(ids):
        for t, n in collections.Counter(t for t in tokens[f] if t in idx).items():
            rows.append(r); cols.append(idx[t]); vals.append(n)
    return sparse.csr_matrix((np.array(vals, float), (rows, cols)), shape=(len(ids), Vn))


Xtr, Xte = count_matrix(train_ids), count_matrix(test_ids)
Btr, Bte = (Xtr > 0).astype(float).tocsr(), (Xte > 0).astype(float).tocsr()
Ytr = {c: np.array([c in labels[f] for f in train_ids]) for c in TOP10}
Yte = {c: np.array([c in labels[f] for f in test_ids]) for c in TOP10}


# ---------- classifiers in linear form ----------
def mult_weights(X, y, mask, alpha=1.0):
    """Multinomial NB as a linear classifier: log-odds = b + x . w over the masked terms."""
    pos = np.asarray(X[y].sum(0)).ravel()[mask]
    neg = np.asarray(X[~y].sum(0)).ravel()[mask]
    k = mask.sum()
    lp = np.log((pos + alpha) / (pos.sum() + alpha * k))
    ln = np.log((neg + alpha) / (neg.sum() + alpha * k))
    b = math.log(y.mean() / (1 - y.mean()))
    return lp - ln, b


def bern_weights(Bm, y, mask):
    """Bernoulli NB: log-odds = const + sum over present terms of log[p(1-q) / (q(1-p))]."""
    p = (np.asarray(Bm[y].sum(0)).ravel()[mask] + 1) / (y.sum() + 2)
    q = (np.asarray(Bm[~y].sum(0)).ravel()[mask] + 1) / ((~y).sum() + 2)
    const = math.log(y.mean() / (1 - y.mean())) + np.log((1 - p) / (1 - q)).sum()
    return np.log(p * (1 - q) / (q * (1 - p))), const


def scores(X, mask, w, b):
    return X[:, np.flatnonzero(mask)] @ w + b


def prf(pred, y):
    tp = int((pred & y).sum()); fp = int((pred & ~y).sum()); fn = int((~pred & y).sum())
    p = tp / (tp + fp) if tp + fp else 0.0; r = tp / (tp + fn) if tp + fn else 0.0
    return tp, fp, fn, p, r, (2 * p * r / (p + r) if p + r else 0.0)


def micro_macro(results):
    TP = sum(r[0] for r in results.values()); FP = sum(r[1] for r in results.values())
    FN = sum(r[2] for r in results.values())
    return 2 * TP / (2 * TP + FP + FN), float(np.mean([r[5] for r in results.values()]))


# ---------- feature scores (same formulas and tie-breaking as reuters_nb.select) ----------
N = len(train_ids)
df = np.asarray(Btr.sum(0)).ravel()
order_alpha = np.arange(Vn)            # vocab is sorted, so index order is alphabetical order


def table(c):
    y = Ytr[c]
    N11 = np.asarray(Btr[y].sum(0)).ravel(); N10 = df - N11
    N01 = y.sum() - N11; N00 = N - N11 - N10 - N01
    return N11, N10, N01, N00


def mi_of(N11, N10, N01, N00):
    N1_, N0_, N_1, N_0 = N11 + N10, N01 + N00, N11 + N01, N10 + N00
    tot = np.zeros_like(N11, dtype=float)
    for n, a, b in ((N11, N1_, N_1), (N01, N0_, N_1), (N10, N1_, N_0), (N00, N0_, N_0)):
        with np.errstate(divide="ignore", invalid="ignore"):
            term = np.where(n > 0, n / N * np.log2(N * n / (a * b)), 0.0)
        tot += term
    return tot


def chi2_of(N11, N10, N01, N00):
    num = N * (N11 * N00 - N10 * N01) ** 2
    den = (N11 + N01) * (N11 + N10) * (N10 + N00) * (N01 + N00)
    return np.where(den > 0, num / np.where(den > 0, den, 1), 0.0)


def score_terms(c, method):
    N11, N10, N01, N00 = (a.astype(float) for a in table(c))
    if method == "freq":
        return N11
    if method == "mi":
        return mi_of(N11, N10, N01, N00)
    if method == "chi2":
        return chi2_of(N11, N10, N01, N00)
    if method == "mi+":     # MI, but only for terms positively associated with the class
        s = mi_of(N11, N10, N01, N00)
        return np.where(N11 * N00 > N10 * N01, s, -1.0)
    raise ValueError(method)


def top_mask(s, k):
    m = np.zeros(Vn, bool)
    m[np.lexsort((order_alpha, -s))[:k]] = True
    return m


TERM_SCORES = {(c, m): score_terms(c, m) for c in TOP10 for m in ("mi", "chi2", "freq", "mi+")}
ALL = np.ones(Vn, bool)


def run(model, masks, alpha=1.0, Xtrain=None, Ytrain=None, Xtest=None, Ytest=None):
    res = {}
    for c in TOP10:
        mask = masks[c]
        if model == "mult":
            w, b = mult_weights(Xtr if Xtrain is None else Xtrain, (Ytr if Ytrain is None else Ytrain)[c], mask, alpha)
            s = scores(Xte if Xtest is None else Xtest, mask, w, b)
        else:
            w, b = bern_weights(Btr, Ytr[c], mask)
            s = scores(Bte, mask, w, b)
        res[c] = prf(np.asarray(s).ravel() > 0, (Yte if Ytest is None else Ytest)[c])
    return res


# ---------- 0. reproduce reuters_nb.py ----------
full = run("mult", {c: ALL for c in TOP10})
mi_, ma_ = micro_macro(full)
print(f"check: multinomial all features micro {mi_:.3f} macro {ma_:.3f} (reuters_nb: 0.835 / 0.721)")
chk = micro_macro(run("mult", {c: top_mask(TERM_SCORES[(c, 'chi2')], 50) for c in TOP10}))
print(f"check: chi2 k=50 micro {chk[0]:.3f} macro {chk[1]:.3f} (reuters_nb: 0.798 / 0.716)")
chk = micro_macro(run("bern", {c: top_mask(TERM_SCORES[(c, 'mi')], 50) for c in TOP10}))
print(f"check: Bernoulli mi k=50 micro {chk[0]:.3f} macro {chk[1]:.3f} (reuters_nb: 0.789 / 0.679)")

# ---------- 1. collection statistics ----------
all_train = [f for f in reuters.fileids() if f.startswith("training/")]
nlab = collections.Counter(len(labels[f]) for f in train_ids + test_ids)
print("\nlabels per story (all 90 categories, train+test):", dict(sorted(nlab.items())))
top10_lab = collections.Counter(len(labels[f] & set(TOP10)) for f in train_ids + test_ids)
print("top-10 labels per story:", dict(sorted(top10_lab.items())))
for c in ("wheat", "corn"):
    s = [f for f in train_ids + test_ids if c in labels[f]]
    print(f"  {c}: {len(s)} stories, {sum('grain' in labels[f] for f in s)} also labeled grain")
g = [f for f in train_ids + test_ids if "grain" in labels[f]]
print(f"  grain: {len(g)} stories, {sum('wheat' in labels[f] for f in g)} also wheat, {sum('corn' in labels[f] for f in g)} also corn,"
      f" {sum(not (labels[f] & {'wheat', 'corn'}) for f in g)} neither")
lens = [len(tokens[f]) for f in train_ids]
print(f"  training story length after processing: median {np.median(lens):.0f}, mean {np.mean(lens):.1f} tokens;"
      f" distinct terms per story median {np.median([len(set(tokens[f])) for f in train_ids]):.0f}")
OUT["stats"] = {"labels_per_story": dict(nlab), "top10_per_story": dict(top10_lab),
                "sizes": {c: [int(Ytr[c].sum()), int(Yte[c].sum())] for c in TOP10},
                "median_len": float(np.median(lens))}

# ---------- 2. per-category counts, multinomial NB, all features ----------
print("\nper-category counts, multinomial NB, all features")
for c in TOP10:
    tp, fp, fn, p, r, f1 = full[c]
    print(f"  {c:9s} test pos {int(Yte[c].sum()):4d}  TP {tp:4d} FP {fp:4d} FN {fn:4d}  P {p:.3f} R {r:.3f} F1 {f1:.3f}")
TP = sum(v[0] for v in full.values()); FP = sum(v[1] for v in full.values()); FN = sum(v[2] for v in full.values())
mP = TP / (TP + FP); mR = TP / (TP + FN)
MP = np.mean([v[3] for v in full.values()]); MR = np.mean([v[4] for v in full.values()])
print(f"  pooled TP {TP} FP {FP} FN {FN}: micro P {mP:.3f} R {mR:.3f} F1 {2*mP*mR/(mP+mR):.3f}")
print(f"  macro P {MP:.3f} R {MR:.3f}; mean of per-class F1 {np.mean([v[5] for v in full.values()]):.3f};"
      f" F1 of macro P and R {2*MP*MR/(MP+MR):.3f}")
TN = {c: len(test_ids) - sum(full[c][:3]) for c in TOP10}
print("  accuracy per category:", {c: round((full[c][0] + TN[c]) / len(test_ids), 3) for c in TOP10})
OUT["per_class"] = {c: list(full[c]) for c in TOP10}

# ---------- 3. feature selection curves ----------
KS = [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000]
curves = {}
print("\nfeature selection curves (micro / macro F1)")
for model, methods in (("mult", ("mi", "chi2", "freq", "mi+")), ("bern", ("mi", "chi2"))):
    for m in methods:
        pts = []
        for k in KS:
            pts.append(micro_macro(run(model, {c: top_mask(TERM_SCORES[(c, m)], k) for c in TOP10})))
        curves[f"{model}-{m}"] = pts
        print(f"  {model} {m:4s} " + "  ".join(f"{k}:{a:.3f}/{b:.3f}" for k, (a, b) in zip(KS, pts)))
bern_all = micro_macro(run("bern", {c: ALL for c in TOP10}))
print(f"  bern all {Vn}: {bern_all[0]:.3f}/{bern_all[1]:.3f}; mult all: {mi_:.3f}/{ma_:.3f}")
OUT.update(KS=KS, curves=curves, bern_all=bern_all, mult_all=[mi_, ma_], V=Vn)
# How many of the top-50 MI terms per category are negatively associated
neg50 = {}
for c in TOP10:
    m = top_mask(TERM_SCORES[(c, "mi")], 50)
    N11, N10, N01, N00 = (a.astype(float) for a in table(c))
    neg50[c] = int((m & (N11 * N00 < N10 * N01)).sum())
print("  negatively associated terms among the top 50 by MI:", neg50)
OUT["neg50"] = neg50

# ---------- 4. 2x2 tables for grain terms ----------
print("\n2x2 tables for grain (training set, N = %d)" % N)
N11, N10, N01, N00 = table("grain")
cells = {}
for t in ("wheat", "tonn", "lt", "barlei", "from", "mln"):
    i = idx[t]
    a, b_, c_, d = (float(x[i]) for x in (N11, N10, N01, N00))
    m = float(mi_of(*(np.array([v]) for v in (a, b_, c_, d)))[0])
    x2 = float(chi2_of(*(np.array([v]) for v in (a, b_, c_, d)))[0])
    rank_mi = int(np.flatnonzero(np.lexsort((order_alpha, -TERM_SCORES[("grain", "mi")])) == i)[0]) + 1
    rank_x2 = int(np.flatnonzero(np.lexsort((order_alpha, -TERM_SCORES[("grain", "chi2")])) == i)[0]) + 1
    contrib = []
    N1_, N0_, N_1, N_0 = a + b_, c_ + d, a + c_, b_ + d
    for n, r1, r2 in ((a, N1_, N_1), (c_, N0_, N_1), (b_, N1_, N_0), (d, N0_, N_0)):
        contrib.append(n / N * math.log2(N * n / (r1 * r2)) if n else 0.0)
    exp = [N1_ * N_1 / N, N1_ * N_0 / N, N0_ * N_1 / N, N0_ * N_0 / N]
    cells[t] = {"N11": a, "N10": b_, "N01": c_, "N00": d, "mi": m, "chi2": x2, "rank_mi": rank_mi, "rank_chi2": rank_x2,
                "mi_cells_11_01_10_00": contrib, "expected_11_10_01_00": exp}
    print(f"  {t:7s} N11 {a:4.0f} N10 {b_:5.0f} N01 {c_:4.0f} N00 {d:5.0f}  MI {m:.5f} (rank {rank_mi})  chi2 {x2:8.1f} (rank {rank_x2})"
          f"  MI cells 11/01/10/00 {[round(x, 5) for x in contrib]}  E {[round(x, 1) for x in exp]}")
OUT["grain_cells"] = cells
mi_g, x2_g = TERM_SCORES[("grain", "mi")], TERM_SCORES[("grain", "chi2")]
OUT["grain_scatter"] = {"df": df.astype(int).tolist(), "mi": mi_g.tolist(), "chi2": x2_g.tolist(), "vocab": vocab}
top50mi, top50x2 = top_mask(mi_g, 50), top_mask(x2_g, 50)
print(f"  grain top-50 overlap MI/chi2: {(top50mi & top50x2).sum()}; median df of top 50: MI {np.median(df[top50mi]):.0f},"
      f" chi2 {np.median(df[top50x2]):.0f}")
x2top100 = top_mask(x2_g, 100)
print("  chi2 top-100 terms for grain with df <= 3:", [vocab[i] for i in np.flatnonzero(x2top100 & (df <= 3))])

# ---------- 5. smoothing constant alpha: development split of the training set ----------
rng = random.Random(790)
dev_pick = set(rng.sample(range(N), N // 5))
tr_rows = np.array([i for i in range(N) if i not in dev_pick]); dv_rows = np.array(sorted(dev_pick))
ALPHAS = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0]
alpha_res = []
print("\nsmoothing alpha (all features): dev micro/macro (trained on 80% of training), test micro/macro (trained on all training)")
for a in ALPHAS:
    dv = micro_macro(run("mult", {c: ALL for c in TOP10}, a, Xtr[tr_rows], {c: Ytr[c][tr_rows] for c in TOP10},
                         Xtr[dv_rows], {c: Ytr[c][dv_rows] for c in TOP10}))
    te = micro_macro(run("mult", {c: ALL for c in TOP10}, a))
    alpha_res.append((a, dv, te))
    print(f"  alpha {a:<6} dev {dv[0]:.3f}/{dv[1]:.3f}  test {te[0]:.3f}/{te[1]:.3f}")
OUT["alpha"] = alpha_res

# ---------- 6. calibration of the posterior ----------
post, ys = [], []
for c in TOP10:
    w, b = mult_weights(Xtr, Ytr[c], ALL)
    s = np.asarray(scores(Xte, ALL, w, b)).ravel()
    post.append(1 / (1 + np.exp(-np.clip(s, -700, 700)))); ys.append(Yte[c])
post = np.concatenate(post); ys = np.concatenate(ys)
bins = [0, 1e-6, 1e-3, 0.1, 0.5, 0.9, 1 - 1e-3, 1 - 1e-6, 1.0000001]
calib = []
print("\ncalibration of multinomial NB posteriors (10 categories x 3,019 test stories)")
for lo, hi in zip(bins[:-1], bins[1:]):
    sel = (post >= lo) & (post < hi)
    calib.append((lo, hi, int(sel.sum()), float(ys[sel].mean()) if sel.any() else None, float(post[sel].mean()) if sel.any() else None))
    print(f"  [{lo:.6g}, {min(hi,1):.6g}): n {sel.sum():5d}  mean predicted {post[sel].mean() if sel.any() else float('nan'):.4f}"
          f"  observed positive fraction {ys[sel].mean() if sel.any() else float('nan'):.3f}")
extreme = float(((post < 1e-3) | (post > 1 - 1e-3)).mean())
print(f"  share of posteriors below 0.001 or above 0.999: {extreme:.3f}")
mid = (post >= 0.001) & (post <= 0.999)
# Ten equal-width bins for the reliability plot
rel = []
for k in range(10):
    lo, hi = k / 10, (k + 1) / 10
    sel = (post >= lo) & ((post < hi) if k < 9 else (post <= hi))
    rel.append((lo, hi, int(sel.sum()), float(ys[sel].mean()) if sel.any() else None, float(post[sel].mean()) if sel.any() else None))
print("  ten bins:", [(r[0], r[2], None if r[3] is None else round(r[3], 3)) for r in rel])
OUT["calib"] = {"bins": calib, "ten": rel, "extreme": extreme}
# Log-odds magnitude: median |score|
s_all = np.log(post / (1 - post + 1e-300) + 1e-300)

# ---------- 7. linear weights for grain ----------
w, b = mult_weights(Xtr, Ytr["grain"], ALL)
o = np.argsort(-w)
pos_cnt = np.asarray(Xtr[Ytr["grain"]].sum(0)).ravel(); neg_cnt = np.asarray(Xtr[~Ytr["grain"]].sum(0)).ravel()
print(f"\ngrain weights: bias {b:.3f}; tokens in grain {pos_cnt.sum():.0f}, elsewhere {neg_cnt.sum():.0f}")
top_pos = [(vocab[i], float(w[i]), int(pos_cnt[i]), int(neg_cnt[i])) for i in o[:12]]
top_neg = [(vocab[i], float(w[i]), int(pos_cnt[i]), int(neg_cnt[i])) for i in o[::-1][:12]]
# strongest weights among terms that occur at least 20 times overall (rare-term weights are noisy)
freq_ok = (pos_cnt + neg_cnt) >= 20
o2 = [i for i in o if freq_ok[i]]
top_pos20 = [(vocab[i], float(w[i]), int(pos_cnt[i]), int(neg_cnt[i])) for i in o2[:12]]
top_neg20 = [(vocab[i], float(w[i]), int(pos_cnt[i]), int(neg_cnt[i])) for i in o2[::-1][:12]]
for name, lst in (("top", top_pos), ("bottom", top_neg), ("top (>=20 occ.)", top_pos20), ("bottom (>=20 occ.)", top_neg20)):
    print(f"  {name}: " + ", ".join(f"{t} {x:+.2f} ({p}/{n})" for t, x, p, n in lst))
for t in ("tonn", "wheat", "grain", "lt", "share", "from", "year", "mln"):
    print(f"  w[{t}] = {w[idx[t]]:+.3f}  counts grain {pos_cnt[idx[t]]:.0f}, not grain {neg_cnt[idx[t]]:.0f}")
OUT["grain_weights"] = {"b": b, "top": top_pos20, "bottom": top_neg20}

# ---------- 8. precision-recall trade-off by threshold ----------
OUT["pr"] = {}
for c in ("grain", "wheat", "corn", "trade"):
    w, b = mult_weights(Xtr, Ytr[c], ALL)
    s = np.asarray(scores(Xte, ALL, w, b)).ravel(); y = Yte[c]
    o = np.argsort(-s, kind="stable"); ss, yy = s[o], y[o]
    tp = np.cumsum(yy); k = np.arange(1, len(yy) + 1)
    P = tp / k; R = tp / y.sum(); F = np.where(P + R > 0, 2 * P * R / np.maximum(P + R, 1e-12), 0)
    # only at positions where the threshold actually separates scores
    cut = np.r_[ss[1:] < ss[:-1], True]
    P, R, F, ss, k = P[cut], R[cut], F[cut], ss[cut], k[cut]
    d = prf(s > 0, y)
    best = int(np.argmax(F))
    # average precision (non-interpolated)
    ap = float(np.sum((np.cumsum(yy) / np.arange(1, len(yy) + 1))[yy]) / y.sum())
    # threshold chosen on the dev split (trained on 80% of training), applied to the full model
    w2, b2 = mult_weights(Xtr[tr_rows], Ytr[c][tr_rows], ALL)
    sd = np.asarray(scores(Xtr[dv_rows], ALL, w2, b2)).ravel(); yd = Ytr[c][dv_rows]
    cands = np.unique(sd)
    fd = [prf(sd >= th, yd)[5] for th in cands]
    th_dev = float(cands[int(np.argmax(fd))])
    dd = prf(s >= th_dev, y)
    print(f"\nPR by threshold, {c}: default (log odds > 0) P {d[3]:.3f} R {d[4]:.3f} F1 {d[5]:.3f};"
          f" best on test at log odds {ss[best]:.1f}: P {P[best]:.3f} R {R[best]:.3f} F1 {F[best]:.3f}; AP {ap:.3f};"
          f" threshold from dev {th_dev:.1f} -> test P {dd[3]:.3f} R {dd[4]:.3f} F1 {dd[5]:.3f}")
    curve = {"P": P.tolist(), "R": R.tolist(), "F": F.tolist(), "th": ss.tolist()} if c == "grain" else {}   # figure uses grain only
    OUT["pr"][c] = {**curve, "default": d[3:], "best": [float(ss[best]), float(P[best]), float(R[best]), float(F[best])],
                    "ap": ap, "dev_th": th_dev, "dev": dd[3:]}

# ---------- 9. single-label multiclass confusion matrix ----------
R8 = ["acq", "crude", "earn", "grain", "interest", "money-fx", "ship", "trade"]
def single(ids):
    return [(i, next(iter(labels[f]))) for i, f in enumerate(ids) if len(labels[f]) == 1 and next(iter(labels[f])) in R8]
str_, ste = single(train_ids), single(test_ids)
rows_tr = np.array([i for i, _ in str_]); ytr8 = np.array([R8.index(c) for _, c in str_])
rows_te = np.array([i for i, _ in ste]); yte8 = np.array([R8.index(c) for _, c in ste])
Xa, Xb = Xtr[rows_tr], Xte[rows_te]
Wm = np.zeros((len(R8), Vn)); pri = np.zeros(len(R8))
for j in range(len(R8)):
    cnt = np.asarray(Xa[ytr8 == j].sum(0)).ravel()
    Wm[j] = np.log((cnt + 1) / (cnt.sum() + Vn)); pri[j] = math.log((ytr8 == j).mean())
S = np.asarray(Xb @ Wm.T) + pri
pred = S.argmax(1)
CM = np.zeros((len(R8), len(R8)), int)
for a, p_ in zip(yte8, pred):
    CM[a, p_] += 1
acc = float((pred == yte8).mean())
maj = float(np.bincount(yte8).max() / len(yte8))
pcs = []
for j in range(len(R8)):
    tp = CM[j, j]; p = tp / CM[:, j].sum() if CM[:, j].sum() else 0; r = tp / CM[j].sum()
    pcs.append((R8[j], int(CM[j].sum()), float(p), float(r), float(2 * p * r / (p + r) if p + r else 0)))
print(f"\nsingle-label 8-class: train {len(rows_tr)} test {len(rows_te)}; accuracy {acc:.3f}; majority baseline {maj:.3f};"
      f" macro F1 {np.mean([x[4] for x in pcs]):.3f}")
print("  rows true, columns predicted:", R8)
for j in range(len(R8)):
    print(f"  {R8[j]:9s}", " ".join(f"{v:4d}" for v in CM[j]), f"  P {pcs[j][2]:.3f} R {pcs[j][3]:.3f} F1 {pcs[j][4]:.3f}")
OUT["cm"] = {"classes": R8, "M": CM.tolist(), "acc": acc, "majority": maj, "per": pcs,
             "n_train": int(len(rows_tr)), "n_test": int(len(rows_te))}

# ---------- 10. a hand-written rule for grain ----------
rule_terms = ["grain", "wheat", "corn"]
def rule(Bm):
    return np.asarray(Bm[:, [idx[t] for t in rule_terms]].sum(1)).ravel() > 0
for nm, Bm, Y in (("training", Btr, Ytr), ("test", Bte, Yte)):
    r_ = prf(rule(Bm), Y["grain"])
    print(f"\nrule 'grain OR wheat OR corn' for grain on {nm}: TP {r_[0]} FP {r_[1]} FN {r_[2]} P {r_[3]:.3f} R {r_[4]:.3f} F1 {r_[5]:.3f}")
    OUT[f"rule_{nm}"] = r_
missed = [f for f in test_ids if "grain" in labels[f] and not set(rule_terms) & set(tokens[f])]
mc = collections.Counter(t for f in missed for t in set(tokens[f]))
print(f"  test grain stories the rule misses: {len(missed)}; of them containing rice {mc['rice']}, maiz {mc['maiz']}, barlei {mc['barlei']}")
print(f"  NB grain on test: P {full['grain'][3]:.3f} R {full['grain'][4]:.3f} F1 {full['grain'][5]:.3f}")

# ---------- 11. 10-fold cross-validation on the training set ----------
rng = random.Random(742)
perm = list(range(N)); rng.shuffle(perm)
folds = [np.array(sorted(perm[i::10])) for i in range(10)]
cv = []
for i in range(10):
    te_r = folds[i]; tr_r = np.array(sorted(set(range(N)) - set(te_r.tolist())))
    cv.append(micro_macro(run("mult", {c: ALL for c in TOP10}, 1.0, Xtr[tr_r], {c: Ytr[c][tr_r] for c in TOP10},
                              Xtr[te_r], {c: Ytr[c][te_r] for c in TOP10})))
cva = np.array(cv)
print(f"\n10-fold CV on training: micro mean {cva[:,0].mean():.3f} (min {cva[:,0].min():.3f}, max {cva[:,0].max():.3f});"
      f" macro mean {cva[:,1].mean():.3f} (min {cva[:,1].min():.3f}, max {cva[:,1].max():.3f})")
OUT["cv"] = cv

Path(__file__).with_name("data").mkdir(exist_ok=True)
def rounded(x):
    """Six significant digits keeps the file small; every printed number above uses full precision."""
    if isinstance(x, float):
        return float(f"{x:.6g}")
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return rounded(x.item())
    return x


json.dump(rounded(OUT), open(Path(__file__).with_name("data") / "reuters_more.json", "w"), separators=(",", ":"))
print("\nwrote data/reuters_more.json")

print('\n== Reference pass (Nov 2026)')
# Arithmetic of the worked problems and added examples in the text classification problem and evaluating
# classifiers articles. Everything below is computed from OUT (the results above) and from counts printed
# above, so the block can also be run on the saved data/reuters_more.json without the corpus.
RP = rounded(OUT)


def rp_close(x, y, tol=5e-4):
    return abs(x - y) < tol


def rp_prf(tp, fp, fn):
    p, r = tp / (tp + fp), tp / (tp + fn)
    return p, r, 2 * p * r / (p + r)


# text-classification-problem, Problem 1: the three-word rule
for key, want_counts, want in (("rule_test", (119, 14, 30), (0.895, 0.799, 0.844)),
                               ("rule_training", (386, 75, 47), (0.837, 0.891, 0.864))):
    tp, fp, fn = (int(v) for v in RP[key][:3])
    assert (tp, fp, fn) == want_counts
    got = rp_prf(tp, fp, fn)
    assert all(rp_close(g, w_) for g, w_ in zip(got, want)), (key, got)
    assert rp_close(got[2], 2 * tp / (2 * tp + fp + fn), 1e-12)
rt, rtr = [int(v) for v in RP["rule_test"][:3]], [int(v) for v in RP["rule_training"][:3]]
gtr, gte = (int(v) for v in RP["stats"]["sizes"]["grain"])
assert (rt[0] + rt[1], rt[0] + rt[2], rtr[0] + rtr[1], rtr[0] + rtr[2]) == (133, gte, 461, gtr) and (gte, gtr) == (149, 433)
print("rule: test P 119/133, R 119/149, F1 0.844; training P 386/461, R 386/433, F1 0.864")

# Problem 2: labels per story
lps = {int(k): int(v) for k, v in RP["stats"]["labels_per_story"].items()}
assert sum(lps.values()) == 10788 and lps[1] == 9160 and lps[2] == 1173 and 0 not in lps
three_plus = sum(v for k, v in lps.items() if k >= 3)
assert three_plus == 455 == 10788 - 9160 - 1173
assert rp_close(455 / 10788, 0.042) and rp_close(9160 / 10788, 0.849) and 90 * 3019 == 271710
print(f"stories with three or more categories: {three_plus} ({three_plus / 10788:.1%}); 90 x 3,019 = {90 * 3019:,} decisions")

# Problem 3: wheat and corn assigned to every grain story (counts printed in section 1 above)
for name, n_cat, n_both, want in (("wheat", 283, 280, (0.481, 0.989, 0.647)), ("corn", 237, 235, (0.404, 0.992, 0.574))):
    got = rp_prf(n_both, 582 - n_both, n_cat - n_both)
    assert all(rp_close(g, w_) for g, w_ in zip(got, want)), (name, got)
    assert rp_close(got[2], 2 * n_both / (582 + n_cat), 1e-12)
if "labels" in globals():      # with the corpus loaded, check the three label counts the problem takes from section 1
    rp_all = train_ids + test_ids
    rp_n = lambda *cs: sum(all(c in labels[f] for c in cs) for f in rp_all)
    assert (rp_n("grain"), rp_n("wheat"), rp_n("wheat", "grain"), rp_n("corn"), rp_n("corn", "grain")) == (582, 283, 280, 237, 235)

# Problem 4: the lookup table on the test stories
assert rp_close((3019 - gte) / 3019, 0.951) and 3019 - gte == 2870

# classification-evaluation: F1 identity on every category, and the corn and trade examples
pc_ = {c: [int(v) for v in RP["per_class"][c][:3]] for c in RP["per_class"]}
for c, (tp, fp, fn) in pc_.items():
    p, r, f = rp_prf(tp, fp, fn)
    assert rp_close(f, 2 * tp / (2 * tp + fp + fn), 1e-12) and rp_close(f, RP["per_class"][c][5], 1e-5)
assert pc_["corn"] == [48, 90, 8] and 3019 - 48 - 90 - 8 == 2873
assert rp_close((48 + 2873) / 3019, 0.968) and 3019 - 56 == 2963 and rp_close(2963 / 3019, 0.981)
assert pc_["grain"] == [142, 109, 7] and rp_close(109 / 2870, 0.038) and rp_close(142 / 251, 0.566)
assert sum(v[1] for v in pc_.values()) == 923 and sum(v[2] for v in pc_.values()) == 126

# Problem 1 (Exercise 13.6): one-of classification on the eight-class matrix
M = np.array(RP["cm"]["M"])
n_, diag = int(M.sum()), int(np.trace(M))
fp_c = M.sum(0) - np.diag(M); fn_c = M.sum(1) - np.diag(M)
assert n_ == 2190 and diag == 2085 == 687 + 112 + 1056 + 7 + 48 + 81 + 21 + 73 and n_ - diag == 105
assert int(fp_c.sum()) == int(fn_c.sum()) == 105
micro = rp_prf(diag, int(fp_c.sum()), int(fn_c.sum()))
assert all(rp_close(v, diag / n_, 1e-12) for v in micro) and rp_close(diag / n_, 0.952) and rp_close(diag / n_, RP["cm"]["acc"], 1e-5)
print(f"one-of: {diag} correct of {n_}, total FP = total FN = {n_ - diag}; micro P = R = F1 = accuracy = {diag / n_:.3f}")
# the identity for any single-label assignment: 2,000 seeded random confusion matrices
rp_rng = np.random.default_rng(790)
for _ in range(2000):
    R_ = rp_rng.integers(0, 20, size=(5, 5))
    d_, t_ = int(np.trace(R_)), int(R_.sum())
    assert int((R_.sum(0) - np.diag(R_)).sum()) == int((R_.sum(1) - np.diag(R_)).sum()) == t_ - d_

# Problem 2: grain at the development threshold
tp, fp, fn = 130, 43, 19
p, r, f = rp_prf(tp, fp, fn)
dev = RP["pr"]["grain"]["dev"]
assert all(rp_close(a, b_, 1e-5) for a, b_ in zip((p, r, f), dev)), ((p, r, f), dev)
assert rp_close(0.872 * 149, 129.9, 0.05) and rp_close(130 / 0.751, 173.1, 0.05) and rp_close(f, 260 / 322, 1e-12) and rp_close(f, 0.807)
g0 = pc_["grain"]
assert (g0[1] - fp, g0[0] - tp, g0[0] + g0[1], tp + fp, tp + fn) == (66, 12, 251, 173, gte)
# (130, 43) is the only pair of counts consistent with the rounded precision 0.751 and recall 0.872
assert [(a, c) for a in range(100, 150) for c in range(0, 120)
        if round(a / gte, 3) == 0.872 and round(a / (a + c), 3) == 0.751] == [(130, 43)]

# Problem 3: the four smallest categories
small = ["trade", "ship", "wheat", "corn"]
TP_, FP_, FN_ = (sum(pc_[c][i] for c in small) for i in range(3))
assert (TP_, FP_, FN_) == (292, 379, 41)
p, r, f = rp_prf(TP_, FP_, FN_)
macro = sum(rp_prf(*pc_[c])[2] for c in small) / 4
print(f"four smallest categories: micro P {p:.3f} R {r:.3f} F1 {f:.3f}; macro F1 {macro:.3f}")
assert rp_close(p, 0.435) and rp_close(r, 0.877) and rp_close(f, 0.582) and rp_close(f, 584 / 1004, 1e-12) and rp_close(macro, 0.594)
assert macro > f and [int(RP["stats"]["sizes"][c][1]) for c in small] == [117, 89, 71, 56]

# Problem 4: trade
assert pc_["trade"] == [104, 170, 13] and rp_close((3019 - 183) / 3019, 0.939) and rp_close((3019 - 117) / 3019, 0.961)
assert rp_close(208 / 391, 0.532) and rp_close(rp_prf(104, 170, 13)[2], 208 / 391, 1e-12)
print("reference pass: all checks passed")

print('\n== Page numbers (Dec 2026)')
# Every number the five text classification pages take from the results above, compared as the pages print it:
# rounded from the unrounded value (never from a rounded intermediate). Pages: text-classification-problem (TCP),
# naive-bayes (NB), bernoulli-naive-bayes (BNB), feature-selection (FS), classification-evaluation (CE).


def close_(x, y, tol=1e-12):
    return abs(x - y) < tol


def r(x, nd=3):
    """x rounded to nd decimals, as the pages print it."""
    return float(f"{x:.{nd}f}")


# ---------- the collection (TCP, NB, CE) ----------
from reuters_nb import STOP
assert len(train_ids) == 7769 and len(test_ids) == 3019 and len(train_ids) + len(test_ids) == 10788 and N + 1 == 7770
assert len(reuters.categories()) == 90 and len(set().union(*labels.values())) == 90 and 90 * 2 == 180
assert len(STOP) == 34 and "said" in STOP and Vn == 18135
assert np.median(lens) == 58 and np.median([len(set(tokens[f])) for f in train_ids]) == 38 and r(np.mean(lens), 1) == 87.5
assert 18135 - 38 == 18097 and round(18097, -2) == 18100
assert max(nlab) == 15 and min(k for k in nlab if k >= 3) == 3 and r(9160 / 10788 * 100, 1) == 84.9
sizes = {c: (int(Ytr[c].sum()), int(Yte[c].sum())) for c in TOP10}
assert sizes["earn"] == (2877, 1087) and sizes["acq"][1] == 719 and sizes["corn"] == (181, 56) and sizes["trade"] == (368, 117)
assert sizes["grain"] == (433, 149) and N - 433 == 7336 and round(2877 / 181) == 16 and r(2877 / 181, 1) == 15.9
assert max(TOP10, key=lambda c: sizes[c][1]) == "earn" and max(TOP10, key=lambda c: sizes[c][0]) == "earn"
assert min(TOP10, key=lambda c: sizes[c][0]) == "corn"
g_all = [f for f in train_ids + test_ids if "grain" in labels[f]]
assert len(g_all) == 582 and sum(not (labels[f] & {"wheat", "corn"}) for f in g_all) == 146
# only earn and acq hold 10 percent or more of the test stories (CE)
assert [c for c in TOP10 if sizes[c][1] / 3019 >= 0.10] == ["earn", "acq"]
print(f"collection: {N} training and {len(test_ids)} test stories, {Vn} terms, 90 categories, stop list of {len(STOP)}")

# ---------- per-category results, multinomial NB, all terms (NB, CE, TCP) ----------
order_ce = ["earn", "acq", "crude", "money-fx", "grain", "interest", "trade", "ship", "wheat", "corn"]
assert sorted(TOP10, key=lambda c: -sizes[c][1]) == order_ce
assert [(sizes[c][1], *full[c][:3], r(full[c][3]), r(full[c][4]), r(full[c][5])) for c in order_ce] == [
    (1087, 1051, 79, 36, 0.930, 0.967, 0.948), (719, 700, 50, 19, 0.933, 0.974, 0.953),
    (189, 180, 71, 9, 0.717, 0.952, 0.818), (179, 176, 146, 3, 0.547, 0.983, 0.703),
    (149, 142, 109, 7, 0.566, 0.953, 0.710), (131, 120, 89, 11, 0.574, 0.916, 0.706),
    (117, 104, 170, 13, 0.380, 0.889, 0.532), (89, 75, 32, 14, 0.701, 0.843, 0.765),
    (71, 65, 87, 6, 0.428, 0.915, 0.583), (56, 48, 90, 8, 0.348, 0.857, 0.495)]
assert (TP, FP, FN) == (2661, 923, 126) and TP + FN == 2787 == sum(sizes[c][1] for c in TOP10)
assert r(mP) == 0.742 and r(mR) == 0.955 and r(mi_) == 0.835 and r(ma_) == 0.721
assert r(MP) == 0.612 and r(MR) == 0.925 and r(2 * MP * MR / (MP + MR)) == 0.737
assert sizes["earn"][1] + sizes["acq"][1] == 1806 and round(1806 / 2787 * 100) == 65
assert min(full[c][4] for c in TOP10) > 0.84 and r(min(full[c][4] for c in TOP10)) == 0.843
assert {c for c in TOP10 if full[c][3] < 0.6} == {"money-fx", "grain", "interest", "trade", "wheat", "corn"}
assert min(TOP10, key=lambda c: full[c][3]) == "corn" and r(full["corn"][3], 2) == 0.35 and full["corn"][0] + full["corn"][1] == 138
assert set(sorted(TOP10, key=lambda c: full[c][5])[:3]) >= {"wheat", "corn"}
accs = {c: (full[c][0] + TN[c]) / 3019 for c in TOP10}
assert r(min(accs.values())) == 0.939 and r(max(accs.values())) == 0.985 and min(accs, key=accs.get) == "trade"
assert r(min(full[c][5] for c in TOP10)) == 0.495 and r(max(full[c][5] for c in TOP10)) == 0.953
assert r(accs["corn"]) == 0.968 and TN["corn"] == 2873 and r(2963 / 3019) == 0.981 and r(2963 / 3019, 2) == 0.98
assert full["grain"][0] + full["grain"][1] == 251 and r(109 / 2870 * 100, 1) == 3.8
print("per-category table, micro and macro averages: as on the pages")

# ---------- the three-word rule and the grain classifier (TCP) ----------
assert tuple(OUT["rule_test"][:3]) == (119, 14, 30) and r(OUT["rule_test"][5]) == 0.844 and r(OUT["rule_test"][4]) == 0.799
assert len(missed) == 30 and (mc["rice"], mc["maiz"], mc["barlei"]) == (14, 9, 5)
any_grain = sum(bool({"rice", "maiz", "barlei"} & set(tokens[f])) for f in missed)
print(f"rule misses {len(missed)}; naming rice, maize or barley: {any_grain}")
assert any_grain == 26 and any_grain > len(missed) / 2
w_g, b_g = mult_weights(Xtr, Ytr["grain"], ALL)
assert [r(w_g[idx[t]], 2) for t in ("maiz", "barlei", "rice")] == [5.26, 5.15, 4.81]
assert r(OUT["pr"]["grain"]["best"][0], 1) == 20.4
assert [r(x) for x in OUT["pr"]["grain"]["dev"]] == [0.751, 0.872, 0.807]

# ---------- the weights of grain (NB) ----------
pc_g = np.asarray(Xtr[Ytr["grain"]].sum(0)).ravel(); nc_g = np.asarray(Xtr[~Ytr["grain"]].sum(0)).ravel()
wt = lambda t: w_g[idx[t]]
cnt = lambda t: (int(pc_g[idx[t]]), int(nc_g[idx[t]]))
assert r(wt("wheat")) == 5.923 and cnt("wheat") == (781, 19) and r(wt("durum"), 2) == 5.35
assert r(wt("rice"), 2) == 4.81 and cnt("rice") == (102, 7) and cnt("maiz") == (161, 7) and cnt("barlei") == (107, 5)
assert [cnt(t) for t in ("enrol", "gao", "cert", "awb", "iwc")] == [(33, 0), (24, 0), (23, 0), (22, 0), (20, 0)]
assert vocab[int(np.argmax(w_g))] == "feedgrain" and r(wt("feedgrain"), 2) == 6.19 and cnt("feedgrain") == (50, 0)
assert int(pc_g.sum()) == 49744 and int(nc_g.sum()) == 630274
assert 630274 + 18135 == 648409 and 49744 + 18135 == 67879 and r(math.log(648409 / 67879)) == 2.257
assert r(math.log(51) + math.log(648409 / 67879)) == 6.189 and r(wt("feedgrain")) == 6.189
only_g = np.flatnonzero((nc_g == 0) & (pc_g > 0))
assert np.allclose(w_g[only_g], np.log(pc_g[only_g] + 1) + math.log(648409 / 67879), atol=1e-9)
assert r(wt("shr"), 2) == -5.85 and cnt("shr") == (0, 3322)
assert [vocab[i] for i in np.argsort(w_g)[:4]] == ["shr", "qtr", "rev", "dividend"]
assert r(b_g) == -2.830 and close_(b_g, math.log(433 / 7336)) and r(-b_g, 1) == 2.8 and r(b_g + wt("wheat")) == 3.093
print(f"grain: bias {b_g:.3f}, wheat {wt('wheat'):.3f}, feedgrain {wt('feedgrain'):.3f}, shr {wt('shr'):.3f}")

# ---------- the smoothing constant (NB) ----------
assert len(dv_rows) == N // 5 == 1553 and len(tr_rows) == N - 1553 and ALPHAS[0] == 0.001 and ALPHAS[-1] == 30
dev_mi = {a: dv[0] for a, dv, te in alpha_res}; dev_ma = {a: dv[1] for a, dv, te in alpha_res}
tst_mi = {a: te[0] for a, dv, te in alpha_res}; tst_ma = {a: te[1] for a, dv, te in alpha_res}
assert max(dev_mi, key=dev_mi.get) == 3.0 and r(dev_mi[3.0]) == 0.862
assert max(dev_ma, key=dev_ma.get) == 1.0 and r(dev_ma[1.0]) == 0.748 and r(dev_ma[3.0]) == 0.745
assert r(dev_ma[10.0]) == 0.351 and all(dev_mi[a] < dev_mi[3.0] - 0.1 and dev_ma[a] < 0.4 for a in (10.0, 30.0))
below1 = [a for a in ALPHAS if a < 1]
assert r(min(dev_mi[a] for a in below1)) == 0.780 and r(max(dev_mi[a] for a in below1)) == 0.810
assert all(dev_mi[a] < dev_mi[1.0] and dev_ma[a] < dev_ma[1.0] for a in below1)
assert max(tst_mi, key=tst_mi.get) == 3.0 and r(tst_mi[3.0]) == 0.874 and r(tst_ma[3.0]) == 0.731
assert sorted(ALPHAS, key=lambda a: -tst_ma[a])[:2] == [3.0, 1.0] and r(tst_mi[1.0]) == 0.835
assert 10 * 18135 == 181350 and r(181350 / 49744, 1) == 3.6 and 181350 < 630274 / 3

# ---------- calibration (BNB, CE) ----------
assert len(post) == 10 * 3019 == 30190 and r(extreme * 100, 1) == 96.5
cal = [(n_, obs, pred) for lo, hi, n_, obs, pred in calib]       # the eight groups, lowest probabilities first
assert [(c_[0], r(c_[1])) for c_ in cal] == [(25053, 0.002), (886, 0.029), (487, 0.053), (180, 0.078),
                                             (160, 0.125), (244, 0.205), (314, 0.449), (2866, 0.855)]
obs_ = [c_[1] for c_ in cal]
assert all(a_ < b_ for a_, b_ in zip(obs_, obs_[1:]))            # rises at every step across the eight groups
assert calib[1][:2] == (1e-6, 1e-3) and r(cal[1][2], 4) == 0.0001 and r(cal[1][1] * 100, 1) == 2.9
assert r(cal[4][1] * 100, 1) == 12.5 and r(cal[5][1] * 100, 1) == 20.5 and round(cal[5][1] * 100) == 20
assert r(cal[6][1] * 100, 1) == 44.9 and round(cal[6][1] * 100) == 45 and r(cal[7][1] * 100, 1) == 85.5

# ---------- thresholds (CE, BNB, TCP) ----------
pr_ = OUT["pr"]
assert [r(x) for x in pr_["grain"]["default"]] == [0.566, 0.953, 0.710] and r(pr_["grain"]["dev_th"], 1) == 17.7
assert [r(x, 2) for x in pr_["grain"]["default"][:2]] == [0.57, 0.95] and [r(x, 2) for x in pr_["grain"]["dev"][:2]] == [0.75, 0.87]
assert r(pr_["grain"]["best"][3]) == 0.808 and r(pr_["grain"]["ap"]) == 0.833 and r(pr_["grain"]["dev"][2] - pr_["grain"]["default"][2], 1) == 0.1
assert [(c, r(pr_[c]["default"][2]), r(pr_[c]["dev_th"], 1), r(pr_[c]["dev"][2]), r(pr_[c]["best"][3]))
        for c in ("grain", "wheat", "corn", "trade")] == [
    ("grain", 0.710, 17.7, 0.807, 0.808), ("wheat", 0.583, 7.1, 0.659, 0.691),
    ("corn", 0.495, 8.4, 0.570, 0.582), ("trade", 0.532, 27.9, 0.594, 0.607)]
assert all(pr_[c]["dev"][2] > pr_[c]["default"][2] for c in ("grain", "wheat", "corn", "trade"))
ths = [pr_[c]["dev_th"] for c in ("grain", "wheat", "corn", "trade")]
assert round(min(ths)) == 7 and round(max(ths)) == 28
assert 1 / (1 + math.exp(-min(ths))) >= 0.999 and 1 / (1 + math.exp(max(ths))) < 1e-12

# ---------- one-of classification (CE) ----------
assert (len(rows_tr), len(rows_te)) == (5501, 2190) and r(acc) == 0.952 and r(maj) == 0.495
assert R8[int(np.bincount(yte8).argmax())] == "earn" and r(np.mean([x[4] for x in pcs])) == 0.852
assert CM.tolist() == [[687, 0, 5, 0, 0, 1, 0, 3], [3, 112, 1, 0, 1, 0, 0, 4], [20, 1, 1056, 0, 1, 3, 0, 2],
                       [0, 2, 0, 7, 0, 0, 0, 1], [0, 0, 0, 0, 48, 28, 0, 5], [0, 0, 1, 0, 1, 81, 0, 4],
                       [3, 6, 0, 0, 0, 0, 21, 6], [0, 1, 1, 0, 0, 1, 0, 73]]
off = CM - np.diag(np.diag(CM))
assert tuple(np.unravel_index(off.argmax(), off.shape)) == (R8.index("interest"), R8.index("money-fx")) and off.max() == 28
per8 = {x[0]: x for x in pcs}
assert per8["interest"][1] == 81 and r(per8["interest"][3]) == 0.593 and per8["ship"][1] == 36 and r(per8["ship"][3]) == 0.583
assert per8["grain"][1] == 10 and r(per8["grain"][4]) == 0.824 and CM[R8.index("grain")].sum() - CM[3, 3] + CM[:, 3].sum() - CM[3, 3] == 3

# ---------- cross-validation (CE) ----------
assert [r(x) for x in (cva[:, 0].mean(), cva[:, 0].min(), cva[:, 0].max())] == [0.822, 0.812, 0.836]
assert [r(x) for x in (cva[:, 1].mean(), cva[:, 1].min(), cva[:, 1].max())] == [0.719, 0.684, 0.743]
assert r(cva[:, 0].max() - cva[:, 0].min()) == 0.024 and r(cva[:, 1].max() - cva[:, 1].min()) == 0.059
assert cva[:, 0].min() <= mi_ <= cva[:, 0].max() and cva[:, 1].min() <= ma_ <= cva[:, 1].max()
assert {len(f_) for f_ in folds} == {776, 777} and round(7769 / 10) == 777 and round(181 / 10) == 18

# ---------- selection curves (FS, BNB) ----------
C_ = {m: [(r(a_), r(b_)) for a_, b_ in curves[m]] for m in curves}
assert KS == [10, 20, 50, 100, 200, 500, 1000, 2000, 5000, 10000]
assert C_["mult-mi"] == [(0.781, 0.686), (0.741, 0.627), (0.680, 0.557), (0.676, 0.548), (0.693, 0.560), (0.710, 0.576),
                         (0.735, 0.602), (0.759, 0.625), (0.779, 0.650), (0.802, 0.681)]
assert C_["mult-chi2"] == [(0.787, 0.638), (0.806, 0.694), (0.798, 0.716), (0.746, 0.651), (0.706, 0.589), (0.711, 0.576),
                           (0.723, 0.587), (0.751, 0.619), (0.781, 0.654), (0.803, 0.682)]
assert C_["mult-freq"] == [(0.742, 0.652), (0.769, 0.672), (0.771, 0.659), (0.776, 0.666), (0.787, 0.674), (0.792, 0.668),
                           (0.778, 0.649), (0.788, 0.662), (0.807, 0.686), (0.821, 0.702)]
assert C_["mult-mi+"] == [(0.744, 0.635), (0.780, 0.717), (0.820, 0.759), (0.822, 0.747), (0.806, 0.723), (0.798, 0.707),
                          (0.788, 0.695), (0.786, 0.696), (0.799, 0.705), (0.834, 0.724)]
assert C_["bern-mi"] == [(0.800, 0.713), (0.802, 0.701), (0.789, 0.679), (0.765, 0.643), (0.729, 0.598), (0.673, 0.536),
                         (0.664, 0.530), (0.656, 0.513), (0.629, 0.468), (0.629, 0.431)]
assert C_["bern-chi2"] == [(0.817, 0.729), (0.816, 0.722), (0.808, 0.704), (0.792, 0.685), (0.759, 0.649), (0.697, 0.581),
                           (0.663, 0.532), (0.644, 0.499), (0.622, 0.462), (0.627, 0.429)]
assert [r(x) for x in bern_all] == [0.648, 0.396] and Vn == 18135
cv_ = {m: np.array(curves[m]) for m in curves}
K = {k: i for i, k in enumerate(KS)}
# no set chosen by MI, chi2 or frequency beat all terms, on either average (FS)
assert all((cv_[m][:, 0] < mi_).all() and (cv_[m][:, 1] < ma_).all() for m in ("mult-mi", "mult-chi2", "mult-freq"))
assert KS[int(cv_["mult-mi"][:, 0].argmin())] == 100 and KS[int(cv_["mult-mi"][:, 1].argmin())] == 100
assert KS[int(cv_["mult-chi2"][:, 0].argmax())] == 20 and KS[int(cv_["mult-chi2"][:, 1].argmax())] == 50 and C_["mult-chi2"][2][1] == 0.716
assert KS[int(cv_["mult-chi2"][:, 0].argmin())] == 200 and KS[int(cv_["mult-chi2"][:, 1].argmin())] == 500
assert all(cv_["mult-freq"][K[k], j] > max(cv_["mult-mi"][K[k], j], cv_["mult-chi2"][K[k], j])
           for k in (100, 200, 500, 1000, 2000, 5000, 10000) for j in (0, 1))
# MI peaks at 10 before its dip; chi2 at 20-50; MI below chi2 on micro-F1 from 20 to 500 (FS)
assert cv_["mult-mi"][0, 0] > cv_["mult-mi"][1, 0] and cv_["mult-mi"][0, 1] > cv_["mult-mi"][1, 1]
assert all(cv_["mult-mi"][K[k], 0] < cv_["mult-chi2"][K[k], 0] for k in (20, 50, 100, 200, 500))
# positive terms only: above MI from 20 to 10,000 on both averages, below at 10; micro below all terms everywhere (FS)
assert all((cv_["mult-mi+"][i] > cv_["mult-mi"][i]).all() for i in range(1, 10)) and (cv_["mult-mi+"][0] < cv_["mult-mi"][0]).all()
assert (cv_["mult-mi+"][:, 0] < mi_).all() and cv_["mult-mi+"][K[50], 1] > ma_
# chi2 at 50 against all terms: 0.006 below on macro, 0.037 on micro, with 0.3 percent of the vocabulary (FS)
assert r(ma_ - cv_["mult-chi2"][K[50], 1]) == 0.006 and r(mi_ - cv_["mult-chi2"][K[50], 0]) == 0.037 and r(50 / 18135 * 100, 1) == 0.3
# Bernoulli (BNB, FS): best with 10 to 20 terms; macro falls at every step after 10; above the multinomial model with
# the same MI features from 10 to 200 on both averages; the full multinomial model above every Bernoulli micro-F1
assert KS[int(cv_["bern-mi"][:, 0].argmax())] == 20 and KS[int(cv_["bern-mi"][:, 1].argmax())] == 10
bm_ma = list(cv_["bern-mi"][:, 1]) + [bern_all[1]]
assert all(a_ > b_ for a_, b_ in zip(bm_ma, bm_ma[1:]))
assert all((cv_["bern-mi"][K[k]] > cv_["mult-mi"][K[k]]).all() for k in (10, 20, 50, 100, 200))
assert not (cv_["bern-mi"][K[500]] > cv_["mult-mi"][K[500]]).all()
assert mi_ > max(cv_["bern-mi"][:, 0].max(), cv_["bern-chi2"][:, 0].max(), bern_all[0])
assert (cv_["mult-mi"] < [mi_, ma_]).all() and r(cv_["mult-mi"][0, 0]) == 0.781
assert (int(cv_["bern-chi2"][:, 0].argmax()), int(cv_["bern-chi2"][:, 1].argmax())) == (0, 0)
assert cv_["bern-chi2"][0, 1] > ma_ and cv_["bern-chi2"][0, 0] < mi_
# selection helped the Bernoulli model more than any measure helped the multinomial model (FS)
bern_gain = cv_["bern-mi"].max(0) - np.array(bern_all)
mult_gain = max(cv_[m].max(0)[j] - [mi_, ma_][j] for m in ("mult-mi", "mult-chi2", "mult-freq", "mult-mi+") for j in (0, 1))
assert bern_gain.min() > 0.15 and mult_gain < 0.04
# negatively associated terms among the top 50 by MI (FS)
assert neg50["earn"] == 29 and neg50["acq"] == 15 and {min(neg50[c] for c in TOP10 if c not in ("earn", "acq")),
                                                          max(neg50[c] for c in TOP10 if c not in ("earn", "acq"))} == {6, 12}
# positively associated terms per category: more than 2,000 everywhere; fewer than 5,000 for 9 categories (FS)
npos = {}
for c in TOP10:
    N11_, N10_, N01_, N00_ = (a.astype(float) for a in table(c))
    npos[c] = int((N11_ * N00_ > N10_ * N01_).sum())
print("positively associated terms per category:", npos)
assert min(npos.values()) == 2036 and max(npos.values()) == 6462 and min(npos.values()) > 2000
assert sum(v < 5000 for v in npos.values()) == 9 and max(npos.values()) < 10000

# ---------- the grain tables, rankings and top-ten lists (FS) ----------
gc = cells
assert [gc["wheat"][k] for k in ("N11", "N10", "N01", "N00")] == [227, 16, 206, 7320] and r(gc["wheat"]["mi"], 5) == 0.12395
assert r(gc["wheat"]["chi2"], 1) == 3677.9 and (gc["wheat"]["rank_mi"], gc["wheat"]["rank_chi2"]) == (1, 1)
assert r(gc["wheat"]["expected_11_10_01_00"][0], 1) == 13.5 and r(433 / 7769 * 100, 1) == 5.6
assert [gc["lt"][k] for k in ("N11", "N10", "N01", "N00")] == [2, 4316, 431, 3020] and r(gc["lt"]["mi"], 5) == 0.06573
assert (gc["lt"]["rank_mi"], gc["lt"]["rank_chi2"]) == (4, 13) and r(gc["lt"]["chi2"], 1) == 564.3
assert [r(x, 5) for x in gc["lt"]["mi_cells_11_01_10_00"][1:3]] == [0.06458, 0.04559]
assert r(gc["lt"]["mi_cells_11_01_10_00"][0] + gc["lt"]["mi_cells_11_01_10_00"][3], 5) == -0.04443
assert [gc["from"][k] for k in ("N11", "N10", "N01", "N00")] == [210, 2782, 223, 4554] and r(gc["from"]["mi"], 5) == 0.00175
assert (gc["from"]["rank_mi"], gc["from"]["rank_chi2"]) == (340, 605) and r(gc["from"]["chi2"], 1) == 19.3
assert r(gc["from"]["expected_11_10_01_00"][0], 1) == 166.8
top10 = {m: {vocab[i] for i in np.lexsort((order_alpha, -TERM_SCORES[("grain", m)]))[:10]} for m in ("mi", "chi2", "freq")}
print("grain top ten:", {m: sorted(s_) for m, s_ in top10.items()})
assert top10["mi"] == {"agricultur", "corn", "crop", "depart", "export", "grain", "lt", "tonn", "usda", "wheat"}
assert top10["chi2"] == {"agricultur", "barlei", "corn", "crop", "farmer", "grain", "maiz", "tonn", "usda", "wheat"}
assert top10["freq"] == {"agricultur", "corn", "export", "from", "grain", "ha", "mln", "tonn", "wheat", "year"}
fq = TERM_SCORES[("grain", "freq")]
assert sorted(fq, reverse=True)[9] > sorted(fq, reverse=True)[10]          # no tie at the tenth place
print(f"median df of the top 50: MI {np.median(df[top50mi]):.1f}, chi2 {np.median(df[top50x2]):.1f};"
      f" smallest df in the chi2 top 100: {int(df[x2top100].min())}")
assert np.median(df[top50mi]) == 178.5 and np.median(df[top50x2]) == 63 and int((top50mi & top50x2).sum()) == 37
assert int(df[x2top100].min()) == 6 and int(df[np.flatnonzero(top_mask(mi_g, 1))[0]]) == 243
assert int(df[idx["lt"]]) == 4318 and df[idx["lt"]] > N / 2

# ---------- exact and bag-of-terms copies between the test and training stories (TCP, Problem 4) ----------
raw_tr = {}
for f in train_ids:
    raw_tr.setdefault(reuters.raw(f), []).append(f)
exact = {f: raw_tr[reuters.raw(f)] for f in test_ids if reuters.raw(f) in raw_tr}
dup_groups = [v for v in raw_tr.values() if len(v) > 1]
conflicting = [v for v in dup_groups if len({"grain" in labels[x] for x in v}) > 1]
bag_tr = {}
for f in train_ids:
    bag_tr.setdefault(tuple(sorted(collections.Counter(tokens[f]).items())), []).append(f)
bagm = {f: bag_tr[k] for f in test_ids for k in [tuple(sorted(collections.Counter(tokens[f]).items()))] if k in bag_tr}
bag_grain = {f: t for f, t in bagm.items() if "grain" in labels[f]}
all_grain_twins = [f for f, t in bag_grain.items() if all("grain" in labels[x] for x in t)]
print(f"test stories with an exact training copy: {len(exact)} ({sum('grain' in labels[f] for f in exact)} about grain): "
      f"{sorted((f, v) for f, v in exact.items())}")
print(f"training texts held by more than one story: {len(dup_groups)}, with conflicting grain labels: {len(conflicting)}")
print(f"test stories whose bag of terms matches a training story: {len(bagm)}; about grain {len(bag_grain)},"
      f" {len(all_grain_twins)} of them with twins all labeled grain")
assert len(exact) == 3 and sum("grain" in labels[f] for f in exact) == 0 and len(conflicting) == 0
assert sorted((f, v) for f, v in exact.items()) == [("test/14913", ["training/14779"]), ("test/14931", ["training/14770"]),
                                                    ("test/19689", ["training/14150"])]
assert len(bagm) == 31 and len(bag_grain) == 9 and len(all_grain_twins) == 8
assert "test/16624" in bag_grain and "training/6236" in bag_grain["test/16624"] and "grain" in labels["training/6236"]
assert reuters.raw("test/16624") != reuters.raw("training/6236")
assert " ".join(reuters.raw("test/16624").split()) == " ".join(reuters.raw("training/6236").split())
assert sizes["grain"][1] == 149 and 3019 - 149 == 2870 and r(2870 / 3019) == 0.951
# ---------- the worked problems' printed intermediates (TCP, CE) ----------
assert [r(x) for x in OUT["rule_test"][3:]] == [0.895, 0.799, 0.844] and [r(x) for x in OUT["rule_training"][3:]] == [0.837, 0.891, 0.864]
assert r(119 / 133, 4) == 0.8947 and r(119 / 149, 4) == 0.7987 and OUT["rule_training"][0] == 386
assert (r(280 / 582), r(280 / 283), 2 * 280, 582 + 283, r(560 / 865)) == (0.481, 0.989, 560, 865, 0.647)
assert (r(235 / 582), r(235 / 237), 2 * 235, 582 + 237, r(470 / 819)) == (0.404, 0.992, 470, 819, 0.574)
assert (r(130 / 149, 4), r(130 / 173, 4), r(129 / 149), r(131 / 149), r(130 / 172), r(130 / 174)) == (0.8725, 0.7514, 0.866, 0.879, 0.756, 0.747)
assert r(100 / 120, 2) == 0.83 and (0.5 + 0.9) / 2 == 0.7                  # the textbook's two-class example (CE)
assert calib[6][:2] == (1 - 1e-3, 1 - 1e-6) and r(1 - 1e-6, 6) == 0.999999 and r(100 * (1 - 1e-3), 1) == 99.9
# the grain tables as FS prints them
assert r(gc["wheat"]["mi"]) == 0.124 and gc["wheat"]["N01"] + gc["wheat"]["N00"] == 7526 and gc["lt"]["N01"] + gc["lt"]["N00"] == 3451
assert r(gc["lt"]["N01"] / gc["lt"]["expected_11_10_01_00"][2], 2) == 2.24 and f"{np.median(df[top50mi]):.0f}" == "178"
print("page numbers: all checks passed")
