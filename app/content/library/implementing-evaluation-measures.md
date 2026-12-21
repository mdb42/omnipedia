---
title: Implementing Evaluation Measures
summary: How retrieval measures are computed in practice. The TREC qrels and run formats, a tested 73-line Python implementation of precision and recall at k, average precision, reciprocal rank and nDCG, the conventions it fixes and why the opposite choices can only raise a score, and worked cases where the code, the textbook definitions and trec_eval disagree (ties in the scores, on a four-document example and on 225 Cranfield queries; interpolated precision; unjudged documents; topics missing from a run; the geometric mean), with trec_eval read from its source at versions 9.0.8 and 10.0. Then pytrec_eval and ir_measures, what a report should state, and four worked problems.
tags: information retrieval, evaluation, implementation, Python
parent: retrieval-evaluation
---

A 73-line Python implementation of precision and recall at $k$, average precision, reciprocal rank and nDCG reproduces hand calculations: AP 0.522 and 0.425 on two worked queries, MAP 0.474, MRR 0.75, nDCG 0.961. It averages over all judged topics, divides AP by all relevant documents, counts unjudged documents as nonrelevant and builds nDCG's ideal ranking from all judged documents; each opposite can only raise a score. trec_eval breaks ties by identifier, descending as strings, so a four-document tie scores AP 0.700 against the intended order's 1.000, and on 179 of the BIM's 225 Cranfield queries AP differs from ties broken by ascending document number. Limits: trec_eval was read from source, not run, at versions 9.0.8 and 10.0, which differ on interpolation and missing topics; ties were measured only on Cranfield.

Evaluation code can run without error and still print the wrong number. The worked ranking of the measure articles answers a query with five relevant documents, and it finds four of them, at ranks 1, 3, 6 and 9 of ten. Its average precision is 0.522 by hand. A program that divides by the four relevant documents it found, rather than all five, reports 0.653. One that builds nDCG's ideal ranking from the retrieved documents alone reports a binary nDCG@10 of 0.842 instead of 0.732. Both programs run without error and print plausible numbers, and both numbers are too high. Real runs then add cases the formulas do not settle at all: two documents with the same score, a topic in the judgments with no ranking, a retrieved document that no one judged.

An evaluation measure is a formula. An implementation of it is the formula plus a set of **conventions**, the decisions the formula leaves open: which topics are averaged, how tied documents are ordered, what an unjudged document counts as, and how a recall level becomes a rank. Two correct programs with different conventions return different numbers for the same run, and a number compared across papers is comparable only if its conventions are the same. That is the problem shared tools address: Van Gysel and de Rijke (2018, §1) wrote pytrec_eval, which lets Python programs call trec_eval's own code, to "avoid a wild growth of ad-hoc Python-based evaluation measure implementations".

This page assumes the measures as their own articles define them: [[mean-average-precision|Mean Average Precision]], [[ndcg|Discounted Cumulative Gain and nDCG]], [[ranked-retrieval-evaluation|Evaluating Ranked Results]] (precision and recall at $k$, interpolation, reciprocal rank) and [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] (unjudged documents). It is the home of the TREC qrels and run formats, of the site's reference implementation of the measures, and of the conventions on which implementations differ. It follows Manning, Raghavan and Schütze (2008, §8.4) for the definitions, and the source code of trec_eval at versions 9.0.8 (3 September 2020) and 10.0 (18 June 2026) for that tool's behavior; where the two versions differ, the page says so. The code is kept in `tools/experiments/eval_measures/measures.py`. The hand-sized examples are run by `worked_examples.py` there and the Cranfield measurements by `cranfield_measures.py`, and the figure is drawn by `tools/figures/implementing-evaluation-measures.py`.

## The TREC formats for judgments and runs

Two plain-text formats from TREC hold the judgments and the rankings of an offline evaluation. trec_eval reads both, and ir_measures accepts them as well (MacAvaney, Macdonald, and Ounis, 2022, §3).

A **qrels** file holds the relevance judgments, one per line:

```text
401 0 FBIS3-10082 1
401 0 FBIS3-10169 0
402 0 FT921-1123 2
```

The fields are the topic identifier, an iteration field that trec_eval ignores (conventionally 0), the document identifier, and the relevance grade. Grades greater than zero count as relevant for binary measures. trec_eval reads a grade as an integer between −127 and 127 (`get_qrels.c`, both versions) and treats a negative grade as a document that is in the pool but was not judged (`form_res_rels.c`, both versions).

A **run** file holds a system's rankings:

```text
401 Q0 FBIS3-10082 1 14.73 mysystem
401 Q0 LA052390-0089 2 13.91 mysystem
```

The fields are the topic, the literal `Q0`, the document identifier, the rank, the score, and a name for the run.

The rank column looks authoritative, but trec_eval ignores it. The file reader says so in a comment: "note that the rank field is ignored here; internally ranks will be assigned by sorting by the sim field" (`get_trec_results.c`). The sort puts higher scores first and breaks ties by document identifier in descending order, compared as strings (`form_res_rels.c`, function `comp_sim_docno`, the same in 9.0.8 and 10.0). Version 9.0.8 reads scores in single precision (`trec_format.h`), so scores that agree to about seven significant digits also tie there; 10.0 reads them in double precision. Either way the tie is decided on the scores as written in the run file. A run whose scores tie can therefore be evaluated in an order its author did not intend. The implementation below breaks ties by ascending identifier, so it orders tied documents differently from trec_eval. With strictly decreasing scores no tie-break is needed, and every tool that sorts by score finds the same order. How much the tie-break can matter is worked out in the section on ties below.

Two more of trec_eval's input rules matter for hand-written code. It stops with an error when a run lists the same document twice for one topic (`form_res_rels.c`). And its `-M` option, which keeps only the first $M$ documents of each topic, applies after the sort by score, not to the rank column.

## An implementation in 73 lines

The readers for both formats and the main measures fit in the 73 lines of Python below, docstrings and blank lines included. The measures are those of Manning, Raghavan and Schütze (2008, §8.4); [[ranked-retrieval-evaluation|Evaluating Ranked Results]], [[mean-average-precision|Mean Average Precision]] and [[ndcg|Discounted Cumulative Gain and nDCG]] derive them.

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
    gain = (lambda g: 2 ** max(g, 0) - 1) if exponential else (lambda g: max(g, 0))   # negative grades gain 0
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

The code makes six choices that the formulas leave open, and at each of them implementations go wrong or differ:

- **The topics come from the qrels, not the run.** A topic the system returned nothing for still counts, with a score of zero. Averaging only over the topics that are in both the run and the qrels, as trec_eval 9.0.8 does by default, would silently drop failures. Since no score is below zero, dropping a topic that scores zero can only raise the mean.
- **Average precision divides by every relevant document in the qrels,** including those never retrieved, so that a missed relevant document contributes zero, as Manning, Raghavan and Schütze (2008, §8.4) put it: "When a relevant document is not retrieved at all, the precision value in the above equation is taken to be 0." Dividing by the retrieved relevant documents instead uses a smaller denominator and can only raise AP; on the worked ranking it gives 0.653 for 0.522 ([[mean-average-precision|Mean Average Precision]]).
- **Unjudged documents count as nonrelevant**, through `judged.get(d, 0)`. This is the usual convention, with the consequences discussed in [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]].
- **The ideal ranking for nDCG uses all judged documents for the topic,** not only the retrieved ones. An ideal built from the retrieved documents alone can only be smaller, which can only raise nDCG; on the worked ranking it turns 0.732 into 0.842 ([[ndcg|Discounted Cumulative Gain and nDCG]]).
- **A negative grade counts as gain 0 in nDCG.** Some judgment files contain negative codes, such as the single −1 entry that every Cranfield query has, whose meaning [[test-collections|Test Collections and the Cranfield Paradigm]] examines. The binary measures already treat any grade that is not above 0 as nonrelevant, and `ndcg_at` gives such a grade a gain of 0, so that it can never subtract from the score.
- **Topics with no relevant documents score zero** for recall, AP and nDCG. trec_eval does the same for AP and nDCG (`m_map.c`, `m_ndcg.c`). Either way the convention changes the mean, so a report should state it.

Four of these choices share a direction. The opposite of each discards something the default counts against the system: a topic with no output, a relevant document never retrieved, the part of the ideal ranking the system missed, or a retrieved document no one judged (by removing it from the ranking, as the section on unjudged documents shows). Discarding any of them can only raise the score. The code does not check one thing that trec_eval refuses: a document listed twice for a topic is kept twice, and `precision_at` would count a relevant duplicate twice.

## Testing the code against the worked examples

The code reproduces the hand calculations of the measure articles on two example queries:

- the worked ranking of [[ranked-retrieval-evaluation|Evaluating Ranked Results]], with relevant documents at ranks 1, 3, 6 and 9, and its never-retrieved fifth relevant document included in the qrels;
- the second query of [[mean-average-precision|Mean Average Precision]], with three relevant documents at ranks 2, 5 and 8.

Encoded as qrels and run lines and evaluated at $k = 5$, they give:

| Topic | P@5 | R@5 | AP | RR | nDCG@5 |
|---|---|---|---|---|---|
| 1 | 0.400 | 0.400 | 0.522 | 1.000 | 0.509 |
| 2 | 0.400 | 0.667 | 0.425 | 0.500 | 0.478 |
| Mean | 0.400 | 0.533 | 0.474 | 0.750 | 0.493 |

These match the hand calculations: AP 0.522 and 0.425, MAP 0.474, and MRR 0.75. On the graded example of [[ndcg|Discounted Cumulative Gain and nDCG]], `ndcg_at` returns 0.961 with linear gain and 0.949 with exponential gain, again matching. A test of this kind, a small case computed by hand and compared with the program, catches exactly the mistakes of the opening example: the wrong denominator and the wrong ideal ranking each change a hand-checkable number.

The 73-line block on this page is kept, character for character, in `tools/experiments/eval_measures/measures.py` in the site's repository. The script `worked_examples.py` there checks two things: that the code block on this page matches the file, and that the file reproduces the numbers of the measure articles. Most are compared with a value copied from the article into the script; the worked problems of [[significance-testing|Comparing Systems with Significance Tests]] are compared with that article's own text, which the script reads.

The same file (197 lines in all) holds, after the printed block, the measures that the other articles define and this code block omits. They take a list of judgments in rank order instead of run and qrels dictionaries, and each is tested against its article's hand calculation on the worked ranking:

| Function | Measure | Value on the worked ranking |
|---|---|---|
| `r_precision` | R-precision ([[ranked-retrieval-evaluation|Evaluating Ranked Results]]) | 0.400 |
| `interpolated` | interpolated precision at given recall levels | 11-point mean 0.566 |
| `dcg`, `ndcg_list` | DCG and nDCG with either gain and several discounts ([[ndcg|Discounted Cumulative Gain and nDCG]]) | binary nDCG@10 0.732 |
| `bpref` | bpref as defined by Buckley and Voorhees, bpref-10, and trec_eval's variant ([[relevance-judgments|Relevance Judgments, Pooling, and Agreement]]) | 0.44; 0.64 with ranks 2 and 4 unjudged |
| `rbp`, `rbp_residual` | rank-biased precision and its residual | 0.427 and 0.107 at $p = 0.8$ |
| `err` | expected reciprocal rank | 0.922 on the graded example of the nDCG article |

The last two rows are measures built on an explicit model of the user, derived in [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]].

Agreement with hand calculations shows that the code is right on cases where every definition agrees. The harder cases are those where the definitions leave room.

## Where implementations disagree

Two correct implementations of the same measure can return different numbers, because the definitions leave some decisions open. The cases below are small enough to check by hand, and each shows a difference between the implementation on this page, the textbook definitions of Manning, Raghavan and Schütze (2008, §8.4), and trec_eval. The trec_eval behavior is read from its source code (National Institute of Standards and Technology, trec_eval, versions 9.0.8 and 10.0, the files named in each case); it was not run.

### Ties in the scores

A topic has three relevant documents, `12`, `10` and `7`. A run scores document `12` at 3.0, documents `10`, `7`, `8` and `9` all at 2.0, and document `11` at 1.0. Its rank column lists the tied documents in the order 10, 7, 8, 9.

**Example (string order is not numeric order).** trec_eval breaks the tie by identifier in descending order, compared as strings, so of the four tied documents it puts `9` first and `10` last. As strings, `9` comes after `8`, `7` and `10`, because the comparison looks at the first character. Each tool sorts by score and then resolves the tie its own way:

| Tie-break | Order of the tied documents | AP | P@3 |
|---|---|---|---|
| The rank column, as the author intended | 10, 7, 8, 9 | 1.000 | 1.000 |
| trec_eval: identifier descending, as strings | 9, 8, 7, 10 | 0.700 | 0.333 |
| This page's code: identifier ascending, as strings | 10, 7, 8, 9 | 1.000 | 1.000 |
| Identifier ascending, as numbers | 7, 8, 9, 10 | 0.867 | 0.667 |

The implementation on this page agrees with the author here only because `10` happens to sort first as a string; no rule based on identifiers can recover an order that the scores do not carry. Over all 24 orderings of the tied block, AP ranges from 0.700 to 1.000. The order of four tied documents alone moves AP by as much as 0.3.

Whether this matters on a real collection depends on how often a model produces ties. The [[binary-independence-model|Binary Independence Model]] without relevance information scores a document by summing a weight for each query term it contains, so all documents that contain the same query terms tie. On Cranfield, `cranfield_measures.py` finds a tie among the BIM's top ten documents, or between its tenth and eleventh, for 121 of the 225 queries. For TF-IDF it finds none, and for BM25 one. The script rounds scores to ten decimals, and casting them to single precision, as 9.0.8 reads them, changes no query's AP under trec_eval's tie-break. Our reading of the difference is that the TF-IDF and BM25 scores also depend on term frequencies and document lengths, which seldom coincide exactly. The script computes each model's MAP (to a depth of 1,000) under three tie-breaks:

| Model | MAP, ties by ascending number (as in [[comparing-ranking-models|Comparing Ranking Models]]) | MAP, ties by ascending string (this page's code) | MAP, trec_eval's tie-break | Queries whose AP differs between the first and third |
|---|---|---|---|---|
| BIM | 0.2204 | 0.2184 | 0.2182 | 179 |
| TF-IDF | 0.2942 | 0.2942 | 0.2942 | 0 |
| BM25 | 0.3066 | 0.3066 | 0.3065 | 8 |

{{figure: tie-breaking-cranfield.svg | Per-query average precision on Cranfield with ties broken by ascending document number (horizontal axis) and by trec_eval's rule (vertical axis). Notice that for the BIM, whose scores tie heavily, 179 of 225 queries move off the diagonal; the largest change takes one query from AP 1 to 0.68. For BM25 only 8 queries change, all by less than 0.01. The means differ by about 0.002 for the BIM, small next to the per-query changes.}}

For the BIM the means barely move, because the per-query changes fall on both sides of the diagonal and largely cancel. Individual queries change by up to 0.321. A [[significance-testing|significance test]] works on the per-query values, so it sees those changes in full. A run with heavy ties should therefore either break them deliberately, for example by adding a tiny decreasing amount to the scores in the intended order, or be reported with its tie-break stated.

A retrieval engine meets the same question when it chooses its top $k$. [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] fixes a tie rule, decreasing score and then increasing document identifier, so that its proof that pruning returns exactly the top $k$ still holds when scores tie.

### Interpolated precision at recall levels

The textbook takes the interpolated precision at recall level $r$ to be the highest precision found at any recall of at least $r$ (Manning, Raghavan, and Schütze, 2008, §8.4, equation 8.7). trec_eval's `iprec_at_recall` works differently (`m_iprec_at_recall.c`). It turns each level into a number of relevant documents, and then takes the highest precision from the rank of that relevant document onward. The two agree whenever trec_eval's count is the smallest one that reaches recall $r$, that is, $r \times R$ rounded up, where $R$ is the number of relevant documents.

The rule that turns a level into a count changed between versions. In 10.0, trec_eval rounds $r \times R$ to the nearest integer. In 9.0.8 and before, it added 0.9 and truncated. For the eleven standard levels, $r \times R$ is a whole number of tenths, so adding 0.9 and truncating rounds up, which is the textbook's count. The exception is floating-point error: a product such as $0.7 \times 3 = 2.1$ is stored as slightly less, so the sum falls short of 3 and truncates to 2. A comment in the 10.0 source gives the reason for the change, that the old way "is not platform-safe", and warns that rounding "may break equivalence" with historical implementations, old trec_eval among them (`m_iprec_at_recall.c`). The changelog of 10.0 lists "Breaking fix: change uses of int truncation to round/floor."

When $R = 5$, as in the first worked query, every version agrees with the textbook at all eleven levels. When $R = 3$ they need not. For the second worked query, with relevant documents at ranks 2, 5 and 8, the textbook and trec_eval 10.0 give:

| Recall level | 0.0 to 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 | 11-point mean |
|---|---|---|---|---|---|---|---|---|---|
| Textbook | 0.500 | 0.400 | 0.400 | 0.400 | 0.375 | 0.375 | 0.375 | 0.375 | 0.427 |
| trec_eval 10.0 | 0.500 | 0.500 | 0.400 | 0.400 | 0.400 | 0.400 | 0.375 | 0.375 | 0.441 |

At level 0.4, the textbook needs recall of at least 0.4, which the query first reaches with its second relevant document (recall 0.667, at rank 5, precision 0.4). trec_eval 10.0 rounds $0.4 \times 3 = 1.2$ to 1 and starts from the first relevant document (rank 2, precision 0.5). At 0.7 and 0.8 the same rounding, of $2.1$ and $2.4$ to 2, uses the second relevant document instead of the third. trec_eval 9.0.8 agrees with the textbook at every level of this query except 0.7, the floating-point case above, where it also uses the second relevant document. The difference is small and systematic: a count at most the textbook's means a maximum over at least as many ranks, so in either version trec_eval's values are never below the textbook's.

### Unjudged documents

The implementation on this page, like trec_eval by default, counts an unjudged document as nonrelevant. trec_eval's `-J` option instead removes unjudged documents from the ranking before computing anything, which yields the condensed list that [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] describes. Its help text warns: "DO NOT USE, unless you really know what you're doing - very easy to get reasonable looking numbers in a file that you will later forget were calculated with the -J flag" (`trec_eval.c`, both versions). Suppose the documents at ranks 2 and 4 of the first worked query had never been judged:

| Treatment of the unjudged documents | AP | P@5 |
|---|---|---|
| As nonrelevant (default) | 0.522 | 0.400 |
| Removed from the ranking (`-J`) | 0.664 | 0.600 |

Removing them closes the gaps, so the relevant documents at ranks 3, 6 and 9 move up to 2, 4 and 7. Neither number is the true value, which depends on whether the two documents are relevant. The first treats ignorance as failure, the second as if the documents did not exist. Removal also has a direction: taking out documents that counted as nonrelevant can only move relevant documents up, so it can only raise precision at each relevant document, and AP with it.

One consequence of trec_eval's reading of grades is easy to miss. A negative grade in the qrels marks a document as in the pool but unjudged (`form_res_rels.c`), so `-J` removes it too. The implementation on this page treats the same grade as judged nonrelevant. Without `-J` the two agree on every measure in the printed code, since both give such a document no credit and neither counts it among the relevant. They part on bpref, which counts judged nonrelevant documents: trec_eval's `bpref` skips a document in the pool but unjudged (`m_bpref.c`).

### Topics missing from the run

**Example (a topic the run omits).** The qrels have three topics, and the run has rankings for only the two worked queries. The implementation on this page reports a MAP of 0.316, and trec_eval 9.0.8 by default reports 0.474. trec_eval 9.0.8 averages over the topics that appear in both the run and the qrels, two here, giving $(0.522 + 0.425)/2 = 0.474$. With `-c` it averages over all topics in the qrels, scoring the missing one 0, and MAP is $0.947/3 = 0.316$. The implementation on this page always does the latter, because it iterates over the qrels.

The versions differ here, by their source (`trec_eval.c`). Version 9.0.8 skips a missing topic silently. Version 10.0 as released stops with an error when a topic in the qrels has no results and `-c` was not given. A later tag, 10.0-rc4 (2 December 2026), prints a warning and skips the topic. pytrec_eval returns values only for topics in both the run and the qrels (`pytrec_eval.cpp`, release 0.5), so a mean taken over its output is a mean over the intersection.

trec_eval's README recommends `-c` for official use: "Official TREC usage might be something like trec_eval -q -c -M1000 official_qrels submitted_results to ensure correct evaluation if submitted_results doesn't have results for all queries, or returns more than 1000 documents per query." Averaging over the intersection lets a system that fails on some topics keep its score by producing no output for them.

### GMAP and zero scores

The geometric mean of average precisions is zero, and its logarithm undefined, as soon as one topic has AP of zero. trec_eval's `gm_map` replaces each AP by the larger of it and 0.00001 before taking logarithms (`m_gm_map.c`, both versions). The floor is a convention like the others: Problem 3 below shows that moving it from 0.00001 to 0.001 changes GMAP on three topics from 0.013 to 0.061. [[mean-average-precision|Mean Average Precision]] explains what the geometric mean is for.

### A checklist of conventions

The table sets the implementation on this page beside trec_eval. Where a cell names no version, 9.0.8 and 10.0 agree.

| Decision | This page's code | trec_eval |
|---|---|---|
| Order of documents | by score, ties by identifier ascending (as strings) | by score, ties by identifier descending (as strings); rank column ignored; 9.0.8: scores in single precision |
| Topics averaged | all topics in the qrels | 9.0.8: topics in both qrels and run; 10.0: an error if a qrels topic has no results; `-c`: all topics in the qrels |
| Unjudged documents | nonrelevant | nonrelevant (`-J` removes them) |
| Negative grade | judged nonrelevant, gain 0 | in the pool but unjudged: no credit, removed by `-J` |
| Relevant | grade greater than 0 | grade at least 1 (`-l` changes the threshold) |
| AP denominator | all relevant documents in the qrels | the same |
| nDCG gain and discount | grade (a negative grade as 0), $1/\log_2(i + 1)$ | grade (a gain per grade can be set), $1/\log_2(i + 1)$ |
| nDCG ideal ranking | all judged documents | the same |
| Interpolation | not in the printed block (`interpolated` in `measures.py` follows the textbook) | 9.0.8: $r \times R + 0.9$ truncated; 10.0: $r \times R$ rounded |
| Ranking depth | everything in the run | everything in the run (`-M` limits it, after sorting by score) |
| A document listed twice | counted twice | an error |

## Standard tools: trec_eval, pytrec_eval and ir_measures

Every convention on which implementations differ is a reason to report results from a shared tool, whose conventions other researchers can reproduce exactly by running the same version.

- **trec_eval**, maintained by NIST, is in its README's words "the standard tool used by the TREC community for evaluating an ad hoc retrieval run"; Manning, Raghavan and Schütze (2008, §8.8) describe it as "Chris Buckley's trec_eval program used in the TREC evaluations". It reads qrels and run files and reports dozens of measures, per topic with `-q` or averaged. Version 10.0 added `unj`, the share of unjudged documents at several cutoffs, which its help text calls a "red flag" measure (`m_unjudged.c`), and put it in the `all_trec` set (changelog).
- **pytrec_eval** "exposes the reference implementations of trec_eval within Python as a native extension" (Van Gysel and de Rijke, 2018, abstract). A program passes its rankings and judgments as dictionaries, with no files written and no external program started, which the authors measured as "around one order of magnitude faster than invoking trec_eval as a sub process" (abstract), on synthetic rankings on their own machine (§3). Release 0.5 builds on a trec_eval commit of 26 September 2016, from the 9.0 series, so it follows 9.0's conventions, including the 0.9 rule for interpolation.
- **ir_measures** "provides a common interface to a handful of evaluation tools" rather than its own calculations, and names measures with their parameters in the name, such as `nDCG@20` for a rank cutoff or `AP(rel=2)` for a relevance threshold (MacAvaney, Macdonald, and Ounis, 2022, abstract and §1). Its trec_eval provider uses bindings adapted from pytrec_eval (§3). Named parameters do not remove defaults: in release 0.4.3, `nDCG` has a parameter `dcg`, the "DCG formulation", whose default is `log2` and whose alternative is `exp-log2` (`ir_measures/measures/ndcg.py`), so `nDCG@10` silently takes the default.

Even with a standard tool, a report should state the measure variant and its cutoff, the gain and discount for nDCG, the treatment of unjudged documents, of topics with no relevant documents and of topics missing from the run, the tool and its version, and the version of the qrels. Two papers can both report "nDCG@10" for the same collection and mean different things. The gdeval script that ir_measures also wraps implements "an alternative formulation of nDCG@k that places additional weight on high relevance" (MacAvaney, Macdonald, and Ounis, 2022, §3), while trec_eval's uses the grade itself.

## Putting an offline evaluation together

A complete offline evaluation follows these steps:

1. Run each system on the test topics and write a run file, with strictly decreasing scores within each topic.
2. Compute per-topic measures for each run against the qrels, averaging over every topic in the qrels.
3. Report the means, the cutoffs, the measure variants and the tool's version.
4. Compare systems with a paired [[significance-testing|significance test]] over the per-topic scores.
5. Check how many top-ranked documents were unjudged, for example with trec_eval's `unj` or ir_measures's `Judged@k`.

The per-topic scores from step 2 are the input to the significance tests. That is one reason evaluation code should always produce them, not only the means. [[evaluating-embedding-models|Evaluating Embedding Models]] follows these steps for two embedding models on Cranfield and on this site, reporting recall at a cutoff and nDCG@10 with intervals and paired tests.

## Terms used on this page

- **Qrels file**: the relevance judgments of a test collection, one line per topic and document: topic, iteration, document identifier, grade.
- **Run file**: a system's rankings, one line per retrieved document: topic, `Q0`, document identifier, rank, score, run name.
- **Topic**: a test query with its judgments; trec_eval's sources call it a query.
- **Convention**: a decision that a measure's formula leaves open and an implementation must make, such as the order of tied documents or which topics are averaged.
- **Tie-break**: the rule that orders documents with equal scores.
- **Unjudged document**: a retrieved document with no judgment in the qrels; trec_eval also treats a negative grade as unjudged.
- **Condensed list**: a ranking with its unjudged documents removed, as trec_eval's `-J` computes it.
- **Interpolated precision** at recall level $r$: the highest precision at any recall of at least $r$.
- **GMAP**: the geometric mean of the per-topic average precisions.

## Worked problems

The problems below are the site's own, posed on this page's code and cases. Each answer is produced by running the code, in the reference-pass block of `tools/experiments/eval_measures/worked_examples.py`.

**Problem 1 (what `evaluate` returns at a different cutoff).** The second worked query has three relevant documents, at ranks 2, 5 and 8 of ten results. Give the five values that `evaluate` returns for it with `k=3`, by hand.

*Solution.* P@3 = 0.333, R@3 = 0.333, AP = 0.425, RR = 0.500 and nDCG@3 = 0.296. The top three results hold one relevant document, at rank 2, so `precision_at` returns $1/3$ and `recall_at` returns $1/3$ as well, because the query also has three relevant documents. AP and RR do not depend on $k$: AP is $(1/2 + 2/5 + 3/8)/3 = 0.425$ and RR is $1/2$. For nDCG@3 the gain is the grade, 1 for each relevant document. The DCG of the top three is $1/\log_2 3 = 0.631$. The ideal ranking, built from all the judged documents, has relevant documents at ranks 1, 2 and 3, with DCG $1 + 0.631 + 0.5 = 2.131$. So nDCG@3 $= 0.631/2.131 = 0.296$.

**Problem 2 (the two interpolation rules with four relevant documents).** A query has $R = 4$ relevant documents, retrieved at ranks 1, 4, 5 and 10 of ten results. Compute the interpolated precision at the eleven standard recall levels by the textbook's definition and by the rule of trec_eval 10.0, and the two 11-point means.

*Solution.* The textbook's values have mean 0.655 and trec_eval 10.0's 0.709; they differ at recall 0.3 and 0.8. The four relevant documents give the points (recall, precision) $= (0.25, 1)$, $(0.5, 0.5)$, $(0.75, 0.6)$ and $(1, 0.4)$.

| Recall level | 0.0 | 0.1 | 0.2 | 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 0.9 | 1.0 | Mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Textbook | 1 | 1 | 1 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 | 0.4 | 0.4 | 0.4 | 0.655 |
| trec_eval 10.0 | 1 | 1 | 1 | 1 | 0.6 | 0.6 | 0.6 | 0.6 | 0.6 | 0.4 | 0.4 | 0.709 |

*Textbook.* For a level up to 0.25, every point qualifies and the largest precision is 1. For a level above 0.25 and up to 0.75, the points at recall 0.5, 0.75 and 1 qualify, and the largest precision among them is 0.6. (The point at recall 0.5 has precision 0.5, lower than the one after it; interpolation passes over it.) Above 0.75 only the last point qualifies, with 0.4.

*trec_eval 10.0.* Each level is turned into a count of relevant documents, $\text{level} \times 4$ rounded to the nearest integer: 0, 0, 1, 1, 2, 2, 2, 3, 3, 4, 4 for the eleven levels. The value is the largest precision from that relevant document onward: 1 for counts 0 and 1, 0.6 for counts 2 and 3, and 0.4 for count 4. Level 0.3 becomes $1.2 \to 1$, so trec_eval starts from the first relevant document where the textbook, needing recall of at least 0.3, starts from the second. Level 0.8 becomes $3.2 \to 3$, where the textbook needs all four. As in the section on interpolation, trec_eval's values are never below the textbook's: where the product rounds down, trec_eval asks for less recall than the level, and where it rounds up, it asks for the same number of relevant documents as the textbook does.

*trec_eval 9.0.8.* Adding 0.9 and truncating turns the products 0.4, 0.8, 1.2, 1.6, 2.4, 2.8, 3.2 and 3.6 into the next integer up, and leaves 0, 2 and 4 unchanged, so its counts are the textbook's and its eleven values equal the textbook's row.

**Problem 3 (a zero in the geometric mean).** Three topics have average precisions 0.522, 0.425 and 0. Compute MAP, and GMAP with trec_eval's floor of 0.00001.

*Solution.* MAP is 0.316 and GMAP is 0.013. MAP is $(0.522 + 0.425 + 0)/3 = 0.316$. For GMAP the zero is replaced by 0.00001, and the geometric mean of three values is the cube root of their product: $(0.522 \times 0.425 \times 0.00001)^{1/3} = (2.22 \times 10^{-6})^{1/3} = 0.013$. One failed topic takes a third off MAP and divides GMAP by 36, from the 0.471 of the two successful topics. The result depends on the floor: with a floor of 0.001 instead, the same data give $(2.22 \times 10^{-4})^{1/3} = 0.061$. A GMAP is therefore comparable only with others computed with the same floor.

**Problem 4 (the average over all ways of breaking a tie).** In the tie example of the section on ties, the four documents `10`, `7`, `8` and `9` share a score, and `10` and `7` are relevant. If the tie were broken uniformly at random, find the possible values of AP and its expected value.

*Solution.* AP takes six values between 0.700 and 1.000, and its expected value is 0.841. The tied block occupies ranks 2 to 5, after the relevant document `12` at rank 1, and $R = 3$. Only the two ranks at which the relevant documents of the block fall matter, and there are $\binom{4}{2} = 6$ choices, each arising from 4 of the 24 orderings:

| Ranks of the two relevant documents | AP |
|---|---|
| 2, 3 | $(1 + 1 + 1)/3 = 1.000$ |
| 2, 4 | $(1 + 1 + 3/4)/3 = 0.917$ |
| 2, 5 | $(1 + 1 + 3/5)/3 = 0.867$ |
| 3, 4 | $(1 + 2/3 + 3/4)/3 = 0.806$ |
| 3, 5 | $(1 + 2/3 + 3/5)/3 = 0.756$ |
| 4, 5 | $(1 + 2/4 + 3/5)/3 = 0.700$ |

The six are equally likely, so the expected AP is their mean, $5.044/6 = 0.841$. The rank column's order scores 1.000 and trec_eval's order 0.700, the two extremes; neither is the value a tie-neutral evaluation would report.

## A score is its formula plus its conventions

A retrieval measure is not fully defined by its formula. The 73 printed lines reproduce the hand calculations of precision and recall at $k$, average precision, reciprocal rank and nDCG on the measure articles' worked queries, and the same run can still score 0.474 or 0.316 in MAP depending on which topics are averaged, 0.522 or 0.664 in AP depending on what an unjudged document counts as, and anywhere from 0.700 to 1.000 depending on how four tied documents are ordered. The conventions that discard what the default counts against a system (a topic with no output, a relevant document never retrieved, an unjudged document, part of the ideal ranking) can only raise a score, and tie-breaking moves it either way. A reported number is reproducible when it names its tool, the tool's version and every convention that differs from the tool's defaults; trec_eval's own rules changed between 9.0.8 and 10.0.

Several pages take the subject further. [[significance-testing|Comparing Systems with Significance Tests]] uses the per-topic scores this code returns to decide whether a difference between two systems is larger than chance. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] derives bpref and condensed lists, the measures built for the unjudged documents that the default convention counts as failures. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] derives the two measures in `measures.py` that model when a reader stops, and the residual that bounds what unjudged documents could add. [[evaluating-embedding-models|Evaluating Embedding Models]] applies the whole procedure to two embedding models, with intervals and paired tests.

## References

- MacAvaney, S., Macdonald, C., and Ounis, I. (2022). Streamlining evaluation with ir-measures. In *Proceedings of ECIR 2022*, Lecture Notes in Computer Science 13186, 305–310. Authors' preprint, arXiv:2111.13466v1; section numbers follow it. Software consulted at release 0.4.3 (https://github.com/terrierteam/ir_measures).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §8.4 and §8.8. Cambridge University Press. Quotations and equation numbers checked in the free online edition (2009).
- National Institute of Standards and Technology. trec_eval, versions 9.0.8 (3 September 2020) and 10.0 (18 June 2026), and the tag 10.0-rc4 (2 December 2026): source files `get_qrels.c`, `get_trec_results.c`, `form_res_rels.c`, `trec_eval.c`, `m_iprec_at_recall.c`, `m_map.c`, `m_gm_map.c`, `m_ndcg.c`, `m_unjudged.c`, `README` and `CHANGELOG`. https://github.com/usnistgov/trec_eval
- Van Gysel, C., and de Rijke, M. (2018). Pytrec_eval: An extremely fast Python interface to trec_eval. In *Proceedings of SIGIR 2018*, 873–876. Authors' preprint, arXiv:1805.01597v2; section numbers follow it. Software consulted at release 0.5 (`src/pytrec_eval.cpp`; https://github.com/cvangysel/pytrec_eval).
