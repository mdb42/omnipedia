"""Evaluation measures for the Retrieval Evaluation articles.

The first block is the implementation printed in the article implementing-evaluation-measures,
kept here verbatim so that it is run and tested (worked_examples.py checks it against the hand
calculations). The second block adds the measures and variants the other articles trace:
interpolated precision, R-precision, F_beta, DCG with different gains and discounts.
"""
import math
from collections import defaultdict


# ---- verbatim from implementing-evaluation-measures.md ----

def read_qrels(lines):
    """TREC qrels: 'topic iteration docno relevance' per line."""
    qrels = defaultdict(dict)
    for line in lines:
        topic, _, doc, rel = line.split()
        qrels[topic][doc] = int(rel)
    return qrels


def read_run(lines):
    """TREC run: 'topic Q0 docno rank score tag'. Ranked by score, ties by docno."""
    scored = defaultdict(list)
    for line in lines:
        topic, _, doc, _, score, _ = line.split()
        scored[topic].append((float(score), doc))
    return {t: [d for _, d in sorted(docs, key=lambda x: (-x[0], x[1]))]
            for t, docs in scored.items()}


def precision_at(ranking, judged, k):
    return sum(1 for d in ranking[:k] if judged.get(d, 0) > 0) / k


def recall_at(ranking, judged, k):
    relevant = sum(1 for g in judged.values() if g > 0)
    return sum(1 for d in ranking[:k] if judged.get(d, 0) > 0) / relevant if relevant else 0.0


def average_precision(ranking, judged):
    relevant = sum(1 for g in judged.values() if g > 0)
    if relevant == 0:
        return 0.0
    hits, total = 0, 0.0
    for k, d in enumerate(ranking, 1):
        if judged.get(d, 0) > 0:
            hits += 1
            total += hits / k
    return total / relevant          # divide by all relevant, not just those retrieved


def reciprocal_rank(ranking, judged):
    for k, d in enumerate(ranking, 1):
        if judged.get(d, 0) > 0:
            return 1 / k
    return 0.0


def ndcg_at(ranking, judged, k, exponential=False):
    gain = (lambda g: 2 ** g - 1) if exponential else (lambda g: g)
    dcg = sum(gain(judged.get(d, 0)) / math.log2(i + 1) for i, d in enumerate(ranking[:k], 1))
    ideal = sorted(judged.values(), reverse=True)[:k]
    idcg = sum(gain(g) / math.log2(i + 1) for i, g in enumerate(ideal, 1))
    return dcg / idcg if idcg > 0 else 0.0


def evaluate(qrels, run, k=10):
    per_topic = {}
    for topic, judged in qrels.items():
        ranking = run.get(topic, [])
        per_topic[topic] = {
            f"P@{k}": precision_at(ranking, judged, k),
            f"R@{k}": recall_at(ranking, judged, k),
            "AP": average_precision(ranking, judged),
            "RR": reciprocal_rank(ranking, judged),
            f"nDCG@{k}": ndcg_at(ranking, judged, k),
        }
    means = {m: sum(s[m] for s in per_topic.values()) / len(per_topic)
             for m in next(iter(per_topic.values()))}
    return per_topic, means


# ---- additional measures on a list of judgments (1 = relevant, 0 = not), rank order ----

def pr_points(rels, R):
    """[(k, hits, P@k, R@k)] for k = 1..len(rels)."""
    out, h = [], 0
    for k, r in enumerate(rels, 1):
        h += 1 if r > 0 else 0
        out.append((k, h, h / k, h / R))
    return out


def interpolated(rels, R, levels):
    """Interpolated precision max_{r' >= r} p(r') at each recall level (0 when unreachable)."""
    pts = pr_points(rels, R)
    return [max([p for _, _, p, rc in pts if rc >= lev - 1e-12], default=0.0) for lev in levels]


def ap_list(rels, R):
    pts = pr_points(rels, R)
    return sum(p for (k, h, p, rc), r in zip(pts, rels) if r > 0) / R if R else 0.0


def r_precision(rels, R):
    return sum(1 for r in rels[:R] if r > 0) / R


def f_beta(P, Rc, beta=1.0):
    if P == 0 and Rc == 0:
        return 0.0
    b2 = beta * beta
    return (b2 + 1) * P * Rc / (b2 * P + Rc)


def dcg(grades, k=None, gain='linear', discount='log2'):
    """gain: 'linear' rel, 'exp' 2^rel - 1. discount: 'log2' 1/log2(i+1),
    ('log', b) 1/log_b(i+1), ('jk', b) Jarvelin-Kekalainen 2002: none for i < b, else 1/log_b(i)."""
    g = (lambda x: x) if gain == 'linear' else (lambda x: 2 ** x - 1)
    total = 0.0
    for i, rel in enumerate(grades[:k] if k else grades, 1):
        if discount == 'log2':
            d = 1 / math.log2(i + 1)
        elif discount[0] == 'log':
            d = 1 / math.log(i + 1, discount[1])
        elif discount[0] == 'jk':
            d = 1.0 if i < discount[1] else 1 / math.log(i, discount[1])
        else:
            raise ValueError(discount)
        total += g(rel) * d
    return total


def ndcg_list(grades, pool, k=None, gain='linear', discount='log2'):
    ideal = sorted(pool, reverse=True)
    i = dcg(ideal, k, gain, discount)
    return dcg(grades, k, gain, discount) / i if i > 0 else 0.0
