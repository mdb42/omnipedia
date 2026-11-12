---
title: Optimizing Boolean Queries
summary: Choosing the order in which to evaluate a Boolean query. Processing terms by increasing document frequency, estimating the size of OR clauses, where to apply NOT, rewriting queries with Boolean identities, why ordering matters most when combined with search-based intersection, general cost bounds, and the plans measured on random postings with every intermediate result size.
tags: information retrieval, Boolean retrieval, query processing, optimization
topic: boolean-retrieval
---

[[skip-pointers|Skip pointers]] and search-based intersection make one intersection cheap when one list is short. A query of three terms joined by AND takes two intersections, in any of three orders. Suppose the terms have document frequencies of 1,000, 100,000, and 500,000. Intersecting the two common terms first means merging lists of 100,000 and 500,000 postings, only to throw almost all of the result away when it meets the rare term. Starting with the rare term keeps every intermediate result at no more than 1,000 documents. Which order should a system choose, and how can it know before reading any postings?

**Query optimization** chooses an evaluation order that produces the same answer with less work. The ideas are those of database query optimization, applied to postings lists: use statistics about the data to estimate the size of intermediate results, and keep them small. This article follows Manning, Raghavan, and Schütze (2008, §1.3), with extensions.

First we derive the rarest-first rule for conjunctions and measure every plan for the three-term query. Then we estimate the sizes of OR clauses and check the estimate on a real collection. Finally we decide where NOT belongs, and which rewrites help further.

## Conjunctions: rarest first

For a query of terms joined only by AND, the rule is simple:

1. Look up each term's **document frequency**, $\mathit{df}$, stored in the dictionary. It is the length of the term's postings list.
2. Sort the terms by increasing $\mathit{df}$.
3. Intersect the two shortest lists, then intersect the result with each remaining list in order.

Here is the idea in one sentence: an intersection is never longer than its shorter input, so starting with the rarest term bounds every intermediate result by that term's document frequency. Each later step then intersects a short list with a long one, which is exactly the case where [[skip-pointers|skip pointers]] and search-based intersection save the most. Storing document frequency in the dictionary, next to the pointer to each postings list, is what makes the plan cheap to compute before any postings are read.

How much does the order matter? It can be bounded for the frequencies above, $\mathit{df}_a = 1{,}000$, $\mathit{df}_b = 100{,}000$, and $\mathit{df}_c = 500{,}000$:

| Plan | Linear merge, upper bound on comparisons | With binary search, approximately |
|---|---|---|
| $(b \cap c) \cap a$ | $(100{,}000 + 500{,}000) + (100{,}000 + 1{,}000) = 701{,}000$ | $100{,}000 \log_2 500{,}000 + 1{,}000 \log_2 100{,}000 \approx 1{,}910{,}000$ |
| $(a \cap b) \cap c$ | $(1{,}000 + 100{,}000) + (1{,}000 + 500{,}000) = 602{,}000$ | $1{,}000 \log_2 100{,}000 + 1{,}000 \log_2 500{,}000 \approx 35{,}500$ |

With a plain [[postings-intersection|linear merge]], the order changes the worst case only modestly, because every long list is scanned to the end in either plan. The large gain comes from combining the order with intersection by search. Once the intermediate result is small, each of its few documents can be looked up in the long list in logarithmic time. With search, the two orders differ by a factor of about fifty. Ordering and search-based intersection work together, and neither achieves much without the other.

### The bounds in general

Does the same hold for more than three terms? The same reasoning gives bounds for any conjunction. Sort the $t$ terms so that $f_1 \le f_2 \le \dots \le f_t$, where $f_i$ is the document frequency of the $i$-th, and write $r_i$ for the size of the intermediate result after the first $i$ terms have been intersected. Every $r_i \le f_1$, since an intersection is no longer than its shorter input. Step $i$ intersects a result of size $r_{i-1}$ with a list of size $f_i$, so

$$\text{merge cost} \le \sum_{i=2}^{t} (r_{i-1} + f_i) \le (t - 1)\, f_1 + \sum_{i=2}^{t} f_i,$$

$$\text{search cost} \approx \sum_{i=2}^{t} r_{i-1} \log_2 f_i \le f_1 \sum_{i=2}^{t} \log_2 f_i.$$

The merge bound is dominated by the sum of all the list lengths. No order can avoid that, since each list is read to the end. The search bound is proportional to the shortest list, $f_1$, and only logarithmic in the others, so it is the search bound that the choice of first term controls.

A third saving applies to both. If any intermediate result is empty, evaluation stops, because nothing can survive later intersections. Manning, Raghavan, and Schütze's algorithm (2008, Figure 1.7) stops in this way, and starting with the rarest terms makes an early empty result more likely.

### Measured on random postings

The bounds assume the worst intermediate sizes. How large are the intermediate results really? That depends on how the terms co-occur. If terms occur independently, a document contains both $a$ and $b$ with probability $(\mathit{df}_a / N)(\mathit{df}_b / N)$. The expected size of their intersection in a collection of $N$ documents is then

$$|a \cap b| \approx \frac{\mathit{df}_a \, \mathit{df}_b}{N}.$$

With $N = 1{,}000{,}000$ and the frequencies above, that gives $|a \cap b| \approx 100$, $|a \cap c| \approx 500$, $|b \cap c| \approx 50{,}000$, and $|a \cap b \cap c| \approx 50$.

To check the plans against these sizes, each term's documents were drawn at random from a million. Each plan was run with the merge, binary search, and galloping search of [[postings-intersection|intersecting postings lists]], counting docID comparisons. In each step, the shorter of the two inputs is searched for in the longer. The table gives medians over 30 seeded runs; the interquartile ranges of the costs are within 2 percent of the medians.

**Check your understanding.** Before reading the table, predict: which plan costs least with the merge, and which with binary search?

With the merge, no plan wins by much: all three read every list to the end, at about 600,000 comparisons. With binary search, the rarest-first plan $(a \cap b) \cap c$ wins, at about a hundredth of the cost of the plan that starts with the two common terms.

| Plan | First result (median) | Final result (median) | Merge | Binary search | Galloping |
|---|---|---|---|---|---|
| $(a \cap b) \cap c$ | 104 | 51 | 598,260 | 17,082 | 15,117 |
| $(a \cap c) \cap b$ | 498 | 51 | 600,315 | 25,182 | 24,576 |
| $(b \cap c) \cap a$ | 49,972 | 51 | 600,906 | 1,784,374 | 464,593 |

Four things stand out:

- The merge costs about 600,000 comparisons whatever the order, as the bound predicts.
- The rarest-first plan, $(a \cap b) \cap c$, is the cheapest with search. The plan that starts with the two common terms costs about a hundred times as much with binary search.
- The rarest-first plan with binary search costs about half its bound of 35,500, because the intermediate result is about 100 documents, not the 1,000 the bound allows.
- Galloping softens the penalty of a bad plan. It cuts the cost of $(b \cap c)$ by a factor of almost four over binary search. Intersecting 100,000 entries with 500,000 is a case of similar lengths, where galloping behaves like a merge.

The script is `tools/experiments/boolean/query_optimization.py`.

Real terms are not independent. *San* and *Francisco* co-occur far more often than their frequencies predict, and two words from unrelated fields far less. The rarest-first rule does not depend on the estimate, since it uses only the guaranteed bound $r_i \le f_1$. That is one reason it is the standard heuristic.

## Mixed queries: estimating OR clauses

Many queries are not pure conjunctions. Queries in [[boolean-model|conjunctive normal form]], an AND of OR clauses, are common in practice. Their clauses must be ordered too, but the size of an OR clause's result is not stored anywhere. It must be estimated.

The size of `A OR B` lies between two extremes. It is $\max(\mathit{df}_A, \mathit{df}_B)$ if one term's documents include all of the other's, and $\mathit{df}_A + \mathit{df}_B$ if the two never co-occur. The usual estimate is the sum, a conservative upper bound (Manning, Raghavan, and Schütze, 2008, §1.3). If the collection size $N$ is known and the terms are assumed independent, inclusion and exclusion give a closer estimate:

$$|A \cup B| \approx \mathit{df}_A + \mathit{df}_B - \frac{\mathit{df}_A \, \mathit{df}_B}{N}.$$

The last term subtracts the documents expected to contain both. For rare terms the correction is negligible, and the sum serves as well.

How good are these estimates on real text? The Cranfield collection (Cleverdon, 1967) has 1,400 abstracts of aerodynamics papers. Tokenized without stemming, as in [[phrase-queries|phrase and proximity queries]], it keeps singular and plural apart, so a searcher would join them with OR. Take the query

```text
(wing OR wings) AND (swept OR sweep) AND (supersonic OR hypersonic)
```

The two estimates and the true clause sizes are:

| Clause | Document frequencies | Sum | Independence | Actual |
|---|---|---|---|---|
| swept OR sweep | 33 and 20 | 53 | 53 | 43 |
| wing OR wings | 181 and 124 | 305 | 289 | 224 |
| supersonic OR hypersonic | 267 and 170 | 437 | 405 | 409 |

Every estimate puts the clauses in the same order, and so does the truth. The plan evaluates `swept OR sweep` first and intersects it with `wing OR wings`, leaving 38 documents. Intersecting those with `supersonic OR hypersonic` leaves 13.

The sizes also show where independence fails. *Wing* and *wings* often share an abstract, so their union, 224, is well below even the independence estimate. The sum overestimates every clause but keeps the order. When one clause is much smaller than the others, as `swept OR sweep` is here, choosing it first matters as much as choosing the rarest term in a conjunction. The numbers come from `tools/experiments/boolean/query_optimization.py`.

## Where to apply NOT

What about the negated parts of a query? An AND NOT can only remove documents, so it never makes a result larger. The question is when to apply it. Subtracting a common term's list early means reading that whole list, while subtracting it last, from a small intermediate result, lets the algorithm search the NOT list for just the few remaining documents. A reasonable plan therefore evaluates the positive part of a query first, in increasing order of size, and applies AND NOT clauses to the small result at the end. A standalone NOT, or an OR NOT, requires a complement against the whole collection, as explained in [[postings-intersection|intersecting postings lists]], and is best avoided or rewritten.

## Rewriting queries

So far the query's structure was taken as given. Can it be changed? Boolean identities can turn a query into an equivalent one that is cheaper to evaluate:

- **De Morgan's laws.** `NOT (A OR B)` equals `NOT A AND NOT B`. Inside a conjunction, the right-hand form becomes two AND NOT operations applied to an existing result, which avoids computing a complement.
- **Factoring.** `(A AND B) OR (A AND C)` equals `A AND (B OR C)`. The factored form reads *A*'s list once instead of twice, and intersects it with one union instead of performing two intersections.
- **Flattening.** Nested ANDs, such as `A AND (B AND C)`, can be flattened into one conjunction, so that all its terms are ordered together by document frequency.

These rewrites are applied to the query tree produced by the parser, before evaluation (see [[parsing-boolean-queries|parsing and evaluating Boolean queries]]). Database systems apply far more elaborate rewriting with cost models. For most Boolean queries, though, ordering by document frequency and applying NOT last capture most of the available gain.

## Beyond a single query

Several further optimizations apply across queries rather than within one:

- **Caching** stores the results of frequent queries, and of frequent subexpressions such as a common OR clause, so that they are computed once (see [[search-at-scale|search at scale]]).
- **Adaptive intersection** decides as it goes whether to merge or to search, depending on how far apart the matches in the two lists turn out to be (Demaine, López-Ortiz, and Munro, 2000; Culpepper and Moffat, 2010).
- **Evaluating all lists simultaneously**, rather than pairwise, avoids storing intermediate results at all. Ranked query processing generalizes this into document-at-a-time evaluation.

The principle behind all of them is the one this article began with. Use what the index knows about its own contents, especially the lengths of its postings lists, to avoid work whose result would be thrown away.

## What we have learned

Processing terms by increasing document frequency keeps every intermediate result small. With search-based intersection, the rarest-first plan cost about a hundredth of the worst plan. OR clauses need an estimated size, and the sum overestimated every Cranfield clause but ordered them correctly. NOT is best applied last, to a small result.

Every query so far has asked only whether a document contains a term. A searcher who types `"swept wing"` wants the words side by side. How must the index change to answer that? The next article, [[phrase-queries|Phrase and Proximity Queries]], takes up the question.

## References

- Cleverdon, C. W. (1967). The Cranfield tests on index language devices. *Aslib Proceedings*, 19(6), 173–194.
- Culpepper, J. S., and Moffat, A. (2010). Efficient set intersection for inverted indexing. *ACM Transactions on Information Systems*, 29(1), article 1.
- Demaine, E. D., López-Ortiz, A., and Munro, J. I. (2000). Adaptive set intersections, unions, and differences. In *Proceedings of SODA 2000*, 743–752.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 1.3. Cambridge University Press.
