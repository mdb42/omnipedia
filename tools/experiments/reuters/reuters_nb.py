"""Text classification experiments on Reuters-21578 (ModApte split via NLTK).

One binary classifier per category for the ten largest categories, as in
Manning, Raghavan, and Schütze (2008, ch. 13). Local only; not deployed.
"""
import collections, math, re, os, sys
import nltk
nltk.data.path.insert(0, os.environ.get("NLTK_DATA_DIR", "nltk_data"))
from nltk.corpus import reuters
from nltk.stem import PorterStemmer

STOP = set("a an and are as at be but by for if in into is it no not of on or such that the their then there these they this to was will with said".split())
stem = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem
def analyze(text):
    return [stem(w) for w in re.findall(r"[a-z]+", text.lower()) if w not in STOP and len(w) > 1]

TOP10 = ["earn", "acq", "money-fx", "grain", "crude", "trade", "interest", "ship", "wheat", "corn"]
# The vector space experiments (reuters_vector.py, reuters_knn.py) use a different set on purpose: the two
# largest categories, grain (the running example), and the seven categories ranked 11 to 17 by training size.
VS10 = ["earn", "acq", "grain", "money-supply", "dlr", "sugar", "oilseed", "coffee", "gnp", "gold"]
train_ids = [f for f in reuters.fileids() if f.startswith("training/")]
test_ids = [f for f in reuters.fileids() if f.startswith("test/")]
tokens = {f: analyze(reuters.raw(f)) for f in reuters.fileids()}
labels = {f: set(reuters.categories(f)) for f in reuters.fileids()}

def train_multinomial(ids, cls, vocab):
    pos = [f for f in ids if cls in labels[f]]; neg = [f for f in ids if cls not in labels[f]]
    model = {}
    for name, docs in (("pos", pos), ("neg", neg)):
        counts = collections.Counter(t for f in docs for t in tokens[f] if t in vocab)
        total = sum(counts.values())
        model[name] = (math.log(len(docs) / len(ids)), {t: math.log((counts[t] + 1) / (total + len(vocab))) for t in vocab})
    return model
def predict_multinomial(model, f, vocab):
    s = {}
    for name, (prior, cond) in model.items():
        s[name] = prior + sum(cond[t] for t in tokens[f] if t in vocab)
    return s["pos"] > s["neg"]

def train_bernoulli(ids, cls, vocab):
    pos = [f for f in ids if cls in labels[f]]; neg = [f for f in ids if cls not in labels[f]]
    model = {}
    for name, docs in (("pos", pos), ("neg", neg)):
        dfc = collections.Counter(t for f in docs for t in set(tokens[f]) if t in vocab)
        model[name] = (math.log(len(docs) / len(ids)), {t: (dfc[t] + 1) / (len(docs) + 2) for t in vocab})
    return model
def predict_bernoulli(model, f, vocab):
    present = set(tokens[f]) & vocab; s = {}
    for name, (prior, p) in model.items():
        s[name] = prior + sum(math.log(p[t]) if t in present else math.log(1 - p[t]) for t in vocab)
    return s["pos"] > s["neg"]

def contingency(ids, cls, term_docs):
    pass

def select(ids, cls, k, method):
    N = len(ids); in_c = {f for f in ids if cls in labels[f]}; Nc = len(in_c)
    df = collections.Counter(t for f in ids for t in set(tokens[f]))
    dfc = collections.Counter(t for f in in_c for t in set(tokens[f]))
    scores = {}
    for t, n_t in df.items():
        N11 = dfc[t]; N10 = n_t - N11; N01 = Nc - N11; N00 = N - N11 - N10 - N01
        if method == "freq":
            scores[t] = N11
        elif method == "mi":
            mi = 0.0
            for n, a, b in ((N11, N11 + N10, N11 + N01), (N01, N01 + N00, N11 + N01), (N10, N11 + N10, N10 + N00), (N00, N01 + N00, N10 + N00)):
                if n: mi += n / N * math.log2(N * n / (a * b))
            scores[t] = mi
        elif method == "chi2":
            num = (N11 + N10 + N01 + N00) * (N11 * N00 - N10 * N01) ** 2
            den = (N11 + N01) * (N11 + N10) * (N10 + N00) * (N01 + N00)
            scores[t] = num / den if den else 0
    return {t for t, _ in sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:k]}

def evaluate(train_fn, pred_fn, vocab_fn):
    per = {}; TP = FP = FN = 0
    for cls in TOP10:
        vocab = vocab_fn(cls)
        m = train_fn(train_ids, cls, vocab)
        tp = fp = fn = 0
        for f in test_ids:
            p = pred_fn(m, f, vocab); y = cls in labels[f]
            tp += p and y; fp += p and not y; fn += (not p) and y
        prec = tp / (tp + fp) if tp + fp else 0; rec = tp / (tp + fn) if tp + fn else 0
        per[cls] = 2 * prec * rec / (prec + rec) if prec + rec else 0
        TP += tp; FP += fp; FN += fn
    micro = 2 * TP / (2 * TP + FP + FN)
    return per, micro, sum(per.values()) / len(per)

if __name__ == "__main__":
    full_vocab = {t for f in train_ids for t in tokens[f]}
    print("train", len(train_ids), "test", len(test_ids), "vocab", len(full_vocab))
    for cls in TOP10:
        print(cls, sum(cls in labels[f] for f in train_ids), sum(cls in labels[f] for f in test_ids))
    per, mi, ma = evaluate(train_multinomial, predict_multinomial, lambda c: full_vocab)
    print("multinomial all features: micro", round(mi, 3), "macro", round(ma, 3), {c: round(v, 3) for c, v in per.items()})
    for method in ["mi", "chi2", "freq"]:
        for k in [10, 50, 100, 500, 1000, 5000]:
            per, mi_, ma_ = evaluate(train_multinomial, predict_multinomial, lambda c, m=method, k=k: select(train_ids, c, k, m))
            print(f"multinomial {method:4s} k={k:5d}: micro {mi_:.3f} macro {ma_:.3f}")
    for k in [50, 100, 500, 1000]:
        per, mi_, ma_ = evaluate(train_bernoulli, predict_bernoulli, lambda c, k=k: select(train_ids, c, k, "mi"))
        print(f"bernoulli   mi   k={k:5d}: micro {mi_:.3f} macro {ma_:.3f}")
    cls = "grain"
    for method in ["mi", "chi2", "freq"]:
        print(method, "top terms for", cls, sorted(select(train_ids, cls, 10, method)))
