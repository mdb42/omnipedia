---
title: Intersecting Postings Lists
summary: The algorithms that answer AND, OR and NOT on postings lists sorted by docID, worked on the textbook's Brutus and Calpurnia lists. The linear merge traced step by step, with an interactive stepper and proved comparison bounds; union and difference by the same walk, and why a NOT outside AND NOT costs the whole collection; several lists intersected pairwise, shortest first, or all at once; binary and galloping search into a much longer list, galloping's bound proved and the methods measured on random docIDs; a lower bound on the comparisons any method needs; published timings. Worked problems on AND NOT, OR NOT, a Boolean formula and the lower bound.
tags: information retrieval, Boolean retrieval, algorithms, query processing
parent: boolean-retrieval
---

A merge intersects two postings lists sorted by docID, of lengths $x \le y$, in $\min(x, y)$ to $x + y - 1$ comparisons (proved; both reached on small lists). The same walk computes OR and AND NOT; a NOT outside AND NOT costs time proportional to the collection. Galloping into the longer list makes at most $2x \log_2(1 + y/x) + 3x$ comparisons, and no comparison-based method can use fewer than $\log_3 \binom{y}{x} \ge x \log_3(y/x)$ in the worst case (both proved). In the site's experiment (100 random docIDs, medians of 30 seeded runs), galloping beat the merge once the long list was about 3 times longer. Limits: counts are comparisons, not running time; the docIDs were uniformly random, and in published timings a ranking measured on uniform data did not hold on a real collection; searching needs random access.

A query for `Brutus AND Calpurnia` asks for the documents that contain both names. The index holds one postings list per term, sorted by document identifier (docID). A program could compare every entry of one list with every entry of the other, at a cost that grows with the product of the lengths. Because both lists are sorted, it can instead walk the two lists together, and at each step discard the smaller of the two docIDs in front of it, which cannot occur later in the other list. On the two lists of Manning, Raghavan and Schütze (2008, §1.3, Figure 1.5, p. 10), the walk finds documents 2 and 31:

```text
Brutus     1, 2, 4, 11, 31, 45, 173, 174
Calpurnia  2, 31, 54, 101
```

**Postings intersection** finds the documents common to two or more postings lists. Every AND in a Boolean query needs it. Culpepper and Moffat (2010, abstract) call conjunctive Boolean queries "a key component of modern information retrieval systems", each one an intersection of the sorted docID lists of its terms. With a different rule for what to output, the same walk gives union and difference, so one idea serves every operator of the Boolean model that combines two lists.

This page assumes [[boolean-model|The Boolean Retrieval Model]], with its six plays and their incidence matrix, and [[inverted-index|The Inverted Index]], which keeps postings sorted by docID and proves the bound on binary search used here. It is the home of the merge algorithms for AND, OR and AND NOT and their comparison counts, of intersecting several lists at once, of intersection by binary and galloping search, and of the lower bound on comparisons. It follows Manning, Raghavan and Schütze (2008, §1.3, pp. 10–13, and §2.3, p. 36), with Bentley and Yao (1976) and Demaine, López-Ortiz and Munro (2000) for galloping. Every comparison count and trace on the page is computed by `tools/experiments/boolean/postings_intersection.py`.

## The merge: one pass through two sorted lists

The merge rests on one observation. Because both lists are sorted by docID, the smaller of the two docIDs under the pointers cannot match anything still ahead in the other list, so it can be discarded. Two lists can therefore be intersected in a single pass, by walking through both at once (Manning, Raghavan and Schütze, 2008, §1.3, Figure 1.6, p. 11):

1. Place a pointer at the start of each list.
2. Compare the docIDs at the two pointers. If they are equal, the document is in both lists: add it to the result and advance both pointers.
3. Otherwise, advance the pointer at the smaller docID. That document cannot appear in the other list, because everything from the other pointer onward is larger.
4. Stop when either pointer passes the end of its list.

Step 3 carries the algorithm. Suppose the pointers show 4 in *Brutus* and 31 in *Calpurnia*. Every *Calpurnia* docID still ahead is at least 31. Every one already passed was matched or ruled out earlier. So 4 cannot be in *Calpurnia*, and it is safe to discard it and move on. The pointer at the larger docID must stay where it is, because 31 might still appear further along *Brutus*, as it does.

In Python:

```python
def intersect(p1, p2):
    i = j = 0
    answer = []
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:
            answer.append(p1[i])
            i += 1
            j += 1
        elif p1[i] < p2[j]:
            i += 1
        else:
            j += 1
    return answer
```

The trace for *Brutus* and *Calpurnia*:

| Step | Brutus | Calpurnia | Action |
|---|---|---|---|
| 1 | 1 | 2 | 1 < 2: advance Brutus |
| 2 | 2 | 2 | equal: add 2, advance both |
| 3 | 4 | 31 | advance Brutus |
| 4 | 11 | 31 | advance Brutus |
| 5 | 31 | 31 | equal: add 31, advance both |
| 6 | 45 | 54 | advance Brutus |
| 7 | 173 | 54 | advance Calpurnia |
| 8 | 173 | 101 | advance Calpurnia; Calpurnia is exhausted |

Eight comparisons produce the answer `2, 31`. The last two *Brutus* postings, 173 and 174, are never examined, because the shorter list ran out first. Where the lists end, and not only how long they are, decided how much of *Brutus* was read.

The demo below steps through the same merge. Each press of Step performs one comparison. Compared entries are outlined, matches are filled, and the triangles mark the two pointers. The skip setting belongs to [[skip-pointers|Skip Pointers]]; leave it at "no skips" for the plain merge.

{{demo: postings-merge | Stepping the merge of Brutus and Calpurnia. The comparison count reaches 8 when Calpurnia runs out, with 173 and 174 never compared. The second example, a 49-entry list against four docIDs, needs 49 comparisons without skips.}}

### How many comparisons the merge makes

A merge of lists of lengths $x$ and $y$ makes at least $\min(x, y)$ and at most $x + y - 1$ comparisons. Here, and throughout the page, a comparison is one three-way comparison of the two docIDs under the pointers (smaller, equal or larger), one pass through the loop. The Python performs it as up to two tests.

*The upper bound.* Every comparison advances at least one pointer by one entry. A comparison is made only while both pointers are inside their lists, so before the last comparison the first pointer has advanced at most $x - 1$ times and the second at most $y - 1$ times. At most $(x - 1) + (y - 1)$ comparisons therefore come before the last one, and the total is at most $x + y - 1$.

*The lower bound.* The loop ends only when one pointer has passed the end of its list, which takes $x$ advances of the first pointer or $y$ of the second. A comparison advances each pointer at most once, so at least $\min(x, y)$ comparisons are needed.

The merge therefore takes $O(x + y)$ time, which is how Manning, Raghavan and Schütze (2008, §1.3, p. 11) state its cost: for lists of lengths $x$ and $y$, the intersection takes $O(x + y)$ operations. They add that the merge needs the postings "sorted by a single global ordering", and a numeric sort by docID is the simple way to get one (p. 11). Unsorted lists would have to be sorted first, or one of them loaded into a hash table. The textbook does suggest a hash table for the long list of a very unequal pair, and notes that such alternatives are difficult to combine with postings compression (p. 13).

**Example (the two bounds for lengths 4 and 8).** A merge of a list of 4 postings with a list of 8, the lengths of *Calpurnia* and *Brutus*, needs at least 4 comparisons and at most $4 + 8 - 1 = 11$. It needs 4 when the four short-list docIDs are all smaller than every docID in the long list, as with `1, 2, 3, 4` against `5, 6, ..., 12`: four comparisons use up the short list. It needs 11 when the lists interleave to the very end, as with `2, 4, 6, 15` against `1, 3, 5, 7, 8, 9, 10, 16`: no two docIDs are equal, so each comparison advances exactly one pointer, and the loop ends at the eleventh comparison, after 7 advances of the long list and 4 of the short one. The actual pair took 8. The lengths are the same in all three cases; how the docIDs interleave sets the count. The script confirms that both bounds are attained for every pair of lengths up to 5, by merging every pair of lists of up to five docIDs drawn from 1 to 10.

The result of an intersection is never longer than the shorter input. That property is what makes the order of operations matter in queries of several terms, which [[boolean-query-optimization|Optimizing Boolean Queries]] develops.

## Union and difference by the same walk

OR and AND NOT need no new algorithm. Union and difference use the same two-pointer walk as intersection and differ only in which documents they output.

**OR (union).** Output every docID from either list, once, in order. When the docIDs at the pointers are equal, output it once and advance both. Otherwise, output the smaller and advance its pointer. When one list is exhausted, copy the rest of the other. On the *Brutus* and *Calpurnia* lists:

| Step | Brutus | Calpurnia | Action |
|---|---|---|---|
| 1 | 1 | 2 | output 1, advance Brutus |
| 2 | 2 | 2 | equal: output 2 once, advance both |
| 3 | 4 | 31 | output 4, advance Brutus |
| 4 | 11 | 31 | output 11, advance Brutus |
| 5 | 31 | 31 | equal: output 31 once, advance both |
| 6 | 45 | 54 | output 45, advance Brutus |
| 7 | 173 | 54 | output 54, advance Calpurnia |
| 8 | 173 | 101 | output 101; Calpurnia is exhausted |
| | | | copy the rest of Brutus: 173, 174 |

The result is `1, 2, 4, 11, 31, 45, 54, 101, 173, 174`. The comparisons are the same eight as for AND, but the copying step means every posting of both lists is touched. The cost is again $O(x + y)$, and unlike an intersection the result can be as long as both inputs combined, $x + y$ when the lists share nothing.

**AND NOT (difference).** For `Brutus AND NOT Calpurnia`, output the docIDs of the first list that do not appear in the second:

| Step | Brutus | Calpurnia | Action |
|---|---|---|---|
| 1 | 1 | 2 | 1 < 2: output 1, advance Brutus |
| 2 | 2 | 2 | equal: drop 2, advance both |
| 3 | 4 | 31 | output 4, advance Brutus |
| 4 | 11 | 31 | output 11, advance Brutus |
| 5 | 31 | 31 | equal: drop 31, advance both |
| 6 | 45 | 54 | output 45, advance Brutus |
| 7 | 173 | 54 | 173 > 54: advance Calpurnia |
| 8 | 173 | 101 | advance Calpurnia; Calpurnia is exhausted |
| | | | copy the rest of Brutus: 173, 174 |

The result is `1, 4, 11, 45, 173, 174`, again in $O(x + y)$.

**Example (difference is not symmetric).** AND and OR give the same result whichever list comes first, but `Calpurnia AND NOT Brutus` does not give the result of `Brutus AND NOT Calpurnia`. It returns `54, 101`, the *Calpurnia* docIDs missing from *Brutus*, after the same eight comparisons. In the trace above, 54 is passed over without being output, because it is found only in the list being subtracted.

### Why a NOT outside AND NOT costs the whole collection

`Brutus OR NOT Calpurnia` matches every document that contains *Brutus* or lacks *Calpurnia*, which is nearly the entire collection. Computing it requires the complement of *Calpurnia*'s list: every document in the collection except a few. Its cost is therefore proportional to the collection size $N$, not to the lengths of the postings lists, and a NOT on its own has the same cost. A system can evaluate NOT in time proportional to the lists only as part of AND NOT, and it may choose to reject or warn about queries whose result is dominated by a complement. A standalone NOT is computed by subtracting from a list of all documents. This site's own search box does so for every NOT in a Boolean query, even under AND: the evaluator in `app/search.py` forms the complement against the set of all pages, and combines sets with Python's set operations rather than with merges ([[how-this-search-works|How This Search Works]]). At the size of the site's collection the complement is cheap.

## Queries of more than two terms

A query `A AND B AND C` can be evaluated as a sequence of pairwise intersections: intersect two lists, then intersect the result with the third, and so on. It can also be evaluated with all the lists open at once. The two strategies differ in what they store and in what each step must be able to do.

### Pairwise, shortest list first

The order of the pairwise steps is free, since intersection is associative and commutative. Manning, Raghavan and Schütze (2008, §1.3, pp. 11–12, Figure 1.7) call it the standard heuristic to process the terms in order of increasing document frequency, that is, shortest list first. Their reason is a guarantee about sizes: an intersection is never longer than its shorter input, so once the shortest list has taken part, every intermediate result is at most as long as that list, and the system is "therefore likely to do the least amount of total work" (p. 12). They give the cost of a two-list merge as an upper bound, $O(x + y)$ operations, and the complexity of querying as a whole as $\Theta(N)$ in the number of documents: an index gains "just a constant" over a linear scan, "but in practice the constant is huge" (p. 11). They give no lower bound on comparisons in terms of $x$ and $y$; one is proved below, in the section on how few comparisons any method can use.

The textbook's own three-term example is `Brutus AND Caesar AND Calpurnia`. Its figure shows the first eight postings of *Caesar*, and we take them as the whole list:

```text
Brutus     1, 2, 4, 11, 31, 45, 173, 174
Caesar     1, 2, 4, 5, 6, 16, 57, 132
Calpurnia  2, 31, 54, 101
```

Only document 2 is in all three. *Calpurnia* is the shortest list, and *Brutus* and *Caesar* tie at eight postings, so the rule allows two plans. The table gives every plan, with the comparisons of each merge:

| Plan | First merge | Intermediate result | Second merge | Total |
|---|---|---|---|---|
| (Calpurnia AND Brutus) AND Caesar | 8 | 2, 31 | 7 | 15 |
| (Calpurnia AND Caesar) AND Brutus | 10 | 2 | 2 | 12 |
| (Brutus AND Caesar) AND Calpurnia | 11 | 1, 2, 4 | 3 | 14 |

The first row's second merge, of `2, 31` with *Caesar*, runs as follows. 1 < 2, advance *Caesar*. 2 = 2, output 2. Then *Caesar*'s 4, 5, 6 and 16 are each smaller than 31, four more comparisons. Finally 57 > 31 advances the intermediate list past its end. That is 7 comparisons.

On lists this short the totals say little: the two plans the rule allows cost 12 and 15, and the plan it forbids costs 14. What the rule guarantees is the size of the intermediate result, at most 4 here whichever long list comes second. That guarantee pays when the lists are long and the second step can search instead of scan. Manning, Raghavan and Schütze (2008, p. 12) note that the intermediate result can be kept in memory while the other list is read, and that it is "in many cases ... orders of magnitude shorter". [[boolean-query-optimization|Optimizing Boolean Queries]] bounds and measures the plans on long lists, and gives a query on which shortest first is not the cheapest plan.

### All lists at once, advancing to a candidate

The all-at-once method evaluates every list together and never stores an intermediate result. It keeps one candidate docID and asks each list in turn for its first docID at or after the candidate. The only operation a list must offer is that one, **advance to** a target docID.

1. Take the first docID of the shortest list as the candidate. One list now agrees on it.
2. Go to the next list, cycling through the lists in order of length, and advance it to its first docID at or after the candidate.
3. If that docID equals the candidate, one more list agrees. When all the lists agree, output the candidate, move the current list one entry forward, and take the docID there as the new candidate.
4. If that docID is larger, it becomes the new candidate, and only the current list agrees on it. No docID in between can be in the intersection, because the current list has none.
5. Stop when any list runs out.

On the three lists, in the order *Calpurnia*, *Brutus*, *Caesar*:

| Call | List | Advance to | Entries passed | Lands on | Outcome |
|---|---|---|---|---|---|
| | Calpurnia | | | 2 | first candidate: 2 |
| 1 | Brutus | 2 | 1 | 2 | two lists agree |
| 2 | Caesar | 2 | 1 | 2 | all agree: output 2; next *Caesar* entry, 4, is the candidate |
| 3 | Calpurnia | 4 | 2 | 31 | new candidate 31 |
| 4 | Brutus | 31 | 2, 4, 11 | 31 | two lists agree |
| 5 | Caesar | 31 | 4, 5, 6, 16 | 57 | new candidate 57 |
| 6 | Calpurnia | 57 | 31, 54 | 101 | new candidate 101 |
| 7 | Brutus | 101 | 31, 45 | 173 | new candidate 173 |
| 8 | Caesar | 173 | 57, 132 | end of list | stop |

Eight calls return the answer, document 2. Document 31 came within one list of matching: *Calpurnia* and *Brutus* agreed on it, and *Caesar* jumped past it to 57. The trace is produced by `intersect_many` in the script, which also checks the method against a set intersection on 300 random groups of lists.

The cost of the method is the cost of its advance calls, and the method does not fix how a call is carried out. A call can step through the entries it passes, as the table shows, or it can use the binary and galloping searches below, or [[skip-pointers|skip pointers]]. Each call hands the next list a target at least as large as the last, so every list is read front to back once. Demaine, López-Ortiz and Munro (2000, §5.1) give an algorithm of this shape for $k$ sorted sets: it holds one candidate, which they call the eliminator, gallops through the sets toward it, and outputs it when all $k$ sets contain it.

This is also the form used by **document-at-a-time** query processing in ranked systems, where each candidate document is scored completely before moving to the next. [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] keeps one cursor per list in the same way and adds score upper bounds, so that a cursor can be advanced past documents that cannot reach the top $k$.

## Searching instead of scanning when one list is much shorter

The merge examines every posting of both lists in the worst case, which is wasteful when one list is short and the other long, for example a rare term with 4 postings and a common term with a million. Almost all of the long list's postings are passed over without matching anything. When the long list allows a jump to any of its positions, the short list can look up its few docIDs instead.

### Binary search for each docID of the short list

The alternative is to search instead of scan: for each posting of the short list, search for its docID in the long list. Manning, Raghavan and Schütze (2008, §1.3, p. 13) suggest exactly this when the lengths differ greatly, as a sequence of binary searches in the long list. A binary search halves the range it is looking in with every probe; [[inverted-index|The Inverted Index]] proves that over $n$ entries it needs at most $\lfloor \log_2 n \rfloor + 1$ steps. The search used here looks for the first docID at least as large as its target and never stops early, so over a range of $n$ entries it makes $\lfloor \log_2 n \rfloor$ or $\lfloor \log_2 n \rfloor + 1$ probes, as the script confirms for every $n$ up to 69. Each search covers at most the whole list, so the intersection makes at most $x(\log_2 y + 1)$ probes of the long list, which is $O(x \log y)$. A probe is a docID comparison, and each search ends with one more, the test of whether the entry it found equals its target.

For $x = 4$ and $y = 1{,}000{,}000$, each search makes at most $\lfloor \log_2 10^6 \rfloor + 1 = 20$ probes, so the intersection makes at most 80 probes, or 84 docID comparisons with the four equality tests, instead of up to a million. Each search can begin where the previous one ended, since the short list is sorted too, which trims the range a little.

### Galloping search

Binary search spends the same $\log_2$ of the remaining list on every lookup, even when the next match is only a few entries ahead. **Galloping**, or exponential search, starts from the current position and probes the entries 0, 1, 3, 7, 15, and so on positions ahead, doubling its reach each time, until it finds a docID at least as large as the target. It then performs a binary search between its last two probes.

Lemire, Boytsov and Kurz (2016, §6) trace galloping, which they also call exponential search, to Bentley and Yao (1976), who posed the problem of searching an ordered table of unbounded size (§1), and listed among its uses searching an extremely large table at a cost that depends on the item's distance from the front. Their algorithm B1 uses what they call the "gambler's strategy" of doubling successive guesses to find an upper bound and then binary-searches below it, and finds the answer $n$ places along in $2\lfloor \log_2 n \rfloor + 1$ comparisons (§2). They went further: the doubling phase is itself a search, so it can be done by binary search, and nesting this repeatedly gives algorithms B2, B3 and so on. Their algorithm U first chooses how deep to nest and then runs that search, and their lower bound shows U to be very nearly optimal (§§2–3 and abstract). The version on this page probes slightly different positions from B1, and its bound is derived next.

**The bound for one search.** Let the target's place be $\delta$ entries ahead of the current position. The doubling phase stops at its first probe $2^k - 1$ entries ahead with $2^k - 1 \ge \delta$, that is, at $k = \lceil \log_2(\delta + 1) \rceil$, after $k + 1$ probes. The binary search then covers the $2^{k-1} - 1$ entries strictly between the last two probes, and needs at most $k - 1$ probes. One search therefore costs at most $2k$ probes when $\delta \ge 1$ and one probe when $\delta = 0$:

$$\text{probes for one target} \;\le\; \max\bigl(1,\; 2 \lceil \log_2(\delta + 1) \rceil\bigr) \;\le\; 2\log_2(\delta + 1) + 2.$$

The script checks this bound for every $\delta$ up to 3,000.

**The bound for the whole intersection.** Now add up the $x$ searches. Write $\delta_i$ for the distance the $i$-th search covers. Each search starts where the previous one ended, so the distances add up to at most the length of the long list: $\delta_1 + \dots + \delta_x \le y$. The logarithm is concave, so the average of the logarithms is at most the logarithm of the average (Jensen's inequality, proved in [[probability-inequalities|Probability Inequalities]]):

$$\sum_{i=1}^{x} \log_2(\delta_i + 1) \;\le\; x \log_2\!\left(\frac{1}{x}\sum_{i=1}^{x} (\delta_i + 1)\right) \;\le\; x \log_2\!\left(1 + \frac{y}{x}\right).$$

The whole intersection therefore makes at most

$$2x \log_2\!\left(1 + \frac{y}{x}\right) + 2x$$

probes of the long list, whatever the lists contain. With the equality test that ends each search, at most $x$ of them, the bound on all docID comparisons is $2x \log_2(1 + y/x) + 3x$. In words: each docID of the short list costs galloping about twice the logarithm of the average distance between targets, $y/x$, plus a constant. Jensen's inequality is tight when all the $\delta_i$ are equal, so the logarithmic term $2x \log_2(1 + y/x)$ is approached when the short list's docIDs are spread evenly through the long list, about $y/x$ entries apart. For $y$ much larger than $x$ the bound on probes is close to

$$2x \log_2 \frac{y}{x}.$$

When the targets are bunched, most $\delta_i$ are small and the cost is far below the bound. Galloping therefore adapts to how the two lists interleave: it costs little when matches are close together and, by Bentley and Yao's count, about twice a binary search of a gap of $y/x$ entries when they are far apart.

Demaine, López-Ortiz and Munro (2000) made that adaptivity the measure. Their work is motivated by Boolean queries in text databases, where they report that "the average word from user query logs matches approximately a million documents on the AltaVista web search engine", and where they expect the references to a term in news articles to cluster in a few short periods (§1). Two sets of $n$ elements that interleave perfectly need at least on the order of $n$ comparisons; if all of one set is known to fall between two consecutive elements of the other, the problem reduces to a search of about $\log_2 n$ comparisons (§1). They define the difficulty of an instance by an information-theoretic bound, the length of the shortest encoding of a proof that an answer is correct, made of a set cost, a few bits per comparison, and a gap cost, the sum of the logarithms of the gaps between compared elements except the largest gap in each set (§3). Their galloping algorithm intersects $k$ sorted sets in at most $8kG$ comparisons, where $G$ is that gap cost (§5.1, Corollary 5.2), and they prove lower bounds that match it (§§4 and 7).

Baeza-Yates (2004, abstract) gives a different algorithm for two sorted sequences, related to merging and to the multiple-searching problem, whose worst case "nicely adapts to the smallest list size" and which on average makes fewer comparisons than the total number of elements when one list is a constant multiple of the other; he applies it to query processing in web search engines.

On the small example, searching for each *Calpurnia* docID in *Brutus*:

| Target | Binary search probes | Galloping probes | Found? |
|---|---|---|---|
| 2 | 31, 4, 2, 1 | 1, 2 | yes |
| 31 | 45, 11, 31 | 4, 11, 45, 31 | yes |
| 54 | 173, 45 | 45, 173 | no |
| 101 | 174, 173 | 173 | no |
| total | 11 | 9 | |

The totals count probes of the long list. One equality test per target adds 4 to each, for 15 and 13 docID comparisons. The binary search for 2 probes 31, 4 and 2, and then 1 as well, because it keeps halving its range until the range is empty and does not stop early when a probe happens to equal the target. The galloping search for 31 starts at 4, where the search for 2 left off.

Both use more comparisons than the 8 of the merge. With lists of similar length there is nothing to skip, and searching only adds overhead. Searching pays off when the length ratio is large, and the experiment below finds how large.

### Measuring the three methods on random docIDs

The site's experiment measures where each method wins, in comparisons. A list of $x = 100$ random docIDs is intersected with lists of $y = 100$ to $y = 1{,}000{,}000$ random docIDs, drawn uniformly from a collection of ten million. The counts are docID comparisons: one per step of the merge, and one per probe of the long list for the two searches. The searches also need one test per short-list docID of whether the entry found equals it. Those 100 tests are left out, and they would add 100 to every search count. Each point is the median of 30 seeded runs, with the interquartile range shaded, though the bands are too narrow to see at most points.

{{figure: merge-vs-search.svg | Comparisons to intersect 100 docIDs with a longer list (for the two searches, probes of the long list), on log scales. Notice that the merge grows in step with the long list and reaches about a million, while binary and galloping search grow only logarithmically and stay below 3,000. At the left edge, with equal lengths, galloping matches the merge and binary search costs about three times as much.}}

The medians at five of the lengths:

| $y$ | Merge | Binary search | Galloping |
|---|---|---|---|
| 100 | 199 | 571 | 211 |
| 1,000 | 1,091 | 876 | 640 |
| 10,000 | 10,022 | 1,202 | 1,256 |
| 100,000 | 99,429 | 1,530 | 1,922 |
| 1,000,000 | 994,616 | 1,860 | 2,588 |

The searches overtake the merge once the long list is a few times the short one. At $y = 300$ the script's medians are 398 for the merge, 718 for binary search and 374 for galloping. In this experiment galloping is therefore ahead of the merge from a ratio of about 3, and binary search from a ratio between 3 and 10.

The medians follow the formulas:

- The merge makes close to $x + y$ comparisons. It makes slightly fewer, 0.5 to 1.1 percent fewer in the medians for $y$ from 1,000 up, because it stops when the short list runs out, a little before the end of the long one.
- Binary search makes about $x \log_2 (y/e)$ probes, since each search covers only the part of the long list that remains. With the targets spread evenly, the search for the target a fraction $u$ of the way through the short list covers about $y(1 - u)$ entries and costs about $\log_2 y + \log_2(1 - u)$. The average of $\log_2(1 - u)$ over $u$ from 0 to 1 is $\int_0^1 \log_2(1 - u)\, du = -1/\ln 2 \approx -1.44$, so the total is about $x \log_2(y / e)$ probes for searches that each start where the previous one ended, taking a search of $n$ entries to cost about $\log_2 n$ probes. For $y = 10^{6}$, that is $100 \times \log_2 367{,}879 \approx 1{,}849$, against a measured 1,860.
- Galloping makes about $2x \log_2(y/x)$ probes, close to the bound derived above, because random docIDs are spread nearly evenly. For $y = 10^{6}$, that is $200 \times \log_2 10{,}000 \approx 2{,}658$, and the proved bound on probes, $2x\log_2(1 + y/x) + 2x$, is 2,858. All 30 runs stay below the bound.

Galloping is never far from the better of the other two, as the table shows at both ends. Uniform random docIDs come close to galloping's worst case, because they spread the targets nearly evenly, the case in which its bound is approached; when matches cluster, galloping's short searches make it cheaper than binary search.

Comparison counts are not running times, and published timings on real collections add what this experiment cannot. Lemire, Boytsov and Kurz (2016, §2) review them. In their account, Barbay, López-Ortiz, Lu and Salinger found Baeza-Yates' algorithm about 30 percent faster than pairwise intersection, shortest first, with galloping (Set-vs-Set, or SvS, in Lemire and colleagues' terms) on synthetic, uniformly distributed data, but on real data such as the TREC GOV2 collection SvS with galloping beat most alternatives by a wide margin, about twice as fast in their example. Lemire and colleagues report that Ding and König, in a search-engine setting, found SvS with galloping competitive, a merge faster in some instances, and Baeza-Yates' algorithm and the adaptive algorithm of Demaine and colleagues slower; their own method, RanGroup, was 10 to 30 percent faster, though it works on a structure that splits the data randomly into small chunks rather than on sorted lists. By Lemire and colleagues' account, Culpepper and Moffat (2010) found SvS with galloping the fastest, with their own max algorithm also fast. In Barbay and colleagues' comparison, then, the ranking on uniform data did not carry over to real postings. The order of the docIDs matters too: Lemire, Boytsov and Kurz (2016) found their intersections of uncompressed lists 1.4 to 2 times faster on a version of GOV2 with its documents sorted by URL, in which they expect most gaps between docIDs to be small, than on the original order, with a more uniform distribution of gaps (§§7.3 and 7.6).

### How few comparisons any method can use

The measurements compare three methods with each other, and they leave open whether a fourth could do much better. It cannot: no method that learns about docIDs only by comparing them can intersect a list of $x$ docIDs with a list of $y \ge x$ using fewer than

$$\log_3 \binom{y}{x} \;\ge\; x \log_3 \frac{y}{x}$$

comparisons in the worst case. The idea: on inputs where the short list lies entirely inside the long list, a correct method must have seen each docID of the short list equal to some entry of the long list, and for each of the $\binom{y}{x}$ ways the short list can sit inside the long one the equalities seen are different, so the decision tree needs that many leaves.

**The formal version.** Count a comparison of two docIDs as one step with three possible outcomes: smaller, equal, larger. A deterministic method is then a decision tree. Each node compares two docIDs, the outcome chooses one of at most three branches, and each leaf reports an answer (it reports which entries of the short list are in the intersection, since the method knows the docIDs only through comparisons). If the method never makes more than $c$ comparisons, the tree has at most $3^c$ leaves.

Fix the long list as the even docIDs $2, 4, \dots, 2y$, and let the short list be any $x$ of them. There are $\binom{y}{x}$ such inputs. We show that no two of them reach the same leaf, so $3^c \ge \binom{y}{x}$.

Take one of these inputs, with short list $S$, and the leaf it reaches. Let $a$ be any docID of the short list. Suppose no comparison on the way to the leaf found $a$ equal to an entry of the long list. Change the input by replacing $a$ with the odd number $a + 1$. Both lists are still sorted lists of distinct docIDs. Every comparison on the path gives the same outcome as before. A comparison of $a$ with a different even number $b$ gave *smaller* or *larger*, and $a + 1$ is on the same side of $b$ as $a$ is, because $b$ differs from $a$ by at least 2. The comparison of $a$ with the long list's own entry $a$ was never made, by assumption. So the changed input reaches the same leaf and gets the same answer. But its correct answer is different: $a + 1$ is in the short list and not in the long one, so that entry of the short list has left the intersection. The method would be wrong on one of the two inputs. So on the way to the leaf, every docID of the short list was found equal to an entry of the long list. The path to the leaf thereby identifies the $x$ entries of the long list that make up $S$. Two inputs with different $S$ cannot follow the same path, and so reach different leaves. $\blacksquare$

For the second inequality, write $\binom{y}{x} = \frac{y}{x} \cdot \frac{y-1}{x-1} \cdots \frac{y-x+1}{1}$. Each factor $\frac{y - j}{x - j}$ is at least $\frac{y}{x}$ because $y \ge x$, so $\binom{y}{x} \ge (y/x)^x$.

The bound counts arrangements, the ways one list can sit inside the other; the lengths enter only through that count. Counting the outcomes a method must tell apart is a classical technique. Applied to merging two sorted lists, where the $\binom{x + y}{x}$ ways of interleaving them must be told apart by two-way comparisons, it gives the lower bound $\log_2 \binom{x + y}{x}$. Hwang and Lin (1972, abstract) present a merging algorithm that needs substantially fewer comparisons than the usual tape merge and derive bounds on its distance from the information-theoretic lower bounds. The measure of difficulty of Demaine, López-Ortiz and Munro (2000, §3), described with galloping above, is an information-theoretic bound of the same kind taken for each instance separately.

On this page's numbers:

| Lengths | $\binom{y}{x}$ | $\log_3 \binom{y}{x}$ | $x \log_3 (y/x)$ |
|---|---|---|---|
| $x = 4$, $y = 8$ | 70 | 3.87 | 2.52 |
| $x = 100$, $y = 10^6$ | about $10^{442}$ | 926 | 838 |

For lengths 4 and 8 the bound says at least 4 comparisons, since $\binom{8}{4} = 70 > 3^3$. For $x = 100$ and $y = 10^6$, the experiment measured medians of 1,860 probes for binary search and 2,588 for galloping. They have to be completed before they are compared with the bound, because the script's counts for the two searches are probes of the long list and leave out one final test per target, 100 tests in all. With the 100 tests, binary search is at 1,960 docID comparisons, 2.1 times the bound, and galloping at 2,688, 2.9 times. The bound is a worst case over all inputs of those lengths, and the measured lists are random ones, so the comparison is indicative only. What it settles is the shape of the cost. When $x$ is much smaller than $y$, about $x \log(y/x)$ comparisons are necessary, galloping's $2x\log_2(1 + y/x) + 3x$ is within a constant factor of that, and the merge's $x + y$ is not.

### Searching a compressed list

Binary and galloping search need to reach any position of the long list directly. Manning, Raghavan and Schütze (2008, §2.3, p. 36) ask whether intersection can usually be done in less than linear time, and answer that it can "if the index isn't changing too fast", with skip pointers. Two practical points limit direct access. Postings are usually [[index-compression|compressed]] as sequences of gaps, which must be decoded in order, so an arbitrary position cannot be reached without decoding what comes before it; Manning, Raghavan and Schütze (2008, §1.3, p. 13) note that the alternatives to the merge are difficult to combine with compression, and that the merge remains necessary when both terms of a query are very common. And lists stored on disk are cheapest to read in long sequential runs.

[[skip-pointers|Skip Pointers]] establishes how a list read in order can still let an intersection jump ahead, by storing at intervals the docID and position needed to resume decoding. Some modern codes build this access into the layout itself: [[modern-postings-compression|Modern Postings Compression]] traces how the upper bits of the Elias–Fano representation find the first docID at least as large as a target, the operation called NextGEQ, which is the "advance to" of the all-at-once intersection. Culpepper and Moffat (2010, abstract) explore the tension between compressed representations and random-access intersection, and propose a hybrid that is both compact and faster for conjunctive queries than uncompressed lists. The hybrid, which Lemire, Boytsov and Kurz (2016, §1) call HYB+M2, stores the longest lists as bitmaps and compresses the short ones, intersects the short lists first and then checks the bitmaps.

## Costs of the operations compared

The table collects the costs derived above, for lists of lengths $x \le y$ in a collection of $N$ documents.

| Operation | Algorithm | Cost |
|---|---|---|
| AND | Linear merge | $O(x + y)$ |
| AND, one list much shorter | Binary search into the longer list | $O(x \log y)$ |
| AND, adaptive | Galloping search into the longer list | at most $2x \log_2(1 + y/x) + 2x$ probes of the long list, plus one equality test per target: $2x \log_2(1 + y/x) + 3x$ comparisons |
| AND, any method using comparisons | (lower bound) | at least $\log_3 \binom{y}{x} \ge x \log_3(y/x)$ comparisons in the worst case |
| AND of several lists | Pairwise, shortest first, or all at once by advance calls | every intermediate result at most the shortest list |
| OR | Linear merge, output everything | $O(x + y)$ |
| AND NOT | Linear merge, output first-list-only docIDs | $O(x + y)$ |
| NOT, OR NOT | Complement against all documents | $O(N)$ |

For two lists the measurements suggest a rule: merge when $y/x$ is below about 3, and gallop into the longer list otherwise. The crossover of about 3 was measured in comparisons for $x = 100$ uniformly random docIDs; clustered lists favor galloping further. For three or more lists, order them by length (the document frequencies in the dictionary give the lengths before any list is read), and either intersect pairwise from the shortest or advance every list to a common candidate.

## Terms used on this page

- **DocID**: the number that identifies a document; postings lists are sorted by it.
- **Postings list**: the sorted list of docIDs of the documents that contain a term ([[inverted-index|The Inverted Index]]).
- **Merge**: intersection, union or difference of two sorted lists by advancing a pointer in each.
- **Comparison**: one three-way comparison of two docIDs (smaller, equal or larger), as counted on this page.
- **Probe**: one comparison of a target docID with an entry of the long list during a binary or galloping search.
- **Galloping search** (exponential search): probing 0, 1, 3, 7, ... positions ahead until a docID at least as large as the target is found, then binary search between the last two probes.
- **Advance to** (NextGEQ): moving a list to its first docID at or after a target.
- **Candidate**: in the all-at-once method, the docID every list is asked to advance to; Demaine, López-Ortiz and Munro call it the eliminator.
- **SvS** (Set-vs-Set): intersecting lists two by two, starting from the two shortest.
- **Document-at-a-time**: evaluation that finishes each candidate document before moving to the next.
- **Gap cost**: in Demaine, López-Ortiz and Munro's measure, the sum of the logarithms of the gaps between compared elements, except the largest gap in each set.

## Worked problems

Problems 1, 2 and 3 are adapted from Manning, Raghavan and Schütze (2008), Exercises 1.4, 1.11 and 1.5 (pp. 13–14), restated in our own words with new lists: *Cassius* and *Portia* for Problems 1 and 2, and a new query on the six plays for Problem 3. Problem 4 is the site's own. The script checks every count.

**Problem 1 (adapted from Exercise 1.4).** Let $x$ and $y$ be the lengths of the postings lists of *Cassius*, `2, 5, 9, 16, 23, 38, 61, 140, 152`, and *Portia*, `2, 3, 9, 16, 47, 88`. Can (a) `Cassius AND NOT Portia` and (b) `Cassius OR NOT Portia` still be evaluated in time $O(x + y)$? If not, what can be achieved?

*Solution.* (a) Yes. The difference merge walks both lists once. Its loop advances the pointers as the intersection's does, so the upper bound proved for the merge applies to it unchanged: at most $x + y - 1$ comparisons. The copying step at the end touches at most $x$ further postings, and the result has at most $x$ postings.

(b) No. The result contains every document that lacks *Portia*. In a collection of $N$ documents that is at least $N - y$ documents, and writing the result down already takes that many steps, however it is computed. What can be achieved is time $O(N)$: walk the docIDs from 1 to $N$ with a pointer in each list, and output a docID unless it is in *Portia* and not in *Cassius*. With these lists, the documents left out are those in *Portia* but not in *Cassius*, which are 3, 47 and 88. The result has $N - 3$ documents, whatever $N$ is.

**Problem 2 (adapted from Exercise 1.11).** How should the query `x AND NOT y` be evaluated? Why is the naive evaluation expensive? Write out a merge algorithm that evaluates it efficiently, and run it on `Cassius AND NOT Portia`.

*Solution.* The naive evaluation follows the query's shape. It computes `NOT y` first, as a list of every document that lacks $y$, and then intersects that list with $x$. The complement has $N - \mathit{df}_y$ postings, close to the whole collection for most terms, so the cost is proportional to $N$ although the answer has at most $\mathit{df}_x$ postings.

The efficient evaluation never forms the complement. It walks the two lists together and keeps a docID of $x$ exactly when the walk shows that $y$ does not have it:

```python
def and_not(p1, p2):
    i = j = 0
    answer = []
    while i < len(p1) and j < len(p2):
        if p1[i] == p2[j]:        # in both: drop it
            i += 1
            j += 1
        elif p1[i] < p2[j]:       # p2 has passed it: keep it
            answer.append(p1[i])
            i += 1
        else:                     # p2 is behind: catch up
            j += 1
    return answer + p1[i:]        # p2 is used up: the rest of p1 survives
```

The middle branch is correct for the reason the intersection is. If `p1[i]` is smaller than `p2[j]`, every docID still ahead in `p2` is larger, and every one already passed was smaller or was matched, so `p1[i]` is not in `p2`. On *Cassius* `2, 5, 9, 16, 23, 38, 61, 140, 152` and *Portia* `2, 3, 9, 16, 47, 88`, the walk uses all three branches and ends with the copy:

| Step | Cassius | Portia | Action |
|---|---|---|---|
| 1 | 2 | 2 | equal: drop 2, advance both |
| 2 | 5 | 3 | 5 > 3: advance Portia |
| 3 | 5 | 9 | 5 < 9: output 5, advance Cassius |
| 4 | 9 | 9 | equal: drop 9, advance both |
| 5 | 16 | 16 | equal: drop 16, advance both |
| 6 | 23 | 47 | output 23, advance Cassius |
| 7 | 38 | 47 | output 38, advance Cassius |
| 8 | 61 | 47 | advance Portia |
| 9 | 61 | 88 | output 61, advance Cassius |
| 10 | 140 | 88 | advance Portia; Portia is exhausted |
| | | | copy the rest of Cassius: 140, 152 |

The result is `5, 23, 38, 61, 140, 152`, after 10 comparisons, within the bound $9 + 6 - 1 = 14$. The copy at the end adds 140 and 152 without comparing them: once *Portia* is used up, nothing remains that could remove them.

**Problem 3 (adapted from Exercise 1.5).** Extend the merge to arbitrary Boolean queries, taking `(Antony OR Brutus) AND NOT (Calpurnia OR Cleopatra)` as the example. What is its time complexity? Is it always linear, and linear in what?

*Solution.* Evaluate the query tree, which [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] builds from the query string, from the leaves up, with one merge per operator: the union merge for OR, the intersection merge for AND, and the difference merge for AND NOT. Each merge reads sorted lists and writes a sorted list, so its output can feed the next merge.

Take the six plays of [[boolean-model|The Boolean Retrieval Model]] with docIDs 1 to 6 in the order of the incidence matrix. The postings are *Antony* `1, 2, 6`, *Brutus* `1, 2, 4`, *Calpurnia* `2` and *Cleopatra* `1`.

| Operation | Inputs | Result | Comparisons |
|---|---|---|---|
| Antony OR Brutus | `1, 2, 6` and `1, 2, 4` | `1, 2, 4, 6` | 3 |
| Calpurnia OR Cleopatra | `2` and `1` | `1, 2` | 1 |
| AND NOT | `1, 2, 4, 6` and `1, 2` | `4, 6` | 2 |

The answer is documents 4 and 6, *Hamlet* and *Macbeth*. The three merges make 6 comparisons, and the four lists hold 8 postings. The last merge stops after two comparisons, when `1, 2` runs out, and copies 4 and 6 without comparing them.

For the complexity, let $L$ be the total length of the postings lists of the query's terms, counting a term once for each time it appears. A merge costs at most the sum of the lengths of its two inputs. The result of an OR is at most as long as its inputs together, and the result of an AND or an AND NOT is no longer than its first input. By induction up the tree, the output of every node is therefore at most as long as all the leaf lists below it together, which is at most $L$. A query with $q$ operators then costs at most $q$ merges of at most $2L$ postings each, so the time is $O(qL)$: linear in the total length of the postings involved, for a query of fixed size.

It is linear in the lists, not in the collection, only as long as every NOT sits directly under an AND, where it becomes a difference. A NOT anywhere else, as in Problem 1(b), needs a complement and costs $O(N)$. Within those limits the work can still be reduced, by choosing the order of the operations ([[boolean-query-optimization|Optimizing Boolean Queries]]) and by searching or skipping in the long lists instead of scanning them.

**Problem 4.** Take the long list `2, 4, ..., 18` of $y = 9$ docIDs, and short lists of $x = 2$ docIDs. By the lower bound proved on this page, how many three-way comparisons must an intersection method make in the worst case? How many docID comparisons does the merge make on the short list `16, 18`, and how many does galloping search make?

*Solution.* The bound is $\log_3 \binom{9}{2} = \log_3 36 \approx 3.26$, so at least 4 comparisons, since $3^3 = 27 < 36$.

The merge compares 16 with 2, 4, 6, 8, 10, 12 and 14, advancing the long list each time. It then finds 16 = 16 and 18 = 18. That is 9 comparisons, more than twice the bound.

Galloping search for 16 probes the entries 0, 1, 3 and 7 positions ahead, which hold 2, 4, 8 and 16. The last is not smaller than 16, so the doubling stops after 4 probes. The binary search then covers the three entries between the last two probes, 10, 12 and 14. It probes 12 and then 14, both smaller than 16, and so settles on 16: 6 probes in all, which is $2\lceil \log_2(7 + 1) \rceil$ for a target $\delta = 7$ entries ahead. The search for 18 starts at the next entry, which is 18 itself: 1 probe. Galloping makes 7 probes of the long list. With the test of each found docID against its target, two more, it makes 9 docID comparisons, the same as the merge on this input. A galloping search that used three-way probes and stopped at an equal docID would need only $4 + 1 = 5$: the fourth probe for 16 and the first for 18 land on the targets. The bound of 4 holds under any of these counts.

## How the lists interleave sets the cost of an intersection

Sorted lists can be intersected in one pass by advancing the pointer at the smaller docID, and the same walk computes OR and AND NOT; only a complement escapes it, at a cost proportional to the whole collection. Beyond that walk, one fact about cost runs through every method: within the bounds that the lengths set, the work an intersection does is decided by how the two lists interleave. The merge's count ran from 4 to 11 on lists of the same two lengths. Galloping pays the logarithm of each gap it crosses, so bunched matches cost little and evenly spread ones cost most. The lower bound comes from counting the ways one list can sit inside the other, and Demaine, López-Ortiz and Munro measure each instance's difficulty by a count of the same kind; "the theme of this work", they write, "is the exploitation of nonuniformity in data" (2000, §7). In published timings, a ranking of methods measured on uniform data did not hold on a real collection, and the same intersections ran faster when the documents were sorted by URL, an order in which most gaps are expected to be small. The merge reads both lists up to where the shorter one ends, so on most arrangements it pays for the length of the longer list. Galloping pays one probe or more per short-list docID and then about twice the logarithm of each gap it crosses, which is why searching wins when one list is short.

Several pages take the subject further. [[skip-pointers|Skip Pointers]] establishes how a list that must be read in order, as compressed lists are, can still let an intersection jump ahead, and derives where to place the jumps. [[boolean-query-optimization|Optimizing Boolean Queries]] bounds and measures the order in which several lists are combined, and shows that shortest first is a heuristic. [[phrase-queries|Phrase and Proximity Queries]] extends the merge to word positions. [[modern-postings-compression|Modern Postings Compression]] gives codes in which "advance to" is built into the layout, and [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] adds score bounds to the cursors of the all-at-once method.

## In Python

Galloping needs one operation on the long list, the "advance to" of the all-at-once method: the first position at or after a given one that holds a docID at least as large as a target. In Python, with the probes 0, 1, 3, 7, ... positions ahead used on this page:

```python
def next_geq(lst, lo, target):
    """First index k >= lo with lst[k] >= target, or len(lst) if there is none."""
    step = 1
    hi = lo
    while hi < len(lst) and lst[hi] < target:   # doubling phase
        lo = hi + 1
        hi = hi + step
        step *= 2
    hi = min(hi, len(lst))
    while lo < hi:                              # binary search in lst[lo:hi]
        mid = (lo + hi) // 2
        if lst[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def gallop_intersect(short, long):
    answer, pos = [], 0
    for d in short:
        pos = next_geq(long, pos, d)
        if pos == len(long):
            break
        if long[pos] == d:
            answer.append(d)
            pos += 1
    return answer
```

`gallop_intersect([2, 31, 54, 101], [1, 2, 4, 11, 31, 45, 173, 174])` returns `[2, 31]`. Replacing the call to `next_geq` with a binary search over `long[pos:]` gives the binary-search method. The script `tools/experiments/boolean/postings_intersection.py` checks these two functions against a set intersection and contains the counting versions used for the measurements (`search_and`) and the all-at-once method (`intersect_many`). On compressed lists the same `next_geq` interface is provided by [[skip-pointers|skip pointers]] or by the block structure of the code.

## References

- Baeza-Yates, R. (2004). A fast set intersection algorithm for sorted sequences. In *Combinatorial Pattern Matching (CPM 2004)*, Lecture Notes in Computer Science 3109, 400–408. Springer. Abstract only.
- Barbay, J., López-Ortiz, A., Lu, T., and Salinger, A. (2010). An experimental investigation of set intersection algorithms for text searching. *ACM Journal of Experimental Algorithmics*, 14, article 3.7. Cited from Lemire, Boytsov and Kurz (2016).
- Bentley, J. L., and Yao, A. C.-C. (1976). An almost optimal algorithm for unbounded searching. *Information Processing Letters*, 5(3), 82–87. Stanford Linear Accelerator Center preprint (November 1975); section numbers follow it.
- Culpepper, J. S., and Moffat, A. (2010). Efficient set intersection for inverted indexing. *ACM Transactions on Information Systems*, 29(1), article 1. Abstract only.
- Demaine, E. D., López-Ortiz, A., and Munro, J. I. (2000). Adaptive set intersections, unions, and differences. In *Proceedings of the Eleventh Annual ACM-SIAM Symposium on Discrete Algorithms (SODA 2000)*, 743–752. Authors' copy; section numbers follow it.
- Ding, B., and König, A. C. (2011). Fast set intersection in memory. *Proceedings of the VLDB Endowment*, 4(4), 255–266. Cited from Lemire, Boytsov and Kurz (2016).
- Hwang, F. K., and Lin, S. (1972). A simple algorithm for merging two disjoint linearly ordered sets. *SIAM Journal on Computing*, 1(1), 31–39. Abstract only.
- Lemire, D., Boytsov, L., and Kurz, N. (2016). SIMD compression and the intersection of sorted integers. *Software: Practice and Experience*, 46(6), 723–749. Authors' preprint (arXiv:1401.6399v11, 2015); section numbers follow it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §1.3 (pp. 10–14, including Exercises 1.4, 1.5 and 1.11) and §2.3 (p. 36). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
