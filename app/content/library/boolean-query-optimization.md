---
title: Optimizing Boolean Queries
summary: Choosing the order in which to evaluate a Boolean query, from the statistics the dictionary holds. Three terms with frequencies of 1,000, 100,000 and 500,000 run through every plan; the rarest-first rule and the bounds it guarantees for any conjunction; every plan measured on random postings with the merge, binary search and galloping; estimating OR clauses by summed frequencies or under independence, checked on Cranfield; where an AND NOT belongs; rewriting by De Morgan's laws, factoring and flattening; adaptive and all-at-once intersection. Worked problems on ordering OR clauses, a query where shortest first is not cheapest, and placing a NOT.
tags: information retrieval, Boolean retrieval, query processing, optimization
parent: boolean-retrieval
---

Intersecting terms joined by AND in increasing order of document frequency, which the dictionary stores, bounds every intermediate result by the rarest term's list length. With binary-search intersection the work is then at most about the rarest frequency times the summed base-2 logarithms of the others, in probes, while a merge reads nearly every list to its end in any order. On random postings of 1,000, 100,000 and 500,000 of a million documents (medians of 30 seeded runs), rarest first took 17,082 probes with binary search and the worst order 1,784,374; every merge took about 600,000 comparisons. On Cranfield, summed frequencies overestimated three OR clauses by up to 36 percent yet ordered them correctly. Limits: rarest first is a heuristic that overlaps can defeat; the measurements use independent random postings.

Three terms joined by AND can be intersected in three orders, and all three return the same documents. Call the terms *a*, *b* and *c*, and suppose they occur in 1,000, 100,000 and 500,000 documents of a collection of a million. Intersecting the two common terms first merges lists of 100,000 and 500,000 postings into a result of about 50,000 documents, nearly all of which the rare term then throws away. Starting with the rare term keeps every intermediate result at 1,000 documents or fewer. The orders differ only in the work they do, and a system can tell which is cheaper before it reads a single posting, because the dictionary keeps each term's document frequency beside the pointer to its list.

**Query optimization** is, in Manning, Raghavan and Schütze's words, "the process of selecting how to organize the work of answering a query so that the least total amount of work needs to be done by the system"; for Boolean queries, they write, a major element of it is the order in which postings lists are accessed (2008, §1.3, p. 11). The answer to a Boolean query is fixed by the query. Its cost is not, and on the three terms above the cheapest and the dearest plan differ by a factor of about a hundred when the long lists are searched by binary search. Relational databases face the same choice when they join tables: the System R optimizer chose the join order and the access path for each table that minimized "total access cost", estimated from statistics kept in its catalogs (Selinger et al., 1979, pp. 23–25). The parallel with postings lists is drawn on this page, not in either source.

This page assumes the dictionary and its document frequencies from [[inverted-index|The Inverted Index]], and the costs that [[postings-intersection|Intersecting Postings Lists]] proves for the linear merge, for binary and galloping search into a longer list, and for AND NOT. [[skip-pointers|Skip Pointers]] gives the merge a way to jump ahead in a long list. This page is the home of the evaluation order of Boolean queries: the rarest-first rule and its bounds, estimates of the size of OR clauses, the placement of AND NOT, and rewriting by Boolean identities. It follows Manning, Raghavan and Schütze (2008, §1.3, pp. 10–14), with Selinger et al. (1979) for estimated sizes and Demaine, López-Ortiz and Munro (2000) for adaptive intersection. The experiments are in `tools/experiments/boolean/query_optimization.py`.

## Rarest first bounds every intermediate result

For a query of terms joined only by AND, Manning, Raghavan and Schütze (2008, §1.3, pp. 11–12, Figure 1.7) give the procedure in three steps:

1. Look up each term's **document frequency**, $\mathit{df}$, the length of its postings list, which the dictionary stores.
2. Sort the terms by increasing $\mathit{df}$.
3. Intersect the two shortest lists, then intersect the result with each remaining list in turn.

The reason is one fact about intersection: its result is never longer than its shorter input. Once the rarest term has taken part, every intermediate result is bounded by that term's document frequency, whatever the other terms are. Manning, Raghavan and Schütze call this "the standard heuristic" and claim no more for it than that "we are therefore likely to do the least amount of total work" (pp. 11–12). Problem 2 below gives a query on which another order is cheaper. The rule needs no posting to be read: the frequencies are in the dictionary, which is, in their words, "a first justification for keeping the frequency of terms in the dictionary" (p. 12).

The bound on the intermediate result changes what each later step can do. Manning, Raghavan and Schütze (pp. 12–13) describe the conjunctive case this way. The intermediate result is held in memory and intersected with each list as it is read, and it is always at least as short as that list, "in many cases" orders of magnitude shorter. When the lengths differ that much, the intersection can be done as a sequence of binary searches in the long list for each entry of the short one, or with the long list stored as a hash table. They add two limits: such techniques are difficult to combine with postings compression, and the ordinary merge remains necessary when both terms of a query are very common.

How much does the order matter for the three terms, with $\mathit{df}_a = 1{,}000$, $\mathit{df}_b = 100{,}000$ and $\mathit{df}_c = 500{,}000$? Little with the merge, and a great deal with search. The table bounds both costs for two of the plans. A merge of lists of lengths $x$ and $y$ makes at most about $x + y$ comparisons, and a search of $x$ docIDs in a list of $y$ makes about $x \log_2 y$ probes of the long list, as [[postings-intersection|Intersecting Postings Lists]] shows; each intermediate result is taken at its largest possible size.

| Plan | Merge, comparisons at most | Binary search, probes, approximately |
|---|---|---|
| $(b \cap c) \cap a$ | $(100{,}000 + 500{,}000) + (100{,}000 + 1{,}000) = 701{,}000$ | $100{,}000 \log_2 500{,}000 + 1{,}000 \log_2 100{,}000 \approx 1{,}910{,}000$ |
| $(a \cap b) \cap c$ | $(1{,}000 + 100{,}000) + (1{,}000 + 500{,}000) = 602{,}000$ | $1{,}000 \log_2 100{,}000 + 1{,}000 \log_2 500{,}000 \approx 35{,}500$ |

With the merge the order changes the bound only modestly, because every long list is read to its end in either plan. With search the two plans differ by a factor of about fifty: once the intermediate result is small, each of its few documents is looked up in the long list in logarithmic time. Ordering and search-based intersection work together, and neither gains much without the other.

### Bounds for a conjunction of any length

The same reasoning bounds the cost of any conjunction, in three steps: order the terms, bound every intermediate result by the shortest list, and add up the cost of each step. Sort the $t$ terms so that $f_1 \le f_2 \le \dots \le f_t$, where $f_i$ is the document frequency of the $i$-th, and write $r_i$ for the size of the intermediate result after the first $i$ terms have been intersected, with $r_1 = f_1$. Every $r_i \le f_1$, since an intersection is no longer than its shorter input. Step $i$ intersects a result of size $r_{i-1}$ with a list of size $f_i$, so

$$\text{merge cost} \le \sum_{i=2}^{t} (r_{i-1} + f_i) \le (t - 1)\, f_1 + \sum_{i=2}^{t} f_i,$$

$$\text{search cost} \approx \sum_{i=2}^{t} r_{i-1} \log_2 f_i \le f_1 \sum_{i=2}^{t} \log_2 f_i.$$

In words: the merge bound is dominated by the sum of all the list lengths, and no order lowers it, because in the worst case every list is read to its end. The search bound is proportional to the shortest list and only logarithmic in the others, so the choice of the first term controls it. On the three terms, the second formula gives $1{,}000 \times (\log_2 100{,}000 + \log_2 500{,}000) \approx 35{,}500$, the bound in the table.

A third saving applies to both methods. If an intermediate result is empty, evaluation stops, since nothing can survive later intersections. The algorithm of Manning, Raghavan and Schütze (2008, Figure 1.7, p. 12) continues only while the result is not empty, and starting with the rarest terms makes an early empty result more likely.

### Every plan measured on random postings

The bounds assume the largest intermediate results the frequencies allow. The actual sizes depend on how the terms co-occur. If terms occur independently, a document contains both $a$ and $b$ with probability $(\mathit{df}_a / N)(\mathit{df}_b / N)$, so in a collection of $N$ documents the expected size of their intersection is

$$|a \cap b| \approx \frac{\mathit{df}_a \, \mathit{df}_b}{N}.$$

With $N = 1{,}000{,}000$ and the three frequencies, that gives $|a \cap b| \approx 100$, $|a \cap c| \approx 500$, $|b \cap c| \approx 50{,}000$ and $|a \cap b \cap c| \approx 50$.

To measure every plan under these conditions, the script draws each term's documents at random, independently, from a million, and runs each plan with the linear merge, binary search and galloping search of [[postings-intersection|Intersecting Postings Lists]]. At each step the shorter input is searched for in the longer. The merge is counted in docID comparisons, one per step of its loop, and the two searches in probes of the long list, each probe one docID comparison; the final test of whether a found entry equals its target is not counted. The table gives medians over 30 seeded runs. Every quartile of the costs lies within 1.2 percent of its median.

| Plan | First result (median) | Final result (median) | Merge | Binary search | Galloping |
|---|---|---|---|---|---|
| $(a \cap b) \cap c$ | 104 | 51 | 598,260 | 17,082 | 15,117 |
| $(a \cap c) \cap b$ | 498 | 51 | 600,315 | 25,182 | 24,576 |
| $(b \cap c) \cap a$ | 49,972 | 51 | 600,906 | 1,784,374 | 464,593 |

**Example (which plan wins depends on the intersection method).** With the merge no plan wins by much: all three cost about 600,000 comparisons, as the merge bound predicts, because each reads every list to the end. With binary search the rarest-first plan $(a \cap b) \cap c$ costs 17,082 probes, about a hundredth of the 1,784,374 of the plan that starts with the two common terms.

The rarest-first plan with binary search costs about half its bound of 35,500, because its intermediate result holds about 100 documents, not the 1,000 the bound allows. Galloping softens the penalty of the bad plan, cutting its cost from 1,784,374 probes to 464,593, a factor of almost four. That plan's first step searches 100,000 docIDs in a list of 500,000, so consecutive targets land about five entries apart, and galloping, which starts each search where the last one ended, takes short steps; its cost is then of the same order as the merge's 600,906 comparisons.

Real terms are not independent, and the Cranfield clauses below show by how much two related words can depart from the independence estimate. The rarest-first rule does not depend on that estimate. It rests only on the bound $r_i \le f_1$, which holds whatever the terms do, and that is one reason it serves as the standard heuristic.

## Estimating the size of an OR clause

Many queries are not pure conjunctions. A searcher who wants documents on several concepts, each of which can be worded in several ways, writes an AND of OR clauses, a query in [[boolean-model|conjunctive normal form]]. The clauses must be ordered too, but the dictionary stores no size for a clause, so the size must be estimated from the frequencies of its terms.

The size of `A OR B` lies between two extremes. It is $\max(\mathit{df}_A, \mathit{df}_B)$ if one term's documents include all of the other's, and $\mathit{df}_A + \mathit{df}_B$ if the two never share a document. Manning, Raghavan and Schütze (2008, §1.3, p. 12) estimate each clause "(conservatively)" by the sum of the frequencies of its terms and process the clauses in increasing order of that estimate. If the collection size $N$ is known and the terms are assumed independent, inclusion and exclusion give a closer estimate:

$$|A \cup B| \approx \mathit{df}_A + \mathit{df}_B - \frac{\mathit{df}_A \, \mathit{df}_B}{N}.$$

The last term subtracts the documents expected to contain both. For rare terms it is negligible, and the sum serves as well. System R's selectivity factors, fractions of rows, take the same form: $F_1 F_2$ for the AND of two predicates, with the note that this "assumes that column values are independent", and $F_1 + F_2 - F_1 F_2$ for their OR (Selinger et al., 1979, Table 1, p. 26). The OR factor subtracts the AND factor, so on this page's reading it rests on the same assumption.

How good are the two estimates on real text? On the example below the sum is off by as much as 36 percent, and both estimates still put the clauses in the right order. The Cranfield collection has 1,400 abstracts of aerodynamics papers; [[test-collections|Test Collections and the Cranfield Paradigm]] describes how it was built. The script indexes titles and abstracts lowercased and split into runs of letters and digits, without stemming, as in [[phrase-queries|Phrase and Proximity Queries]], so singular and plural are separate terms and a searcher would join them with OR. Take the query

```text
(wing OR wings) AND (swept OR sweep) AND (supersonic OR hypersonic)
```

The two estimates and the true clause sizes are:

| Clause | Document frequencies | Sum | Independence | Actual |
|---|---|---|---|---|
| swept OR sweep | 33 and 20 | 53 | 53 | 43 |
| wing OR wings | 181 and 124 | 305 | 289 | 224 |
| supersonic OR hypersonic | 267 and 170 | 437 | 405 | 409 |

All three columns order the clauses the same way. The plan evaluates `swept OR sweep` first and intersects it with `wing OR wings`, leaving 38 documents. Intersecting those with `supersonic OR hypersonic` leaves 13.

The table also shows independence failing in both directions. *Wing* and *wings* share $181 + 124 - 224 = 81$ abstracts, where independence predicts $181 \times 124 / 1{,}400 \approx 16$, so their union is well below even the independence estimate. *Swept* and *sweep* share 10 abstracts where independence predicts fewer than one. *Supersonic* and *hypersonic* share 28, slightly fewer than the 32 that independence predicts, so the actual union, 409, is a little above the independence estimate. (The script computes the shared counts and their expectations.) On Cranfield both pairs of forms of one word, *wing*/*wings* and *swept*/*sweep*, co-occur far more often than chance, and the sum, which assumes they never co-occur, is furthest off for them (36 and 23 percent). It still never underestimates, since a union cannot exceed the sum of its parts, and on this query it kept the order. When one clause is much smaller than the others, as `swept OR sweep` is here, choosing it first matters as much as choosing the rarest term in a conjunction.

## Where an AND NOT belongs in a plan

An AND NOT can only remove documents, and the cheap way to apply it is to a result that already exists. The tempting reading of `a AND NOT c` evaluates it as written: compute NOT *c*, then intersect it with *a*.

**Example (computing the complement first).** For the running example's term *c*, in 500,000 of a million documents, NOT *c* is the 500,000 documents that lack it, a list as long as *c*'s own and built by a pass over the whole collection, only to be intersected with the 1,000 documents of *a*. Manning, Raghavan and Schütze ask why naive evaluation of `x AND NOT y` is "normally very expensive" (2008, Exercise 1.11, p. 14). The difference merge that [[postings-intersection|Intersecting Postings Lists]] traces never builds the complement: it walks the lists of *a* and *c* together and keeps the docIDs of *a* that *c* lacks, in time proportional to the two lists. Only a standalone NOT, or an OR NOT, needs the complement, at a cost proportional to the size of the collection, and such queries are best avoided or rewritten.

Where in the order the AND NOT should go depends on two numbers, and this page's reasoning combines them; Manning, Raghavan and Schütze pose the question, how the frequency of the negated term can be used to choose the order, as their Exercise 1.8 (p. 14). Under independence, AND NOT *c* keeps a share $1 - \mathit{df}_c / N$ of whatever it is applied to, so it behaves like an operand of size $N - \mathit{df}_c$, a number the index can compute from its document count.

Applying AND NOT *c* to a result of $r$ documents by searching *c*'s list costs about $r \log_2 \mathit{df}_c$ probes. For the three terms, AND *b* keeps a tenth of a result and AND NOT *c* keeps half, so ordering the operands by size puts *b* before the NOT: the positive terms first, in increasing order of frequency, and the AND NOT applied to the small result at the end. A negated term so common that $N - \mathit{df}_c$ is smaller than the positive terms' frequencies would move forward in that order, though never ahead of the first positive term, since NOT *c* alone needs the complement, and its step stays cheap when it is a search, since the cost grows only with the logarithm of *c*'s list. The independence estimate behind the share has no guarantee like the bound $r_i \le f_1$, so this placement is a heuristic. Problem 3 compares the two placements for *a*, *b* and *c* and finds about 103,000 comparisons and probes for the NOT last against 602,000 for the NOT first.

## Rewriting a query with Boolean identities

Ordering takes a query's structure as given. Boolean identities can turn it into an equivalent query that is cheaper to evaluate:

- **De Morgan's laws.** `NOT (A OR B)` equals `NOT A AND NOT B`. Inside a conjunction, `X AND NOT (A OR B)` becomes `X AND NOT A AND NOT B`: two AND NOT steps applied to the result for *X*. Neither form needs a complement, but the rewritten form never builds the union of *A* and *B*, and when the steps search *A*'s and *B*'s lists, each looks up only the documents of that result.
- **Factoring.** `(A AND B) OR (A AND C)` equals `A AND (B OR C)`. The factored form reads *A*'s list once instead of twice, and intersects it with one union instead of performing two intersections.
- **Flattening.** Nested conjunctions such as `A AND (B AND C)` can be flattened into one conjunction, so that all its terms are ordered together by document frequency.

Manning, Raghavan and Schütze ask whether rewriting a query with the distributive laws makes it more or less efficient, and whether the answer depends on the words and the collection (2008, Exercise 1.6, p. 13). Factoring answers that it depends on which term is shared.

**Example (factoring helps only when the shared term is the common one).** Count the merge's upper bound, the sum of the two input lengths, for each operation, with the frequencies used throughout: 1,000, 100,000 and 500,000.

| Shared term $A$ | $B$ | $C$ | `(A AND B) OR (A AND C)` | `A AND (B OR C)` |
|---|---|---|---|---|
| 500,000 | 1,000 | 100,000 | 1,202,000 | 702,000 |
| 1,000 | 100,000 | 500,000 | 604,000 | 1,201,000 |

In the first row the unfactored form merges $A$ with $B$ (501,000), $A$ with $C$ (600,000), and the two results, which are at most 1,000 and 100,000 long (101,000). The factored form merges $B$ with $C$ (101,000) and the union, at most 101,000 long, with $A$ (601,000). Reading the long list once instead of twice saves 500,000 comparisons. In the second row the shared term is the rare one. The unfactored form costs $101{,}000 + 501{,}000 + 2{,}000 = 604{,}000$. The factored form builds the union of the two long lists, up to 600,000 postings, and then merges it with $A$, for $600{,}000 + 601{,}000 = 1{,}201{,}000$. There the rewrite doubles the work, so an optimizer should apply it by estimated cost, not as a rule. These figures are bounds for the plain merge. With search-based intersection the rare-$A$ case favors the unfactored form even more, since each of its intersections then looks up only 1,000 docIDs.

The rewrites operate on the query tree that the parser builds, before evaluation, as [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] describes. The same choice by estimated size returns when a metadata filter is combined with a nearest-neighbor search: [[vector-search-on-disk-and-with-filters|Vector Search on Disk and with Filters]] finds that whether to filter before, after or during the search depends on the share of vectors that pass the filter and on where they lie.

## Optimizations beyond the order of one query

Ordering and rewriting work inside one query and treat each intersection as a fixed algorithm. Three further optimizations change one or the other.

**Caching.** Queries repeat, and so do their terms. [[search-at-scale|Search at Scale]] describes result caches, which answer a repeated query without consulting the index, and postings caches, which keep the lists of frequently used terms in memory.

**Adaptive intersection.** The rarest-first plan chooses its order from list lengths alone, before any posting is read. An adaptive algorithm learns about the particular lists as it goes. Demaine, López-Ortiz and Munro (2000, §5.1) give an algorithm for intersecting several sorted sets that "gallops" in parallel through all of them, doubling its jump in each set until it overshoots the current candidate, and they show that its running time is within a constant factor of optimal for a measure of how difficult the particular instance is (abstract), rather than for the worst case over all instances of the same sizes. Culpepper and Moffat (2010, abstract) take up the practical side. On this page's reading, their starting point is the difficulty that Manning, Raghavan and Schütze note for search-based intersection (p. 13): postings are highly compressible but are processed by random access, so an intersection method must attend to both. They compare intersection methods on uncompressed and compressed representations and propose a simple hybrid that, they report, gives compact storage and faster conjunctive queries than even uncompressed lists.

**All lists at once.** Evaluating all the lists of a conjunction together, rather than pairwise, avoids storing intermediate results at all; [[postings-intersection|Intersecting Postings Lists]] traces the method, which asks each list in turn to advance to a candidate docID. Ranked query processing evaluates queries the same way, a document at a time, and [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] adds an upper bound on each term's score to skip postings that cannot reach the top $k$. On this page's reading, that is the ranked counterpart of skipping documents that cannot survive an intersection.

## Terms used on this page

- **Document frequency** $\mathit{df}$: the number of documents that contain a term, equal to the length of its postings list and stored in the dictionary.
- **Query optimization**: choosing how to organize the work of answering a query so that the least total work is done; for Boolean queries, in large part the order of the operations.
- **Plan**: one order of evaluation, such as $(a \cap b) \cap c$.
- **Intermediate result**: the documents that satisfy the part of a query evaluated so far.
- **Probe**: one comparison of a target docID with an entry of the list being searched.
- **Conjunctive normal form**: an AND of clauses, each an OR of terms or negated terms.
- **Independence estimate**: a size computed as if terms occurred in documents independently of one another.
- **Complement**: the documents of the collection that are not on a given list.

## Worked problems

Problem 1 is adapted from Manning, Raghavan and Schütze (2008), Exercise 1.7 (pp. 13–14), with new numbers. Problem 2 answers their Exercise 1.9 (p. 14) with an example of our own. Problem 3 is adapted from their Exercise 1.8 (p. 14) and uses the three terms of this page. The script `tools/experiments/boolean/query_optimization.py` computes and asserts the numbers of all three problems.

**Problem 1 (ordering OR clauses, adapted from Exercise 1.7).** Recommend a processing order for

```text
(tangerine OR trees) AND (marmalade OR skies) AND (kaleidoscope OR eyes)
```

given these postings list sizes:

| Term | Postings |
|---|---|
| eyes | 198,725 |
| kaleidoscope | 52,410 |
| marmalade | 121,384 |
| skies | 236,092 |
| tangerine | 38,906 |
| trees | 287,341 |

*Solution.* Evaluate `kaleidoscope OR eyes` first, intersect it with `tangerine OR trees`, and intersect the result with `marmalade OR skies`.

The query is a conjunction of three OR clauses, so the rule for conjunctions, smallest operand first, applies to the clauses. A clause's size is not stored, so we estimate it by the sum of its two document frequencies, as in the section on OR clauses. The true size lies between the larger of the two frequencies (if one term's documents contain the other's) and their sum (if the two never share a document):

| Clause | At least | Estimate (sum), at most |
|---|---|---|
| kaleidoscope OR eyes | 198,725 | $52{,}410 + 198{,}725 = 251{,}135$ |
| tangerine OR trees | 287,341 | $38{,}906 + 287{,}341 = 326{,}247$ |
| marmalade OR skies | 236,092 | $121{,}384 + 236{,}092 = 357{,}476$ |

By the estimates the order is `kaleidoscope OR eyes`, then `tangerine OR trees`, then `marmalade OR skies`.

Only one comparison in that order is certain. `kaleidoscope OR eyes` has at most 251,135 documents, fewer than the 287,341 that `tangerine OR trees` has at the least, so it is certainly the smaller of those two. The range of `marmalade OR skies`, from 236,092 to 357,476, overlaps both of the others, so the sizes alone cannot place it; by the lower limits it would even come second, before `tangerine OR trees`. The sum is a heuristic, as the section on OR clauses says. What is guaranteed is the consequence of starting with `kaleidoscope OR eyes`: every intermediate result has at most 251,135 documents.

The three unions must be computed whatever the order, at a cost bounded by the 934,858 postings of the six lists. The order matters for the two intersections that follow.

**Problem 2 (shortest first is not always cheapest; Exercise 1.9).** Does ordering a conjunction's lists by increasing length always give the cheapest plan? If not, find a query on which it does not.

*Solution.* It is not guaranteed. The rule looks only at the lengths of the lists, and the cost also depends on how the lists overlap, which the lengths do not reveal. Take three terms with the postings

```text
A   1, 2, 3
B   1, 2, 3, 4
C   5, 6, 7, 8, 9
```

Increasing size gives the plan $(A \cap B) \cap C$. The merge of $A$ and $B$ finds $1 = 1$, $2 = 2$ and $3 = 3$, three comparisons, and returns `1, 2, 3`. The merge of that result with $C$ compares 1, 2 and 3 with 5, three more comparisons, and returns nothing. The plan costs 6 comparisons.

The plan $(B \cap C) \cap A$ starts with the two longest lists. The merge of $B$ and $C$ compares 1, 2, 3 and 4 with 5, four comparisons, and returns nothing. Evaluation stops there, since an empty intermediate result settles the answer. The plan costs 4 comparisons, fewer than 6.

The example works because $B$ and $C$ share no document, which only the postings show. The rule's guarantee is weaker than optimality and still useful: it bounds every intermediate result by the shortest list, whatever the overlaps are.

**Problem 3 (where to apply NOT, adapted from Exercise 1.8).** With the frequencies of this page, $\mathit{df}_a = 1{,}000$, $\mathit{df}_b = 100{,}000$, $\mathit{df}_c = 500{,}000$ and $N = 1{,}000{,}000$, and assuming the terms occur independently, compare two plans for `a AND b AND NOT c`: applying the NOT last, and applying it first. Use the merge bound for each merge and a binary search for the final step where one input is small.

*Solution.* Applying the NOT last costs about 103,000 comparisons and probes (a probe is one comparison) and applying it first about 602,000, for the same expected result of 50 documents.

*NOT last.* Merge $a$ with $b$: at most $1{,}000 + 100{,}000 = 101{,}000$ comparisons. The expected result has $\mathit{df}_a \mathit{df}_b / N = 100$ documents. For each of them, search for its docID in $c$'s list and keep the document if it is absent: about $100 \times \log_2 500{,}000 \approx 1{,}893$ probes. A document lacks $c$ with probability $1 - 500{,}000/1{,}000{,}000 = 0.5$, so about 50 documents remain. The total is about 102,893.

*NOT first.* Compute `a AND NOT c` by a difference merge: at most $1{,}000 + 500{,}000 = 501{,}000$ comparisons. The expected result has $1{,}000 \times 0.5 = 500$ documents. Merge it with $b$: at most $500 + 100{,}000 = 100{,}500$. The total is 601,500, and the result is the same 50 documents in expectation, $500 \times 100{,}000 / 1{,}000{,}000$.

The second plan reads the 500,000 postings of $c$ to remove 500 documents. The first consults $c$ only for the 100 documents that survived the positive part. Searching $c$ in the second plan would help too ($1{,}000 \times \log_2 500{,}000 \approx 19{,}000$ probes instead of 501,000 comparisons), but the first plan would still do a tenth of that work at this step, because it brings ten times fewer documents to it.

## The dictionary's counts choose the plan

A Boolean query fixes its answer, and leaves its cost to be chosen. The cheap plans are the ones that keep intermediate results small, and the index can find them before it reads a posting, from numbers it already holds: the document frequency of each term, the number of documents for a negation, the sum of frequencies for an OR clause. Two kinds of number do different work. The bound that an intersection is no longer than its shortest input holds whatever the terms do, and it is what makes rarest first safe; the estimates, by sum or by independence, can be wrong in either direction, as *wing* and *wings* were, and they only make the remaining choices probable. The order pays when the later steps can search instead of scan: on the three terms, the merge cost about 600,000 comparisons in every order, and binary search ranged from 17,082 probes to 1,784,374.

[[phrase-queries|Phrase and Proximity Queries]] asks more of the index than whether a document contains a term: it stores the position of every occurrence and gives the merge that checks them, so that `"swept wing"` matches only the words side by side. [[skip-pointers|Skip Pointers]] makes the later steps of a rarest-first plan cheaper inside a merge, and [[postings-intersection|Intersecting Postings Lists]] proves how few comparisons any intersection can make. [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] builds the query tree on which rewrites operate, and [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] carries the skipping of documents that cannot matter into ranked retrieval.

## References

- Culpepper, J. S., and Moffat, A. (2010). Efficient set intersection for inverted indexing. *ACM Transactions on Information Systems*, 29(1), article 1. Abstract only.
- Demaine, E. D., López-Ortiz, A., and Munro, J. I. (2000). Adaptive set intersections, unions, and differences. In *Proceedings of the Eleventh Annual ACM-SIAM Symposium on Discrete Algorithms (SODA 2000)*, 743–752. Authors' PDF; cited by section.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §1.3 (pp. 10–14, including Exercises 1.6–1.9 and 1.11). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Selinger, P. G., Astrahan, M. M., Chamberlin, D. D., Lorie, R. A., and Price, T. G. (1979). Access path selection in a relational database management system. In *Proceedings of the 1979 ACM SIGMOD International Conference on Management of Data*, 23–34.
