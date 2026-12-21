---
title: Precision, Recall, and the F Measure
summary: Precision and recall, the two basic measures of a retrieved set, and the F measure that combines them. The contingency table and why accuracy fails for retrieval; how Kent and colleagues and the Cranfield project arrived at the measures and at the name precision; the trade-off traced down a BM25 ranking of Cranfield query 2; van Rijsbergen's F measure as a weighted harmonic mean, the equivalence of its two forms, its count form, the meaning of its weight, why a harmonic mean, and its contours; macro- and micro-averaging over queries; four misreadings; five worked problems. Running examples: the six Arctic documents and a collection of 10,000 documents with 20 relevant.
tags: information retrieval, evaluation, precision, recall
parent: retrieval-evaluation
---

Precision is the share of a retrieved set that is relevant, and recall the share of the relevant documents that the set contains. Both ignore the documents correctly not retrieved, so accuracy fails for retrieval: in a collection of 10,000 documents with 20 relevant, retrieving nothing scores 0.998. Retrieving more never lowers recall and, in a good system, usually lowers precision; for BM25 on Cranfield query 2, the balanced F measure peaks at 0.303 with 9 documents retrieved. The F measure, van Rijsbergen's weighted harmonic mean of the two, has two forms, proved equal here; its weight β is the ratio of recall to precision at which equal small gains in either raise F equally. Limits: recall needs every relevant document known, and a ranking needs a cutoff.

Two Boolean queries for the same need can fail in opposite ways. A thesis student wants evidence that a changing climate is altering Arctic species, and six short documents stand in for the literature; three of them (B, C and D) serve the need. The query `climate AND arctic AND biodiversity` returns A and B. One of the two is useful, and it finds one of the three useful documents. The query `climate OR arctic OR biodiversity` returns A, B, C, E and F. It finds two of the three useful documents, but three of the five it returns are useless. Neither result is good, and which is worse depends on what the student would rather avoid: reading useless documents, or missing useful ones.

**Precision** is the fraction of retrieved documents that are relevant, and **recall** is the fraction of relevant documents that are retrieved. They count the two failures separately: the AND query has precision $1/2 = 0.50$ and recall $1/3 = 0.33$, the OR query precision $2/5 = 0.40$ and recall $2/3 = 0.67$. Keeping the two numbers apart is what lets an evaluation say which failure a system commits. Combining them into one number, the **F measure**, requires saying how much each failure costs, and the F measure states that cost as a parameter.

This page assumes the six Arctic documents of [[what-is-information-retrieval|What Information Retrieval Is]] and the judgments described in [[test-collections|Test Collections and the Cranfield Paradigm]]. It is the home of precision, recall, the contingency table of a retrieved set, the F and E measures, and macro- and micro-averaging of set measures over queries. Precision and recall are defined for an unordered set of retrieved documents: the output of a [[boolean-model|Boolean]] system, or the top portion of a ranking. The page follows Manning, Raghavan and Schütze (2008, §8.3) and van Rijsbergen (1979, ch. 7). Its numbers are computed by `tools/experiments/eval_measures/worked_examples.py` and `cranfield_measures.py` in the site's repository and rounded to three decimals.

## The contingency table of a retrieved set

The quality of a retrieved set is read from four counts. Suppose a collection holds 10,000 documents, of which 20 are relevant to a query, and a system retrieves 40 documents, 16 of them relevant; call it the 40-document system. Every document in the collection falls into one of four cells, according to whether it was retrieved and whether it is relevant:

| | Relevant | Nonrelevant |
|---|---|---|
| **Retrieved** | true positives (TP) | false positives (FP) |
| **Not retrieved** | false negatives (FN) | true negatives (TN) |

For this system, TP = 16, FP = 24, FN = 4, and TN = 10,000 − 16 − 24 − 4 = 9,956. Filled in, the table reads:

| | Relevant | Nonrelevant | Total |
|---|---|---|---|
| **Retrieved** | 16 | 24 | 40 |
| **Not retrieved** | 4 | 9,956 | 9,960 |
| **Total** | 20 | 9,980 | 10,000 |

**Precision** is the fraction of retrieved documents that are relevant, computed along the top row:

$$P = \frac{TP}{TP + FP} = \frac{16}{40} = 0.4.$$

**Recall** is the fraction of relevant documents that are retrieved, computed down the left column:

$$R = \frac{TP}{TP + FN} = \frac{16}{20} = 0.8.$$

The system found most of what mattered, and more than half of what it returned does not matter. Whether that is a good result depends on what the user does with it.

The two measures share a numerator and differ in the denominator. Precision divides by what the system chose to show; recall divides by what the collection contains. A system controls the first directly, by deciding how much to retrieve. It has no control over the second.

Manning, Raghavan and Schütze (2008, §8.3, eqs. 8.1 and 8.2) also write each measure as a conditional probability:

- precision is $P(\text{relevant} \mid \text{retrieved})$, the chance that a retrieved document is relevant;
- recall is $P(\text{retrieved} \mid \text{relevant})$, the chance that a relevant document is retrieved.

The two conditions run in opposite directions, and so do the users who care about each. Manning, Raghavan and Schütze (2008, §8.3, p. 156) contrast web searchers, who would like every result on the first page to be relevant and have no interest in seeing every relevant document, with professional searchers such as paralegals and intelligence analysts, who want recall as high as possible and will tolerate fairly low precision to get it. [[search-in-professional-domains|Search in Professional Domains]] describes searches of that second kind in law, medicine and patents. Recall at a cutoff also bounds what a later stage can do with a set it receives, such as a re-ranker or a language model that reads the top passages: it can reorder the set but cannot add what the set lacks. [[evaluating-embedding-models|Evaluating Embedding Models]] measures first-stage retrievers this way, and [[multi-stage-ranking|Multi-Stage Ranking]] proves the ceiling that the first stage sets.

Recall has a practical difficulty that precision does not. Precision can be computed by judging the retrieved documents alone. Recall requires knowing every relevant document in the collection, including the ones the system missed and nobody was shown. For a large collection that is rarely known exactly, so test collections estimate it from judged pools ([[relevance-judgments|Relevance Judgments, Pooling, and Agreement]]), and [[search-in-professional-domains|Search in Professional Domains]] reports a legal study in which searchers' belief about how much they had found was far above the recall measured afterwards.

The table has four cells, and precision and recall use three of them. The fourth, the true negatives, is left out, and the measure that includes it shows why.

## Why accuracy fails for retrieval

In classification, the usual measure is **accuracy**, the fraction of all decisions that are correct:

$$\text{accuracy} = \frac{TP + TN}{TP + FP + FN + TN}.$$

For the 40-document system (40 retrieved, 16 of them relevant, from 10,000 documents with 20 relevant), accuracy is $(16 + 9{,}956)/10{,}000 = 0.9972$. That sounds excellent.

**Example (retrieving nothing is more accurate).** A second system that retrieves nothing at all has a higher accuracy than 0.9972. Retrieving nothing produces 20 false negatives and 9,980 true negatives, for an accuracy of $9{,}980/10{,}000 = 0.998$. The useless system beats the useful one.

The mechanism is in the numerator. Of the 9,972 correct decisions that give the useful system its accuracy, 9,956 are true negatives; of the useless system's 9,980, all are. Nearly every document is nonrelevant to any one query (here 9,980 of 10,000), so the true negatives dominate the count, and almost any behavior scores near 1. Manning, Raghavan and Schütze (2008, §8.3, p. 155) put the skew at "normally over 99.9%" of documents in the nonrelevant category, and observe that a system tuned for accuracy "can appear to perform well by simply deeming all documents nonrelevant to all queries". Users, they add (pp. 155–156), always want to see some documents and "can be assumed to have a certain tolerance for seeing some false positives providing that they get some useful information". Precision and recall leave the TN cell out entirely: they count only the documents a user handles (the retrieved ones) and the documents the user needs (the relevant ones). The cell that decides accuracy is the one the user never sees.

The same failure appears wherever one class is rare. Manning, Raghavan and Schütze (2008, §13.6, p. 280) note that a classifier that always says no is 99% accurate for a class with relative frequency 1%, and recommend precision, recall and F1 for small classes. [[binary-classification-metrics|Binary Classification Metrics]] shows how the share of positives changes precision but not the rates read down the columns.

## Recall ratio and relevance ratio: where the measures came from

In the 1950s, retrieval had methods and no agreed way to test them. Cyril Cleverdon later described the period as one of "extravagant claims on one side being countered by absurd arguments on the other side, without any firm data being available to justify either viewpoint" (Cleverdon, 1991, pp. 3–4, quoted by Saracevic, 2008, p. 766). Manning, Raghavan and Schütze (2008, §8.8, p. 173) credit the first use of the two notions to Kent, Berry, Luehrs and Perry (1955), "although the term precision did not appear until later". Saracevic (2008, p. 766) gives Kent and colleagues' names for them as "recall" and "relevance", the second "later, because of confusion, renamed 'precision'".

Saracevic does not say what the confusion was. The Cranfield project, which Cleverdon led, records one, and the renaming that followed; connecting the two accounts is this page's reading. In the first Cranfield test, the main project's results "did no more than record what is now generally known as the Recall Ratio" (Cleverdon and Keen, 1966, p. 31). Its questions were each based on a source document, a method that, in Cleverdon, Mills and Keen's (1966, p. 13) words, gave "simply and economically unequivocal relevance assessments". Recall alone says nothing about the cost of a search. In the later test of the Western Reserve University index, every retrieved document was judged for relevance, so the proportion of retrieved documents that were relevant could be computed too, under the name "relevance ratio". That test produced the project's first performance curve, and it showed "the inverse relationship between recall and precision" (Cleverdon and Keen, 1966, p. 31).

The name "relevance ratio" then caused trouble. A paper by Taube, "The pseudo-mathematics of relevance", which Cleverdon, Mills and Keen (1966, p. 11) describe as "widely quoted as discrediting the results of the Cranfield investigations", objected, as they quote it, that "some way or another a vague or hardly recognisable and admittedly difficult notion [i.e. relevance] has turned out to be precisely measurable" (p. 13). Cleverdon, Mills and Keen (1966, pp. 11–13) answer that the paper confuses two uses of the word: the judgment a person makes that a document answers a question, and the ratio, which "has nothing to do with the determination of relevance, but merely involves a numerical calculation" over documents already judged. "It is not, of course, relevance which is being measured, but the decisions regarding relevance which have already been taken" (p. 13). At a meeting in Washington in 1964, Cleverdon agreed to drop the term. Two alternatives were in use elsewhere with the same meaning, "acceptance rate" and "precision ratio", and "precision ratio" was chosen (p. 11). The distinction survives in the modern measures: precision and recall score a system against judgments, and what the judgments stand for is the subject of [[relevance|Relevance]].

The report on the second Cranfield test settled on three measures: recall ratio, precision ratio and a new **fallout ratio**, the proportion of nonrelevant documents that are retrieved, $FP/(FP + TN)$ (Cleverdon and Keen, 1966, pp. 32 and 36). Van Rijsbergen (1979, ch. 7, "Introduction") quotes a list Cleverdon gave in 1966 of six "main measurable quantities", of which the last two are recall and precision, and calls recall and fallout "a popular alternative" pair. Fallout uses the true negatives, and [[ranked-retrieval-evaluation|Evaluating Ranked Results]] takes it up with ROC curves. The same report states why no single ratio is enough: "High recall can mean very low precision, or vice versa, and the mere statement that the recall ratio is 99% means little, for it might only be achieved by retrieving more than half of the total collection" (Cleverdon and Keen, 1966, p. 36).

## The trade-off, traced down a Cranfield ranking

Precision and recall pull against each other as a system retrieves more.

- **Recall never decreases** as more documents are retrieved: an added document either is relevant, and raises TP, or is not, and leaves it unchanged, while the denominator TP + FN is fixed. Retrieving the entire collection gives recall 1.
- **Precision usually decreases** "in a good system" (Manning, Raghavan and Schütze, 2008, §8.3, p. 156). The reason, in this page's reading, is that a good system retrieves its likeliest documents first, so the documents it adds later are less often relevant. Retrieving everything gives precision equal to the fraction of the collection that is relevant, here $20/10{,}000 = 0.002$.

The condition "in a good system" matters. Precision at full depth is the same for every ordering of the collection, so a ranking that puts its worst documents first starts below that value and ends at it. Reversed, the BM25 ranking of Cranfield query 2 traced below begins with a nonrelevant document, at precision 0, and ends at the full-depth precision of 0.017. Van Rijsbergen (1979, ch. 7, "Averaging techniques") calls it "an experimental fact" that precision-recall graphs averaged over queries, precision plotted against recall, are monotonically decreasing; a single query's precision, against depth or against recall, moves up as well as down, as the ranking below shows. The first Cranfield performance curve's "inverse relationship between recall and precision" (Cleverdon and Keen, 1966, p. 31) was the same trade-off seen in a test.

So a system can raise either measure at the expense of the other, and neither one alone can say whether a system is better. The Arctic queries show the trade on a small scale: loosening AND to OR raised recall from 0.33 to 0.67 and lowered precision from 0.50 to 0.40.

The trade-off is easiest to see by taking a ranking and cutting it at every depth. Query 2 of the Cranfield collection asks *what are the structural and aeroelastic problems associated with flight of high speed aircraft*, and 24 of the collection's 1,400 documents are judged relevant to it. [[okapi-bm25|BM25]] ranks the documents, and each cutoff $k$ defines a retrieved set of the top $k$. The $F_1$ column is the balanced F measure, defined in the next section; it is shown here because it picks one point on the curve.

| Documents retrieved $k$ | Relevant among them | Precision | Recall | $F_1$ |
|---|---|---|---|---|
| 9 | 5 | 0.556 | 0.208 | 0.303 |
| 10 | 5 | 0.500 | 0.208 | 0.294 |
| 50 | 8 | 0.160 | 0.333 | 0.216 |
| 200 | 12 | 0.060 | 0.500 | 0.107 |
| 1,400 | 24 | 0.017 | 1.000 | 0.034 |

{{figure: cranfield-sweep.svg | Precision, recall and F1 for BM25 on Cranfield query 2 as the number of documents retrieved grows from 1 to all 1,400, on a log scale. Notice that precision starts at 1 and falls, while recall climbs in steps, one step per relevant document. F1 peaks at 0.303 with 9 documents retrieved and is lower at every greater depth. Recall reaches 1 only near the end of the ranking, since three relevant documents share no term with the query.}}

The first three results are relevant, so precision starts at 1. Then nonrelevant documents arrive faster than relevant ones and precision falls, with small upticks wherever a relevant document appears. Recall moves only when a relevant document is retrieved, so it is a staircase. Recall reaches 0.5 only when the twelfth relevant document arrives, at rank 173, by which point precision has fallen to 0.069.

The last three relevant documents contain none of the query's terms after stemming. BM25 gives them no score at all, so they are reached only after every scored document (783 of them) has been retrieved; the script appends the unscored documents in document-number order, which puts them at ranks 1,071, 1,154 and 1,162. They are the Cranfield counterparts of the Arctic document D, which shares no word with the student's query. No cutoff gives both high precision and high recall for this query. Choosing a cutoff is choosing a point on the trade-off, and comparing two points needs a single number that says how much of one measure is worth how much of the other.

## The F measure: one number with a stated weight

A composite of precision and recall needs a reason for its form. Van Rijsbergen (1979, ch. 7, "Composite measures") opens his account of the attempts at one with their motive: "Dissatisfaction in the past with methods of measuring effectiveness by a pair of numbers (e.g. precision and recall) which may co-vary in a loosely specified way". He gives the sum $P + R$ as the simplest such measure, in a passage that calls many of them "rather ad hoc". His own measure, E, is argued for rather than proposed ad hoc. Effectiveness is assumed to depend on precision and recall alone and to form an additive conjoint structure, a condition from measurement theory that allows it to be written as a sum of a function of $P$ and a function of $R$ ("Foundation"). He notes that the model "does not lead to a unique measure, but it does show that certain classes of measures can be regarded as being equivalent" ("Foundation"). Two further assumptions constrain the form, and he gives a function that satisfies them ("Explicit measures of effectiveness"). The first is decreasing marginal effectiveness, which he illustrates with a user who will give up one unit of precision for one more unit of recall, but not a second unit of precision for a second unit of recall. The second is a parameter for how much more the user values recall than precision. Manning, Raghavan and Schütze (2008, §8.8, p. 173) summarize the result: the principle of decreasing marginal relevance leads to the harmonic mean, rather than the minimum or the geometric mean, as the way to combine the two. Manning, Raghavan and Schütze (2008, §8.8, p. 173) note that van Rijsbergen introduced the measure as the complement of F, $E = 1 - F$; their §8.3 presents F itself.

### Definition

The harmonic mean of two numbers is the reciprocal of the mean of their reciprocals. A weighted version gives precision weight $\alpha$ and recall weight $1 - \alpha$, with $0 \le \alpha \le 1$:

$$F = \frac{1}{\alpha \dfrac{1}{P} + (1 - \alpha) \dfrac{1}{R}}.$$

One way to read the reciprocals, this page's: $1/P$ and $1/R$ are effort ratios.

- $1/P = (TP + FP)/TP$ is the number of documents retrieved per relevant document retrieved.
- $1/R = (TP + FN)/TP$ is the number of relevant documents in the collection per relevant document found.

Averaging these and inverting gives a measure that falls quickly when either ratio is large, so that whichever of precision and recall is small dominates the result.

It is conventional to express the weighting by a single parameter $\beta$, defined by $\beta^2 = (1 - \alpha)/\alpha$, so that $\alpha = 1/(\beta^2 + 1)$. In terms of $\beta$ the same measure takes the form

$$F_\beta = \frac{(\beta^2 + 1)\, P R}{\beta^2 P + R}, \qquad \beta^2 = \frac{1 - \alpha}{\alpha}.$$

Manning, Raghavan and Schütze (2008, §8.3, eq. 8.5, p. 156) give both forms.

### The two forms of F are equal

**The $\alpha$ form and the $\beta$ form of the F measure are equal** for every $P > 0$, $R > 0$ and $0 < \alpha \le 1$, with $\beta^2 = (1 - \alpha)/\alpha$. Manning, Raghavan and Schütze (2008, Exercise 8.3) pose the derivation. The plan: clear the two fractions in the denominator of the $\alpha$ form, then divide through by $\alpha$ so that the ratio $(1 - \alpha)/\alpha = \beta^2$ appears.

Put the denominator over the common denominator $PR$:

$$\alpha \frac{1}{P} + (1 - \alpha)\frac{1}{R} = \frac{\alpha R + (1 - \alpha) P}{PR}, \qquad \text{so} \qquad F = \frac{PR}{\alpha R + (1 - \alpha) P}.$$

Divide the numerator and the denominator by $\alpha$, and write $\beta^2$ for $(1 - \alpha)/\alpha$:

$$F = \frac{PR/\alpha}{R + \dfrac{1 - \alpha}{\alpha} P} = \frac{PR/\alpha}{\beta^2 P + R}.$$

Finally, $1/\alpha = (\alpha + 1 - \alpha)/\alpha = 1 + \beta^2$, which gives

$$F = \frac{(\beta^2 + 1)\,PR}{\beta^2 P + R} = F_\beta.$$

Every step is reversible, so the two expressions are the same function. At $\alpha = 0$ the $\alpha$ form is simply $R$, and $\beta^2$ is infinite; the $\beta$ form tends to $R$ as $\beta$ grows, so the correspondence holds there as a limit. At $\alpha = 1$, $\beta = 0$ and both forms equal $P$.

The numbers agree. For the 40-document system ($P = 0.4$, $R = 0.8$), $\alpha = 0.2$ gives $\beta = 2$, and the $\alpha$ form is $1/(0.2/0.4 + 0.8/0.8) = 1/1.5 = 0.667$. The $\beta$ form with $\beta = 2$ is $5(0.4)(0.8)/(4(0.4) + 0.8) = 1.6/2.4 = 0.667$. The script confirms the agreement at $\alpha = 0.2$, $0.5$ and $0.8$, and on a grid of 400 pairs $(P, R)$ for four values of $\beta$.

With $\beta = 1$, equivalently $\alpha = 1/2$, the two count equally, giving the **balanced F measure**

$$F_1 = \frac{2 P R}{P + R}.$$

Values of $\beta < 1$ emphasize precision, and $\beta > 1$ emphasize recall; Manning, Raghavan and Schütze (2008, §8.3, p. 156) mention $\beta = 3$ or $\beta = 5$ for a task where recall is to be emphasized. For the 40-document system:

| Measure | Value |
|---|---|
| $F_1$ | $2(0.4)(0.8)/(0.4 + 0.8) = 0.533$ |
| $F_{0.5}$ (precision emphasized) | 0.444 |
| $F_2$ (recall emphasized) | 0.667 |

The system's strength is recall, so it scores higher when recall is emphasized.

**Example (the Arctic queries under two weights).** $F_1$ prefers the OR query, and $F_{0.5}$ prefers the AND query. The AND query has $P = 0.50$, $R = 0.33$; the OR query has $P = 0.40$, $R = 0.67$. The OR query's $F_1$ is $2(0.4)(0.667)/(0.4 + 0.667) = 0.500$, against $2(0.5)(0.333)/(0.5 + 0.333) = 0.400$ for AND: OR gave up a little precision for a large gain in recall. A reader who weights precision more heavily reaches the opposite verdict: under $F_{0.5}$, AND scores 0.455 and OR 0.435. Problem 5 below finds the weight at which the two tie. The ranking of the two results is not a fact about the results alone; it is fixed only once the weight is.

### F in terms of counts

Substituting $P = TP/(TP + FP)$ and $R = TP/(TP + FN)$ gives a form of $F_\beta$ that uses the contingency table directly. The reciprocals are the simplest route, since $1/P = (TP + FP)/TP$ and $1/R = (TP + FN)/TP$ share a denominator. From the $\beta$ form, dividing the numerator and the denominator by $PR$,

$$F_\beta = \frac{\beta^2 + 1}{\beta^2 \dfrac{1}{R} + \dfrac{1}{P}} = \frac{\beta^2 + 1}{\dfrac{\beta^2 (TP + FN) + (TP + FP)}{TP}} = \frac{(1 + \beta^2)\,TP}{(1 + \beta^2)\,TP + \beta^2 FN + FP}.$$

The last step multiplies through by $TP$ and collects the two $TP$ terms. With $\beta = 1$ this is

$$F_1 = \frac{2\,TP}{2\,TP + FP + FN}.$$

The derivation assumes $TP > 0$. When $TP = 0$, precision and recall are both zero (or undefined, if nothing was retrieved or nothing is relevant), the harmonic mean is undefined, and the count form gives the conventional value $F = 0$ as long as its denominator is not zero.

For the 40-document system ($TP = 16$, $FP = 24$, $FN = 4$), $F_1 = 32/(32 + 24 + 4) = 32/60 = 0.533$, and $F_2 = 80/(80 + 16 + 24) = 0.667$. The count form makes two things plain.

- **The true negatives do not appear.** F inherits the indifference to TN that makes precision and recall suitable for retrieval.
- **In the denominator, a missed relevant document weighs $\beta^2$ times a retrieved nonrelevant one.** $F_2$ counts each false negative four times as heavily as a false positive; $F_{0.5}$ counts it a quarter as much. $\beta^2$ prices one kind of error against the other.

### What β means: the ratio at which gains are worth the same

Van Rijsbergen (1979, ch. 7) introduced the measure as an effectiveness measure

$$E = 1 - \frac{1}{\alpha \dfrac{1}{P} + (1 - \alpha) \dfrac{1}{R}} = 1 - F,$$

so that $E$ is 0 for a perfect result and 1 for a useless one, and F is its complement. With equal weights, $E$ has a direct reading in terms of sets, which van Rijsbergen gives ("Explicit measures of effectiveness"). Write $A$ for the set of relevant documents and $B$ for the retrieved set, so that $TP = \lvert A \cap B \rvert$, $TP + FN = \lvert A \rvert$ and $TP + FP = \lvert B \rvert$. The count form of $F_1$ is then $2\lvert A \cap B\rvert/(\lvert A \rvert + \lvert B \rvert)$, and

$$E = 1 - \frac{2\,\lvert A \cap B \rvert}{\lvert A \rvert + \lvert B \rvert} = \frac{\lvert A \rvert + \lvert B \rvert - 2\,\lvert A \cap B \rvert}{\lvert A \rvert + \lvert B \rvert} = \frac{\lvert A \,\triangle\, B \rvert}{\lvert A \rvert + \lvert B \rvert},$$

where $A \triangle B$ is the symmetric difference: the documents in exactly one of the two sets, which are the false negatives and the false positives. The last equality holds because $\lvert A \rvert + \lvert B \rvert$ counts each document of the intersection twice. So $E$ with equal weights is the number of errors of both kinds, divided by the combined size of the two sets. For the 40-document system, $E = (4 + 24)/(20 + 40) = 0.467 = 1 - 0.533$.

Van Rijsbergen wanted $\beta$ to describe "a user who attaches ß times as much importance to recall as precision" ("Explicit measures of effectiveness"), and made that precise through the point at which the user is indifferent between a gain in one and an equal gain in the other. The plan of the argument: we ask where a small gain in precision is worth exactly as much to $F_\beta$ as an equal gain in recall, and find that it happens where recall is $\beta$ times precision.

**The formal version.** Write $F_\beta = N/D$ with $N = (1 + \beta^2) P R$ and $D = \beta^2 P + R$, and apply the quotient rule to each argument in turn. With respect to $P$, $\partial N/\partial P = (1 + \beta^2) R$ and $\partial D/\partial P = \beta^2$, so

$$\frac{\partial F_\beta}{\partial P} = \frac{(1 + \beta^2) R\,(\beta^2 P + R) - (1 + \beta^2) P R\, \beta^2}{(\beta^2 P + R)^2} = \frac{(1 + \beta^2) R^2}{(\beta^2 P + R)^2},$$

because the two terms in $\beta^2 P R$ cancel. With respect to $R$, $\partial N/\partial R = (1 + \beta^2) P$ and $\partial D/\partial R = 1$, so

$$\frac{\partial F_\beta}{\partial R} = \frac{(1 + \beta^2) P\,(\beta^2 P + R) - (1 + \beta^2) P R}{(\beta^2 P + R)^2} = \frac{(1 + \beta^2) \beta^2 P^2}{(\beta^2 P + R)^2},$$

because the two terms in $PR$ cancel.

The two are equal exactly when $R^2 = \beta^2 P^2$, that is, when $R/P = \beta$. On that line, a small gain in precision is worth the same as an equal gain in recall. Below it, where recall is less than $\beta$ times precision, improving recall raises $F_\beta$ more. Above it, improving precision does. So $\beta$ is the ratio of recall to precision at which the user is indifferent between improving one or the other.

The derivation is this page's, and the script checks it numerically: at $P = 0.3$ the two derivatives agree at $R = 0.15$, $0.3$ and $0.6$ for $\beta = 0.5$, $1$ and $2$. Van Rijsbergen (1979, ch. 7, Definition 6) defines the user's relative importance as the ratio at which the two partial derivatives of $E$ are equal. The online text of his chapter, however, writes that ratio as $P/R$, and states that the derivatives are equal "when P/R = ß". Differentiating his E, whose partial derivatives are the negatives of F's, with $\alpha = 1/(\beta^2 + 1)$ as he sets it, gives equal derivatives at $R/P = \beta$, the condition derived above. For his own definitions $R/P = \beta$ is correct, and the online text's $P/R$ is a slip in that text or a different reading of $\beta$; the print edition was not checked.

### Why a harmonic mean, and not an arithmetic one

A plain average of precision and recall would be easy to game. Retrieving every document gives $P = 0.002$ and $R = 1$, whose arithmetic mean is 0.501. That is almost as good as a system with precision and recall both at 0.5, while being useless. Manning, Raghavan and Schütze (2008, §8.3, pp. 156–157) make the same argument: returning everything always gives 100% recall and so a 50% arithmetic mean, and if one document in 10,000 is relevant, the harmonic mean of that strategy is 0.02%.

The harmonic mean is pulled toward the smaller of the two values: for the retrieve-everything system, $F_1 = 0.004$. A high harmonic mean requires both precision and recall to be reasonably high, which is what makes a retrieved set useful. Manning, Raghavan and Schütze (2008, §8.3, p. 157 and Figure 8.1) note that the harmonic mean is always at most the arithmetic and the geometric means, and that when the two values differ greatly it is closer to their minimum than to their arithmetic mean. The full ordering, harmonic at most geometric at most arithmetic with equality only when $P = R$, is proved next.

**Proof of the ordering.** Let $P$ and $R$ be positive. A square is never negative, so $(\sqrt{P} - \sqrt{R})^2 \ge 0$. Expanding, $P + R - 2\sqrt{PR} \ge 0$, that is,

$$\sqrt{PR} \le \frac{P + R}{2}:$$

the geometric mean is at most the arithmetic mean, with equality exactly when $\sqrt{P} = \sqrt{R}$, that is, when $P = R$. For the harmonic mean, note that

$$\frac{2PR}{P + R} = \frac{(\sqrt{PR})^2}{(P + R)/2},$$

the square of the geometric mean divided by the arithmetic mean. The geometric mean divided by something at least as large as itself is at most 1, so the harmonic mean is the geometric mean times a factor $\sqrt{PR}/((P + R)/2) \le 1$. Hence it is at most the geometric mean, again with equality exactly when $P = R$. The identity also says that the geometric mean of $P$ and $R$ is the geometric mean of their arithmetic and harmonic means: in the first row of the table below, $0.566^2 = 0.320 = 0.600 \times 0.533$.

The three means for a few systems show the pattern:

| System | $P$ | $R$ | Arithmetic | Geometric | Harmonic ($F_1$) |
|---|---|---|---|---|---|
| The 40-document system | 0.400 | 0.800 | 0.600 | 0.566 | 0.533 |
| Balanced | 0.500 | 0.500 | 0.500 | 0.500 | 0.500 |
| Retrieve everything | 0.002 | 1.000 | 0.501 | 0.045 | 0.004 |
| One result, relevant, of 20 | 1.000 | 0.050 | 0.525 | 0.224 | 0.095 |
| Lopsided | 0.900 | 0.100 | 0.500 | 0.300 | 0.180 |

When $P$ and $R$ are close, the three means barely differ. When they are far apart, the arithmetic mean stays near the average of the two, while the harmonic mean stays near the smaller. The fourth row is the precision-side counterpart of retrieving everything. A system that returns a single relevant document has perfect precision, and it scores better than the balanced system on the arithmetic mean.

### The contours of the means over the precision-recall square

The difference between the means is clearest as geometry. Every system is a point in the square of possible precision and recall values, and a measure assigns a value to each point. Its **contours**, the curves along which the measure is constant, show which systems it treats as equivalent.

{{figure: mean-contours.svg | Contours of the arithmetic mean (left) and of F1 (right) over the square of precision and recall. Notice that the arithmetic mean's contours are straight diagonal lines, so retrieving everything (top left corner) sits on the 0.5 contour alongside balanced systems. F1's contours are hyperbolas that hug the axes: near either edge F1 is close to zero whatever the other value, and the retrieve-everything system scores 0.004.}}

The arithmetic mean's contours are straight lines of slope −1: a unit of precision can always be traded for a unit of recall, wherever the system is. The $F_1$ contours bend. To find their shape, solve $F_1 = c$ for recall. From $2PR/(P + R) = c$, multiplying out gives $2PR = cP + cR$, so $R\,(2P - c) = cP$ and

$$R = \frac{cP}{2P - c} \qquad (P > c/2).$$

This is a hyperbola. As $P$ falls toward $c/2$ the denominator goes to zero and $R$ grows without bound, so $P = c/2$ is an asymptote. As $P$ grows, $R = c/(2 - c/P)$ tends to $c/2$, the other asymptote. At $P = 1$ the formula gives $R = c/(2 - c)$, and by symmetry $P = c/(2 - c)$ at $R = 1$. To reach $F_1 = 0.5$, a system needs recall of at least $0.5/1.5 = 1/3$ even with perfect precision, and precision of at least 1/3 even with perfect recall. No amount of one compensates for too little of the other. Along the diagonal $P = R$, every mean equals the common value, which is why the contours of all three cross the diagonal at the same places.

The bend is van Rijsbergen's assumption of decreasing marginal effectiveness made visible. He notes that the assumption makes the curves of equal effectiveness "convex towards the origin" (1979, ch. 7, "Explicit measures of effectiveness"), and the $F_1$ hyperbolas are. The straight contours of the arithmetic mean are the case the assumption excludes, since on them the rate of exchange between precision and recall never changes; that reading of the arithmetic mean is this page's.

Weighting moves the asymptotes. The same steps applied to $F_\beta = c$ give $(1 + \beta^2) P R = c\beta^2 P + cR$, so $R\,((1 + \beta^2) P - c) = c \beta^2 P$ and

$$R = \frac{c\beta^2 P}{(1 + \beta^2) P - c},$$

a hyperbola with asymptotes $P = c/(1 + \beta^2)$, where the denominator vanishes, and $R = c\beta^2/(1 + \beta^2)$, the limit for large $P$. For $F_2 = 0.5$ these are $P = 0.5/5 = 0.1$ and $R = 0.5 \times 4/5 = 0.4$. Inside the square, the contour runs from $P = 1/6$ at perfect recall (set $R = 1$: $5P = 2P + 0.5$) to $R = 2/4.5 = 4/9 \approx 0.444$ at perfect precision (set $P = 1$). So a system can reach $F_2 = 0.5$ with poor precision, but not with poor recall. For $F_{0.5} = 0.5$ the roles swap.

Each contour bends most sharply at its vertex, which lies exactly on the line $R = \beta P$ where the two derivatives are equal. To see it, write the contour as $(P - a)(R - b) = ab$ with $a = c/(1 + \beta^2)$ and $b = c\beta^2/(1 + \beta^2)$. (Expanding the product gives $PR = bP + aR$, which is the equation $(1 + \beta^2) PR = c\beta^2 P + cR$ divided by $1 + \beta^2$.) The asymptotes cross at $(a, b)$, and the vertex is the point of the curve nearest that crossing. With $u = P - a$ and $v = R - b$, the curve is $uv = ab$, and the squared distance is $u^2 + v^2 = (u - v)^2 + 2uv = (u - v)^2 + 2ab$, which is smallest when $u = v = \sqrt{ab}$. So the vertex is at $P = a + \sqrt{ab}$, $R = b + \sqrt{ab}$. Its ratio is

$$\frac{R}{P} = \frac{b + \sqrt{ab}}{a + \sqrt{ab}} = \frac{\sqrt{b}\,(\sqrt{b} + \sqrt{a})}{\sqrt{a}\,(\sqrt{a} + \sqrt{b})} = \sqrt{\frac{b}{a}} = \beta.$$

{{figure: f-beta-contours.svg | Contours of F0.5 (left) and F2 (right). The dashed line R = βP marks where gains in precision and recall are worth the same. Notice that with β = 0.5 the contours are nearly vertical over most of the square, so precision decides the score, and with β = 2 they are nearly horizontal, so recall decides. The example system at precision 0.4 and recall 0.8 scores 0.444 and 0.667.}}

## Averaging precision, recall and F over queries

Precision, recall and F are computed for one query, and a test collection has many. There are two ways to combine them.

- A **macro-average** computes the measure for each query and takes the mean, so every query counts equally.
- A **micro-average** pools the contingency tables of all queries into one and computes the measure from the totals. Every document decision counts equally, and queries with many relevant documents dominate.

The distinction is old in retrieval. Van Rijsbergen (1979, ch. 7, "Averaging techniques") describes micro-evaluation, which sums the relevant documents retrieved, the relevant documents and the documents retrieved over all requests before dividing, and was adopted when retrieval was done by co-ordination level (the number of terms a query has in common with a document), and macro-evaluation, which averages each query's precision at standard recall values. Manning, Raghavan and Schütze (2008, §13.6, pp. 280–281) describe the same pair for text classification, where macro-averaging gives equal weight to each class and micro-averaging to each document decision, and [[classification-evaluation|Evaluating Classifiers]] works it for classifiers.

Suppose a second query retrieves 10 documents, 1 of them relevant, out of 2 relevant documents in the collection. The micro-average of the two queries resembles the first, larger one:

| | TP | FP | FN | $P$ | $R$ | $F_1$ |
|---|---|---|---|---|---|---|
| Query A (the 40-document system) | 16 | 24 | 4 | 0.400 | 0.800 | 0.533 |
| Query B | 1 | 9 | 1 | 0.100 | 0.500 | 0.167 |
| Macro-average (mean of rows) | | | | 0.250 | 0.650 | 0.350 |
| Micro-average (pooled counts) | 17 | 33 | 5 | 0.340 | 0.773 | 0.472 |

The micro-average is close to query A's values, because A contributes 16 of the 17 true positives. A third number is sometimes reported: $F_1$ computed from the macro-averaged precision and recall. It is $2(0.25)(0.65)/(0.25 + 0.65) = 0.361$, which is neither the mean $F_1$ (0.350) nor the micro $F_1$ (0.472).

The summary measures of ranked retrieval take the macro side. Manning, Raghavan and Schütze (2008, §8.4, p. 161) note that [[mean-average-precision|mean average precision]] weights "each information need equally in the final reported number, even if many documents are relevant to some queries whereas very few are relevant to other queries". The choice between the averages is a choice of what counts equally, a query or a document, and a reported F should say which it is.

## Four misreadings of precision, recall and F

**Example (precision and recall as two views of the same thing).** They are not interchangeable. Precision can be measured from the retrieved documents alone. Recall depends on documents nobody may have looked at, and it is only an estimate when the judgments are incomplete. Cranfield's judgments cover every pair of query and document (Manning, Raghavan and Schütze, 2008, §8.2, p. 153), which is why recall on query 2 can be computed at every depth; [[test-collections|Test Collections and the Cranfield Paradigm]] shows that even that screening missed relevant documents, and a large collection is never judged so fully.

**Example (the F of the averages taken for the average of the Fs).** $F_1$ of the mean precision and mean recall differs from the mean $F_1$. For the two queries of the averaging example (A with TP 16, FP 24, FN 4; B with TP 1, FP 9, FN 1), the first is 0.361 and the second 0.350, and the micro $F_1$ is 0.472.

**Example (a higher F under another weight taken for an improvement).** $F_1 = 0.533$ and $F_2 = 0.667$ describe the same 40-document system ($P = 0.4$, $R = 0.8$). Values of F with different $\beta$ are on different scales of worth and are not compared with each other.

**Example (F applied to a ranking without its cutoff).** F needs a set, so applying it to a ranking needs a cutoff, and the cutoff changes the verdict: on Cranfield query 2, $F_1$ is 0.303 at 9 documents and 0.107 at 200. The measures in [[ranked-retrieval-evaluation|Evaluating Ranked Results]] look at every cutoff at once.

## Terms used on this page

- **True positive, false positive, false negative, true negative** (TP, FP, FN, TN): a document retrieved and relevant, retrieved and nonrelevant, relevant and not retrieved, and nonrelevant and not retrieved.
- **Precision**: $TP/(TP + FP)$, the share of retrieved documents that are relevant. Called "relevance ratio" in the early Cranfield reports and "precision ratio" from 1964.
- **Recall**: $TP/(TP + FN)$, the share of relevant documents that are retrieved ("recall ratio").
- **Fallout**: $FP/(FP + TN)$, the share of nonrelevant documents that are retrieved.
- **Accuracy**: $(TP + TN)$ divided by the size of the collection, the share of all decisions that are correct.
- **F measure** ($F_\beta$): the weighted harmonic mean of precision and recall; $F_1$ is the balanced form. **E measure**: van Rijsbergen's $E = 1 - F$.
- **$\beta$**: the weight of F; the ratio of recall to precision at which equal small gains in either raise $F_\beta$ equally. $\alpha = 1/(\beta^2 + 1)$ is the same weight on precision in the harmonic-mean form.
- **Macro-average** and **micro-average**: the mean of a measure over queries, and the measure computed from contingency tables pooled over queries.

## Worked problems

Problems 1 to 3 are adapted from exercises of Manning, Raghavan and Schütze (2008), with new numbers where the exercise has numbers; Exercise 8.3, the equivalence of the two forms of F, is proved in full in the section on the two forms above. Problems 4 and 5 are posed on this page's own examples. The numbers are recomputed in `tools/experiments/eval_measures/worked_examples.py`.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 8.1).** A system returns 6 relevant documents and 14 nonrelevant documents. The collection holds 15 relevant documents in all. Find the precision and the recall of the search.

*Solution.* Precision is $6/20 = 0.300$ and recall is $6/15 = 0.400$. The system retrieved $6 + 14 = 20$ documents, so $TP = 6$ and $FP = 14$, and precision is $TP/(TP + FP) = 6/20$. Of the 15 relevant documents it found 6, so $FN = 9$ and recall is $TP/(TP + FN) = 6/15$. The size of the collection is not given and is not needed, because neither measure uses the true negatives. For completeness, $F_1 = 2\,TP/(2\,TP + FP + FN) = 12/35 = 0.343$.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 8.2).** $F_1$ is the harmonic mean of precision and recall. State the advantage of the harmonic mean over the arithmetic mean.

*Solution.* The harmonic mean cannot be made large by making one of the two measures large at the expense of the other, and the arithmetic mean can. A system can always reach recall 1 by retrieving the whole collection. Its precision is then the share of the collection that is relevant, 0.002 in this page's collection of 10,000 documents, and its arithmetic mean is $(0.002 + 1)/2 = 0.501$, the score of a system with precision and recall both at one half. Its harmonic mean is $2(0.002)(1)/(1.002) = 0.004$. In general the harmonic mean is at most twice the smaller of the two values, since $2PR/(P + R) \le 2PR/R = 2P$ and likewise $\le 2R$, while the arithmetic mean is at least half the larger. The inequality proved above places the harmonic mean below the geometric and the arithmetic means whenever $P \ne R$, so it is the most severe of the three on an unbalanced result.

**Problem 3 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 8.7).** The Dice coefficient of two sets is $\text{Dice}(X, Y) = 2\lvert X \cap Y \rvert / (\lvert X \rvert + \lvert Y \rvert)$. Show that $F_1$ equals the Dice coefficient of the retrieved set and the relevant set.

*Solution.* Let $X$ be the retrieved set and $Y$ the relevant set. The documents in both are the true positives, so $\lvert X \cap Y \rvert = TP$. The retrieved set consists of the true and the false positives, so $\lvert X \rvert = TP + FP$, and the relevant set of the true positives and the false negatives, so $\lvert Y \rvert = TP + FN$. Therefore

$$\text{Dice}(X, Y) = \frac{2\,TP}{(TP + FP) + (TP + FN)} = \frac{2\,TP}{2\,TP + FP + FN} = F_1,$$

by the count form derived above. For the 40-document system, $2 \times 16/(40 + 20) = 32/60 = 0.533$. The complement, $1 - \text{Dice}$, is van Rijsbergen's $E$ with equal weights, the normalized symmetric difference. Balanced F is thus a set-overlap measure, the same one used to compare any two sets.

**Problem 4 (the Cranfield sweep, in counts).** In the table for Cranfield query 2, the top 9 results hold 5 of the 24 relevant documents. Compute $F_1$ from the contingency table without computing precision or recall, explain why $F_1$ falls at $k = 10$, and show that the cutoff with the highest $F_1$ always ends on a relevant document.

*Solution.* $F_1 = 10/33 = 0.303$ at $k = 9$, and $10/34 = 0.294$ at $k = 10$. At $k = 9$ the counts are $TP = 5$, $FP = 9 - 5 = 4$ and $FN = 24 - 5 = 19$, so $F_1 = 2 \times 5/(2 \times 5 + 4 + 19) = 10/33$. The tenth result is not relevant. It leaves $TP$ and $FN$ unchanged and raises $FP$ to 5, so the denominator grows by one and $F_1 = 10/34$.

In general, with $h$ relevant documents in the top $k$ and $R$ relevant in all, $2\,TP + FP + FN = 2h + (k - h) + (R - h) = k + R$, so $F_1 = 2h/(k + R)$. A nonrelevant document raises $k$ and leaves $h$ alone, so it lowers $F_1$ once any relevant document has been retrieved (before that, $F_1$ stays 0). A relevant one turns $2h/(k + R)$ into $(2h + 2)/(k + R + 1)$, which is larger because $(2h + 2)(k + R) > 2h(k + R + 1)$ reduces to $k + R > h$, true since $h \le k$. So $F_1$ rises at every relevant document and, after the first, falls at every nonrelevant one, and its maximum over cutoffs comes at a rank holding a relevant document. On query 2 that rank is 9, and `eval_measures/cranfield_measures.py` checks that $F_1$ is lower at every later depth of the 1,400.

**Problem 5 (the weight at which the two Arctic queries tie).** The AND query has $TP = 1$, $FP = 1$, $FN = 2$ and the OR query has $TP = 2$, $FP = 3$, $FN = 1$. Find every $\beta$ for which $F_\beta$ scores them equally, and say which query each other $\beta$ prefers.

*Solution.* They tie at $\beta = 1/\sqrt{3} = 0.577$ only; a smaller $\beta$ prefers AND and a larger one prefers OR. Write $b = \beta^2$. The count form gives

$$F_\beta(\text{AND}) = \frac{(1 + b)}{(1 + b) + 2b + 1} = \frac{1 + b}{2 + 3b}, \qquad F_\beta(\text{OR}) = \frac{2(1 + b)}{2(1 + b) + b + 3} = \frac{2(1 + b)}{5 + 3b}.$$

Since $1 + b > 0$, the two are equal exactly when $1/(2 + 3b) = 2/(5 + 3b)$, that is, $5 + 3b = 4 + 6b$, so $b = 1/3$. At that weight both equal $(4/3)/3 = 4/9 = 0.444$. AND scores higher exactly when $5 + 3b > 4 + 6b$, that is, when $b < 1/3$. This agrees with the values in the example of the two weights above: at $\beta = 0.5$ ($b = 0.25$) AND leads, 0.455 to 0.435, and at $\beta = 1$ OR leads, 0.500 to 0.400. Only a weighting with $\beta$ below 0.577, one that counts a missed document at less than a third of a wasted one, prefers the AND result.

## What a set measure chooses to count

A measure of retrieval quality is a decision about which errors count and how much. Precision and recall count the two errors a user meets, a document shown that does not help and a document needed that was not shown, and they leave out the true negatives that make accuracy look excellent for a system that retrieves nothing. Neither alone ranks systems, because each can be bought with the other. The F measure turns the pair into one number only by pricing one error against the other: $\beta^2$ is the weight of a miss against a false alarm, and $\beta$ the ratio of recall to precision at which gains in either are worth the same. Even the average over queries is a choice, of whether each query or each document counts equally. The Arctic queries show the point in small: which result is better is settled only once the weight is.

The pages that follow take the measures from sets to rankings. [[ranked-retrieval-evaluation|Evaluating Ranked Results]] computes precision and recall at every cutoff of a ranking and summarizes the curve they trace. [[mean-average-precision|Mean Average Precision]] reduces a whole ranking to one number, averaged over queries with each query counting equally. [[user-models-for-retrieval-metrics|User Models Behind Retrieval Metrics: RBP and ERR]] derives measures from stated models of how a user reads, which is, in this page's reading, the move van Rijsbergen made for F: deriving a measure from a stated model of the user. [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] takes up the judgments that recall depends on: how they are collected for part of a collection, and how much assessors disagree.

## References

- Cleverdon, C. W. (1991). The significance of the Cranfield tests on index languages. In *Proceedings of the 14th Annual International ACM SIGIR Conference*. Cited from Saracevic (2008), whose reference list gives pages 1–3 while its quotation cites pp. 3–4; the page range was not checked.
- Cleverdon, C. W., and Keen, M. (1966). *Factors Determining the Performance of Indexing Systems*, Volume 2: *Test Results*. Aslib Cranfield Research Project, Cranfield. Text as digitized by the NIST information retrieval library.
- Cleverdon, C. W., Mills, J., and Keen, M. (1966). *Factors Determining the Performance of Indexing Systems*, Volume 1: *Design*, Part 1: *Text*. Aslib Cranfield Research Project, Cranfield. Text as digitized by the NIST information retrieval library.
- Kent, A., Berry, M. M., Luehrs, F. U., and Perry, J. W. (1955). Machine literature searching VIII. Operational criteria for designing information retrieval systems. *American Documentation*, 6(2), 93–101. Cited from Manning, Raghavan, and Schütze (2008) and Saracevic (2008).
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, sections 8.2, 8.3, 8.4, 8.8 and 13.6. Cambridge University Press. Page, equation and exercise numbers follow the online edition (2009).
- Saracevic, T. (2008). Effects of inconsistent relevance judgments on information retrieval test results: A historical perspective. *Library Trends*, 56(4), 763–783.
- Taube, M. (1964). The pseudo-mathematics of relevance. Written March 1964; publication details not checked. Cited from Cleverdon, Mills, and Keen (1966, p. 11, their ref. 13).
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition, chapter 7. Butterworths. Section names and quotations follow the edition the author published online.
