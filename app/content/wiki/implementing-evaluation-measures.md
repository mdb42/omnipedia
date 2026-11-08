---
title: Implementing Evaluation Measures
summary: Computing retrieval measures in practice. The TREC formats for relevance judgments and system runs, a tested Python implementation of precision, recall, average precision, reciprocal rank, and nDCG, the details implementations get wrong, and the standard tools trec_eval, pytrec_eval, and ir_measures.
tags: information retrieval, evaluation, implementation, Python
topic: retrieval-evaluation
---

The measures in this topic are short formulas, and implementing them looks trivial. Yet hand-written evaluation code is a common source of wrong results in retrieval experiments. It may divide average precision by the wrong count, or build the ideal ranking for nDCG from the wrong documents. It may break ties differently from the standard tools, or silently skip topics with no relevant documents. Each mistake changes the numbers, often in a direction that flatters the system being tested. This article gives a compact implementation of the main measures, as defined by Manning, Raghavan, and Schütze (2008, chapter 8), tested against the worked examples in the other articles of this topic, and describes the file formats and standard tools that make results comparable across research groups.

## The TREC formats

Two plain-text formats, introduced by TREC, are the common currency of retrieval evaluation.

A **qrels** file holds the relevance judgments, one per line:

```text
401 0 FBIS3-10082 1
401 0 FBIS3-10169 0
402 0 FT921-1123 2
```

The fields are the topic identifier, an unused iteration field (conventionally 0), the document identifier, and the relevance grade. Grades greater than zero count as relevant for binary measures.

A **run** file holds a system's rankings:

```text
401 Q0 FBIS3-10082 1 14.73 mysystem
401 Q0 LA052390-0089 2 13.91 mysystem
```

The fields are the topic, the literal `Q0`, the document identifier, the rank, the score, and a name for the run. The standard tool, `trec_eval`, ignores the rank column and orders each topic's documents by score, breaking ties by document identifier in descending order. Runs whose scores contain ties can therefore be evaluated in a different order from the one their author intended, and other tools may break ties differently. The implementation below breaks ties by ascending identifier, so it orders tied documents differently from trec_eval. The safe practice is to make scores strictly decreasing, so that no tie-break is needed.

## An implementation

```python
import math
from collections import defaultdict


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
```

Several details in this code prevent the common mistakes:

- **The topics come from the qrels, not the run.** A topic the system returned nothing for still counts, with a score of zero. Iterating over the run's topics instead would silently drop failures and inflate the mean. By default, trec_eval averages only over topics that appear in both the run and the qrels; its `-c` option includes the missing topics with scores of zero.
- **Average precision divides by every relevant document in the qrels,** including those never retrieved, as explained in [[mean-average-precision|mean average precision]].
- **Unjudged documents count as nonrelevant**, through `judged.get(d, 0)`. This is the standard convention, with the consequences discussed in [[relevance-judgments|relevance judgments, pooling, and agreement]].
- **The ideal ranking for nDCG uses all judged documents for the topic,** not only the retrieved ones, as explained in [[ndcg|nDCG]].
- **Topics with no relevant documents score zero** for recall, AP, and nDCG. Some tools skip them instead. Whichever convention is used should be stated, because it changes the mean.

## Testing against the worked examples

The implementation reproduces the worked examples from the other articles. Encoding the two example queries from [[ranked-retrieval-evaluation|evaluating ranked results]] and [[mean-average-precision|mean average precision]] as qrels and run lines, with the never-retrieved relevant document of the first query included in its qrels, and evaluating at $k = 5$:

| Topic | P@5 | R@5 | AP | RR | nDCG@5 |
|---|---|---|---|---|---|
| 1 | 0.400 | 0.400 | 0.522 | 1.000 | 0.509 |
| 2 | 0.400 | 0.667 | 0.425 | 0.500 | 0.478 |
| Mean | 0.400 | 0.533 | 0.474 | 0.750 | 0.493 |

These match the hand calculations: AP 0.522 and 0.425, MAP 0.474, and MRR 0.75. On the graded example from [[ndcg|nDCG]], `ndcg_at` returns 0.961 with linear gain and 0.949 with exponential gain, again matching. Tests like these, built from small cases computed by hand, are the cheapest protection against evaluation bugs, and every measure should have one.

## Standard tools

For published results, standard tools are preferable to custom code, because reviewers and other researchers can reproduce the numbers exactly.

- **trec_eval**, maintained by NIST, is the reference implementation used in TREC. It reads qrels and run files and reports dozens of measures, per topic or averaged.
- **pytrec_eval** gives Python programs direct access to trec_eval's implementation, without writing files or calling an external program (Van Gysel and de Rijke, 2018).
- **ir_measures** provides one interface to measures from several implementations, with measures named precisely, for example `nDCG@10` or `P(rel=2)@5`, so that the exact variant used is recorded with the result (MacAvaney, Macdonald, and Ounis, 2022).

Even with standard tools, the measure variant, the cutoff, the treatment of unjudged documents and of topics with no relevant documents, and the version of the qrels should all be reported. Two papers can both report "nDCG@10" for the same collection and mean different things.

## Putting it together

A complete offline evaluation follows these steps:

1. Run each system on the test topics and write a run file.
2. Compute per-topic measures for each run against the qrels.
3. Report the means, the cutoffs, and the measure variants.
4. Compare systems with a paired [[significance-testing|significance test]] over the per-topic scores.
5. Check how many top-ranked documents were unjudged.

The per-topic scores from step 2 are the input to the significance tests, which is one reason evaluation code should always produce them, not only the means.

## References

- MacAvaney, S., Macdonald, C., and Ounis, I. (2022). Streamlining evaluation with ir-measures. In *Proceedings of ECIR 2022*, 305–310.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, chapter 8. Cambridge University Press.
- National Institute of Standards and Technology. trec_eval. https://github.com/usnistgov/trec_eval
- Van Gysel, C., and de Rijke, M. (2018). Pytrec_eval: An extremely fast Python interface to trec_eval. In *Proceedings of SIGIR 2018*, 873–876.
