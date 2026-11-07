---
title: Optimizing Boolean Queries
summary: Choosing the order in which to evaluate a Boolean query. Processing terms by increasing document frequency, estimating the size of OR clauses, where to apply NOT, rewriting queries with Boolean identities, and why ordering matters most when combined with search-based intersection.
tags: information retrieval, Boolean retrieval, query processing, optimization
topic: boolean-retrieval
---

A query of three terms joined by AND can be evaluated in three different orders, and they do not cost the same. Suppose the terms have document frequencies of 1,000, 100,000, and 500,000. Intersecting the two common terms first means merging lists of 100,000 and 500,000 postings, only to throw almost all of the result away when it meets the rare term. Starting with the rare term keeps every intermediate result at no more than 1,000 documents. With an intersection algorithm that searches rather than scans, the difference is more than an order of magnitude.

**Query optimization** chooses an evaluation order that produces the same answer with less work. The ideas are those of database query optimization, applied to postings lists: use statistics about the data to estimate the size of intermediate results, and keep them small. This article follows Manning, Raghavan, and Schütze (2008, §1.3), with extensions.

## Conjunctions: rarest first

For a query of terms joined only by AND, the rule is simple:

1. Look up each term's **document frequency**, $\mathit{df}$, stored in the dictionary. It is the length of the term's postings list.
2. Sort the terms by increasing $\mathit{df}$.
3. Intersect the two shortest lists, then intersect the result with each remaining list in order.

The rule works because an intersection is never longer than its shorter input. Starting with the rarest term bounds every intermediate result by that term's document frequency. Each later step then intersects a short list with a long one, which is exactly the case where [[skip-pointers|skip pointers]] and search-based intersection save the most. Storing document frequency in the dictionary, next to the pointer to each postings list, is what makes the plan cheap to compute before any postings are read.

The effect of the order can be bounded for the frequencies above, $\mathit{df}_a = 1{,}000$, $\mathit{df}_b = 100{,}000$, and $\mathit{df}_c = 500{,}000$:

| Plan | Linear merge, upper bound on comparisons | With galloping search, approximately |
|---|---|---|
| $(b \cap c) \cap a$ | $(100{,}000 + 500{,}000) + (100{,}000 + 1{,}000) = 701{,}000$ | $100{,}000 \log_2 500{,}000 + 1{,}000 \log_2 100{,}000 \approx 1{,}910{,}000$ |
| $(a \cap b) \cap c$ | $(1{,}000 + 100{,}000) + (1{,}000 + 500{,}000) = 602{,}000$ | $1{,}000 \log_2 100{,}000 + 1{,}000 \log_2 500{,}000 \approx 35{,}500$ |

With a plain [[postings-intersection|linear merge]], the order changes the worst case only modestly, because every long list is scanned to the end in either plan. The large gain comes from combining the order with intersection by search: once the intermediate result is small, each of its few documents can be looked up in the long list in logarithmic time. With search, the two orders differ by a factor of about fifty. Ordering and search-based intersection work together. Neither achieves much without the other.

## Mixed queries: estimating OR clauses

Queries in [[boolean-model|conjunctive normal form]], an AND of OR clauses, are common in practice. Their clauses must be ordered too, but the size of an OR clause's result is not stored anywhere. It must be estimated. The size of `A OR B` lies between $\max(\mathit{df}_A, \mathit{df}_B)$, if one term's documents include all of the other's, and $\mathit{df}_A + \mathit{df}_B$, if the two never co-occur. The usual estimate is the sum, a conservative upper bound.

An exercise in Manning, Raghavan, and Schütze (2008, §1.3) uses the query

```text
(tangerine OR trees) AND (marmalade OR skies) AND (kaleidoscope OR eyes)
```

with document frequencies *tangerine* 46,653, *trees* 316,812, *marmalade* 107,913, *skies* 271,658, *kaleidoscope* 87,009, and *eyes* 213,312. The estimated clause sizes are:

| Clause | Estimated size |
|---|---|
| kaleidoscope OR eyes | 87,009 + 213,312 = 300,321 |
| tangerine OR trees | 46,653 + 316,812 = 363,465 |
| marmalade OR skies | 107,913 + 271,658 = 379,571 |

The plan evaluates `kaleidoscope OR eyes` first, intersects it with `tangerine OR trees`, and intersects that result with `marmalade OR skies`. The estimates here are close, so the order matters less than in the pure conjunction above. When one clause is much smaller than the others, choosing it first matters as much as choosing the rarest term in a conjunction.

## Where to apply NOT

An AND NOT can only remove documents, so it never makes a result larger. The question is when to apply it. Subtracting a common term's list early means reading that whole list, while subtracting it last, from a small intermediate result, lets the algorithm search the NOT list for just the few remaining documents. A reasonable plan therefore evaluates the positive part of a query first, in increasing order of size, and applies AND NOT clauses to the small result at the end. A standalone NOT, or an OR NOT, requires a complement against the whole collection, as explained in [[postings-intersection|intersecting postings lists]], and is best avoided or rewritten.

## Rewriting queries

Boolean identities can turn a query into an equivalent one that is cheaper to evaluate:

- **De Morgan's laws.** `NOT (A OR B)` equals `NOT A AND NOT B`. Inside a conjunction, the right-hand form becomes two AND NOT operations applied to an existing result, which avoids computing a complement.
- **Factoring.** `(A AND B) OR (A AND C)` equals `A AND (B OR C)`. The factored form reads *A*'s list once instead of twice, and intersects it with one union instead of performing two intersections.
- **Flattening.** Nested ANDs, such as `A AND (B AND C)`, can be flattened into one conjunction, so that all its terms are ordered together by document frequency.

These rewrites are applied to the query tree produced by the parser, before evaluation (see [[parsing-boolean-queries|parsing and evaluating Boolean queries]]). Database systems apply far more elaborate rewriting with cost models, but for most Boolean queries ordering by document frequency and applying NOT last capture most of the available gain.

## Beyond a single query

Several further optimizations apply across queries rather than within one:

- **Caching** stores the results of frequent queries, and of frequent subexpressions such as a common OR clause, so that they are computed once (see [[search-at-scale|search at scale]]).
- **Adaptive intersection** decides as it goes whether to merge or to search, depending on how far apart the matches in the two lists turn out to be (Demaine, López-Ortiz, and Munro, 2000; Culpepper and Moffat, 2010).
- **Evaluating all lists simultaneously**, rather than pairwise, avoids storing intermediate results at all. Ranked query processing generalizes this into document-at-a-time evaluation.

The principle behind all of them is the one this article began with: use what the index knows about its own contents, especially the lengths of its postings lists, to avoid work whose result would be thrown away.

## References

- Culpepper, J. S., and Moffat, A. (2010). Efficient set intersection for inverted indexing. *ACM Transactions on Information Systems*, 29(1), article 1.
- Demaine, E. D., López-Ortiz, A., and Munro, J. I. (2000). Adaptive set intersections, unions, and differences. In *Proceedings of SODA 2000*, 743–752.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 1.3. Cambridge University Press.
