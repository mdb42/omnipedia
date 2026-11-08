---
title: Intersecting Postings Lists
summary: The core algorithms of query processing. The linear merge for AND with a worked trace, the corresponding merges for OR and AND NOT, why OR NOT is expensive, the cost of each, and intersection by search when one list is much shorter than the other.
tags: information retrieval, Boolean retrieval, algorithms, query processing
topic: boolean-retrieval
---

To answer `Brutus AND Calpurnia`, a search engine looks up both terms in the dictionary, fetches their postings lists, and finds the documents that appear in both. With the lists from Manning, Raghavan, and Schütze (2008, §1.3),

```text
Brutus     1, 2, 4, 11, 31, 45, 173, 174
Calpurnia  2, 31, 54, 101
```

the answer is documents 2 and 31. Finding it efficiently is the central operation of query processing. AND queries in the [[boolean-model|Boolean model]] need it, and so do ranked systems that require all query terms to be present, as web search engines have traditionally done. This article gives the standard algorithms for intersection and the other set operations, and analyzes their cost.

## The merge algorithm

Postings lists are sorted by document identifier, as described in [[inverted-index|the inverted index]]. Sorting lets two lists be intersected in a single pass, by walking through both at once:

1. Place a pointer at the start of each list.
2. Compare the docIDs at the two pointers.
   - If they are equal, the document is in both lists. Add it to the result and advance both pointers.
   - Otherwise, advance the pointer at the smaller docID. That document cannot appear in the other list, because everything from the other pointer onward is larger.
3. Stop when either pointer passes the end of its list.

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

Eight comparisons produce the answer `2, 31`. The last two Brutus postings, 173 and 174, are never examined, because the shorter list ran out first.

### Cost

Each comparison advances at least one pointer, so the number of comparisons is at most the sum of the list lengths. For lists of lengths $x$ and $y$, the merge takes $O(x + y)$ time. This bound is a main reason postings are kept sorted. Intersecting unsorted lists would require sorting them first or building a hash table of one list, and neither approach suits lists stored on disk and read sequentially.

The result of an intersection is never longer than the shorter input. That property is what makes the order of operations matter in multi-term queries, the subject of [[boolean-query-optimization|optimizing Boolean queries]].

## The other operations

Union and difference use the same two-pointer walk, differing only in which documents they output.

**OR (union).** Output every docID from either list, once, in order. When the docIDs at the pointers are equal, output it once and advance both. Otherwise, output the smaller and advance its pointer. When one list is exhausted, copy the rest of the other. For the example lists, the result is `1, 2, 4, 11, 31, 45, 54, 101, 173, 174`. The cost is again $O(x + y)$, but unlike intersection the result can be as long as both inputs combined.

**AND NOT (difference).** For `Brutus AND NOT Calpurnia`, output the docIDs of the first list that do not appear in the second. Walk both lists. When the first list's docID is smaller, output it. When they are equal, skip it. When the second list's docID is smaller, advance the second list. The result for the example is `1, 4, 11, 45, 173, 174`, again in $O(x + y)$.

**OR NOT.** `Brutus OR NOT Calpurnia` matches every document that contains *Brutus* or lacks *Calpurnia*, which is nearly the entire collection. Computing it requires the complement of *Calpurnia*'s list, a list of every document in the collection except a few, so its cost is proportional to the collection size $N$, not to the lengths of the postings lists. NOT on its own has the same problem. Systems therefore usually evaluate NOT only as part of AND NOT, and many reject or warn about queries whose result is dominated by a complement. A standalone NOT is computed by subtracting from a list of all documents, which is how my course assignment handled it (see [[parsing-boolean-queries|parsing and evaluating Boolean queries]]).

## Multi-term queries

A query `A AND B AND C` is evaluated as a sequence of pairwise intersections. Intersect two lists, then intersect the result with the third, and so on. Since every intermediate result is no longer than the shortest list so far, starting with the shortest lists keeps all intermediate results small. An alternative evaluates all the lists at once, advancing a pointer in each and outputting a docID when all pointers agree. This avoids materializing intermediate results, and it is the form used by **document-at-a-time** query processing in ranked systems, where each candidate document is scored completely before moving to the next.

## When one list is much shorter

The merge examines every posting of both lists in the worst case. That is wasteful when one list is short and the other long, for example a rare term with 4 postings and a common term with a million. Almost all of the long list's postings are passed over without matching anything.

The alternative is to search instead of scan. For each posting of the short list, search for its docID in the long list. Binary search finds each in about $\log_2 y$ comparisons, so the intersection costs $O(x \log y)$. For $x = 4$ and $y = 1{,}000{,}000$, that is about 80 comparisons instead of up to a million. Better still, each search can begin where the previous one ended, since the short list is sorted too. **Galloping**, or exponential search, steps forward by 1, 2, 4, 8, and so on postings until it passes the target, then performs a binary search within the last step. It adapts to how the lists are distributed, costing little when matches are close together and little more than binary search when they are far apart (Bentley and Yao, 1976; Demaine, López-Ortiz, and Munro, 2000).

Two practical points limit pure search. Postings are usually [[index-compression|compressed]] as sequences of gaps, which must be decoded sequentially, so arbitrary positions in a list cannot be reached directly. And lists stored on disk are cheapest to read in long sequential runs. [[skip-pointers|Skip pointers]] solve the first problem by storing, at intervals, the docID and position needed to resume decoding partway through a list, which lets an intersection jump ahead without decoding everything it skips. Culpepper and Moffat (2010) compare these approaches in detail.

## Summary

| Operation | Algorithm | Cost for lists of length $x$, $y$ |
|---|---|---|
| AND | Linear merge | $O(x + y)$ |
| AND, one list much shorter | Binary or galloping search into the longer list | $O(x \log y)$ |
| OR | Linear merge, output everything | $O(x + y)$ |
| AND NOT | Linear merge, output first-list-only docIDs | $O(x + y)$ |
| NOT, OR NOT | Complement against all documents | $O(N)$ |

These operations are the building blocks of every query processor in the course. The next articles speed them up with [[skip-pointers|skip pointers]], order them with [[boolean-query-optimization|query optimization]], and extend them to positions for [[phrase-queries|phrase queries]].

## References

- Bentley, J. L., and Yao, A. C.-C. (1976). An almost optimal algorithm for unbounded searching. *Information Processing Letters*, 5(3), 82–87.
- Culpepper, J. S., and Moffat, A. (2010). Efficient set intersection for inverted indexing. *ACM Transactions on Information Systems*, 29(1), article 1.
- Demaine, E. D., López-Ortiz, A., and Munro, J. I. (2000). Adaptive set intersections, unions, and differences. In *Proceedings of SODA 2000*, 743–752.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 1.3. Cambridge University Press.
