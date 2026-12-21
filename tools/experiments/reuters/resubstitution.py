"""Training-set versus held-out evaluation of multinomial Naive Bayes on Reuters-21578.

The ten classifiers of reuters_nb.py (one per category of TOP10, all training terms, add-one
smoothing) are evaluated once on the training stories they were built from and once on the
held-out test stories. Used by the Evaluating Classifiers article. Writes no file.

    python resubstitution.py      (set NLTK_DATA_DIR if the data is elsewhere)
"""
from reuters_nb import *

vocab = {t for f in train_ids for t in tokens[f]}
models = {cls: train_multinomial(train_ids, cls, vocab) for cls in TOP10}
result = {}
for split_name, ids in (("training documents", train_ids), ("held-out test documents", test_ids)):
    TP = FP = FN = 0; per = {}
    for cls in TOP10:
        m = models[cls]
        tp = fp = fn = 0
        for f in ids:
            p = predict_multinomial(m, f, vocab); y = cls in labels[f]
            tp += p and y; fp += p and not y; fn += (not p) and y
        pr = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
        per[cls] = 2 * pr * rc / (pr + rc) if pr + rc else 0; TP += tp; FP += fp; FN += fn
    micro, macro = 2 * TP / (2 * TP + FP + FN), sum(per.values()) / 10
    result[split_name] = (micro, macro)
    print(f"{split_name:24s} micro {micro:.3f} macro {macro:.3f}   (unrounded {micro:.6f} / {macro:.6f})")

# The numbers the article prints, checked against the unrounded values.
(tr_mi, tr_ma), (te_mi, te_ma) = result["training documents"], result["held-out test documents"]
assert (len(train_ids), len(test_ids), len(vocab)) == (7769, 3019, 18135)
assert abs(tr_mi - 0.860504) < 5e-7 and abs(tr_ma - 0.772165) < 5e-7
assert abs(te_mi - 0.835348) < 5e-7 and abs(te_ma - 0.721290) < 5e-7
assert (round(tr_mi, 3), round(tr_ma, 3), round(te_mi, 3), round(te_ma, 3)) == (0.861, 0.772, 0.835, 0.721)
gap_mi, gap_ma = tr_mi - te_mi, tr_ma - te_ma
assert round(gap_mi, 3) == 0.025 and round(gap_ma, 3) == 0.051     # from unrounded values (rounded ones give 0.026)
assert 1.95 < gap_ma / gap_mi < 2.05                                   # "about twice as much"
print(f"overstatement on training stories: micro {gap_mi:.3f}, macro {gap_ma:.3f} (ratio {gap_ma / gap_mi:.2f}); all checks passed")
