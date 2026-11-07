---
title: Phrase and Proximity Queries
summary: Matching words in sequence or near each other. Why document-level postings cannot answer phrase queries, biword indexes and their false positives, positional indexes, the positional intersection algorithm with a worked example, proximity operators, and combined indexes.
tags: information retrieval, Boolean retrieval, phrase queries, positional index
topic: boolean-retrieval
---

A user searching for `"stanford university"` wants documents about the university. A document containing the sentence *The inventor Stanford Ovshinsky never went to university* contains both words and satisfies `stanford AND university`, but it is not about the institution (Manning, Raghavan, and Schütze, 2008, §2.4). The [[boolean-model|Boolean model]] as described so far cannot tell the difference, because its postings record only which documents contain each term, not where.

**Phrase queries**, usually marked with quotation marks, ask for words in a specific sequence. **Proximity queries** ask for words within some distance of each other, in either order. Both are common and both are natural for users. Many queries name things, such as *New York*, *machine learning*, or *Department of Defense*, whose words mean something only together. This article describes the two ways of extending the index to support such queries, the algorithm for answering them, and how production systems combine the approaches.

## Biword indexes

The simplest approach treats each pair of consecutive words as a single term. The text *friends Romans countrymen* produces the **biwords** `friends romans` and `romans countrymen`, each with its own postings list in the dictionary. A two-word phrase query becomes a single dictionary lookup.

A longer phrase is broken into overlapping biwords and evaluated as their conjunction. The query `"stanford university palo alto"` becomes

```text
"stanford university" AND "university palo" AND "palo alto"
```

This can produce **false positives**. A document might contain *stanford university* in one paragraph, *university palo* in another, and *palo alto* in a third, without ever containing the four-word phrase. The documents retrieved must then be checked against their text to confirm that the full phrase occurs.

Biword indexes have two further costs. The dictionary grows enormously, since the number of distinct word pairs in a collection far exceeds the number of distinct words. And a biword index cannot answer proximity queries at all. One refinement indexes **extended biwords**, pairs of nouns separated by any number of function words, identified by part-of-speech tagging. *Cost overruns on a power plant* is then indexed as `cost overruns`, `overruns power`, and `power plant`, so queries match despite intervening words (Manning, Raghavan, and Schütze, 2008, §2.4.1). The approach is rarely used alone, but indexing selected word pairs survives as part of combined schemes, described below.

## Positional indexes

The standard solution stores, in each posting, the positions at which the term occurs in the document. A **positional index** entry has the form

```text
term: df
    docID: tf; position, position, ...
    docID: tf; position, position, ...
```

where the term frequency $\mathit{tf}$ is simply the number of positions listed. Consider three short documents, with positions counted in words from 1:

| docID | Text |
|---|---|
| 1 | to be or not to be that is the question |
| 2 | the question is to be decided by the board |
| 3 | be sure to read it to them and be kind |

The positional postings for *to* and *be* are:

```text
to:  doc 1: 1, 5    doc 2: 4    doc 3: 3, 6
be:  doc 1: 2, 6    doc 2: 5    doc 3: 1, 9
```

### Answering a phrase query

To find `"to be"`:

1. Intersect the two terms' document lists, as in an ordinary AND, to find documents containing both terms: 1, 2, and 3.
2. In each such document, look for a position of *be* exactly one greater than a position of *to*.

In document 1, *to* at 1 is followed by *be* at 2, and *to* at 5 by *be* at 6, giving two occurrences. In document 2, *to* at 4 is followed by *be* at 5. In document 3, *to* appears at 3 and 6 and *be* at 1 and 9, never adjacent. The answer is documents 1 and 2. Unlike the biword approach, this result is exact, with no false positives to filter.

Longer phrases extend the check. For `"to be or"`, find the positions where *to* is followed by *be*, then keep those where *or* follows at the next position. A good implementation processes the rarest term of the phrase first, by the same reasoning as in [[boolean-query-optimization|optimizing Boolean queries]].

### Proximity queries

A **proximity operator** relaxes adjacency to a distance. Writing `to /k be` for "*to* within $k$ words of *be*, in either order", the check in each document becomes $|\,p_{\text{be}} - p_{\text{to}}\,| \le k$. For `to /2 be`, documents 1 and 2 match as before, and document 3 now matches too, because *be* at position 1 is two words before *to* at position 3.

The algorithm for comparing the position lists within a document is itself a merge. Both position lists are sorted, so the algorithm can walk them together. It keeps a window of positions of the second term that lie within $k$ of the current position of the first, adding new positions as the first pointer advances and dropping those that fall behind. This takes time linear in the lengths of the two position lists, rather than comparing every pair of positions (Manning, Raghavan, and Schütze, 2008, §2.4.2). A straightforward version, which compares all pairs and is adequate when position lists are short, is:

```python
def positional_intersect(post1, post2, k, ordered=False):
    """post1, post2: {docID: sorted positions}. Returns (docID, pos1, pos2) matches."""
    matches = []
    for doc in sorted(post1.keys() & post2.keys()):
        for p1 in post1[doc]:
            for p2 in post2[doc]:
                distance = p2 - p1
                if (ordered and 0 < distance <= k) or (not ordered and abs(distance) <= k):
                    matches.append((doc, p1, p2))
    return matches
```

With `ordered=True` and `k=1`, it answers a phrase query, and with `ordered=False` it answers a proximity query.

Professional query languages offer richer proximity operators. Legal search systems, for example, distinguish "within $k$ words" from "in the same sentence" (`/s`) and "in the same paragraph" (`/p`). Sentence and paragraph operators require the index to record sentence and paragraph boundaries, or to store positions as (paragraph, sentence, word) triples. [[boolean-search-in-practice|Boolean search in practice]] shows how these operators are used.

## The cost of positions

A positional index is much larger than a document-level one, because it stores an entry for every occurrence of every term rather than one per document. Its size grows with the total length of the collection, not with the number of distinct term-document pairs. Manning, Raghavan, and Schütze (2008, §2.4.2) estimate that a positional index is two to four times as large as a non-positional one. Positions are stored as gaps between successive occurrences and [[index-compression|compressed]] with the same variable-length codes used for docIDs, which recovers much of the difference. Processing is also more expensive: a phrase query containing a frequent word, such as `"the who"`, must examine the long position lists of *the*.

## Combining the approaches

Williams, Zobel, and Bahle (2004) combined the two methods. Their index includes biword entries for a selected set of phrases, chosen because they are frequent in queries or expensive to evaluate positionally, typically those containing very common words, and uses the positional index for everything else. On a realistic mix of web queries, the combined index answered phrase queries in about a quarter of the time of a positional index alone, at the cost of about a quarter more space. Indexing common-word pairs, as described in [[stop-words|stop words]], applies the same idea specifically to phrases that contain stop words.

## Positions beyond Boolean queries

Positional information is also valuable for ranking. Documents in which the query terms appear close together are more likely to be relevant than documents in which they are scattered, and retrieval models incorporate **term proximity** as a ranking signal for this reason (Tao and Zhai, 2007). Positions also make it possible to generate query-dependent snippets and to highlight the matched terms in results. A positional index built to answer phrase queries thus serves several later stages of a search engine. It is the most common reason production indexes store positions even when few users type quotation marks.

## References

- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 2.4. Cambridge University Press.
- Tao, T., and Zhai, C. (2007). An exploration of proximity measures in information retrieval. In *Proceedings of SIGIR 2007*, 295–302.
- Williams, H. E., Zobel, J., and Bahle, D. (2004). Fast phrase querying with combined indexes. *ACM Transactions on Information Systems*, 22(4), 573–594.
