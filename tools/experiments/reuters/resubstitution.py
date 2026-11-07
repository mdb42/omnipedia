"""Training-set versus held-out evaluation of multinomial Naive Bayes on Reuters."""
from reuters_nb import *
vocab = {t for f in train_ids for t in tokens[f]}
for split_name, ids in (("training documents", train_ids), ("held-out test documents", test_ids)):
    TP = FP = FN = 0; per = {}
    for cls in TOP10:
        m = train_multinomial(train_ids, cls, vocab)
        tp = fp = fn = 0
        for f in ids:
            p = predict_multinomial(m, f, vocab); y = cls in labels[f]
            tp += p and y; fp += p and not y; fn += (not p) and y
        pr = tp / (tp + fp) if tp + fp else 0; rc = tp / (tp + fn) if tp + fn else 0
        per[cls] = 2 * pr * rc / (pr + rc) if pr + rc else 0; TP += tp; FP += fp; FN += fn
    print(f"{split_name:24s} micro {2*TP/(2*TP+FP+FN):.3f} macro {sum(per.values())/10:.3f}")
