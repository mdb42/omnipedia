---
title: Phrase and Proximity Queries
summary: Matching words in sequence or near each other. Why document-level postings cannot answer phrase queries, biword indexes and their false positives measured on Cranfield, positional indexes, the positional merge and the linear-time window algorithm traced position by position, proximity operators, and combined indexes.
tags: information retrieval, Boolean retrieval, phrase queries, positional index
topic: boolean-retrieval
---

Two of the thesis student's Arctic sentences contain both `warm` and `climat`: document 2 says *a warming climate*, document 1 *the climate warms*. The query `warm AND climat`, answered by [[postings-intersection|intersecting postings lists]], returns both, though only document 2 contains the phrase. Likewise, *The inventor Stanford Ovshinsky never went to university* satisfies `stanford AND university` without being about the institution (Manning, Raghavan, and Schütze, 2008, §2.4). The [[boolean-model|Boolean model]] as described so far cannot tell the difference, because its postings record which documents contain each term, not where. What must the index store to answer a query about word order?

**Phrase queries**, usually marked with quotation marks, ask for words in a specific sequence. **Proximity queries** ask for words within some distance of each other, in either order. Many queries name things, such as *New York* or *Department of Defense*, whose words mean something only together. The [[inverted-index|inverted index]] article showed what a positional posting looks like; this article is the home of the algorithms that use one.

First we index word pairs and measure their size and false positives on a real collection. Then we store positions instead, and trace the merge and window algorithms that use them. Finally we weigh the cost of positions and see how production systems combine the two approaches.

## Biword indexes

Can word order be captured without changing what a posting holds? The simplest approach treats each pair of consecutive words as a single term. The text *friends Romans countrymen* produces the **biwords** `friends romans` and `romans countrymen`, each with its own postings list in the dictionary. A two-word phrase query becomes a single dictionary lookup.

A longer phrase is broken into overlapping biwords and evaluated as their conjunction. The query `"stanford university palo alto"` becomes

```text
"stanford university" AND "university palo" AND "palo alto"
```

This can produce **false positives**. A document might contain *stanford university* in one paragraph, *university palo* in another, and *palo alto* in a third, without ever containing the four-word phrase. The documents retrieved must then be checked against their text to confirm that the full phrase occurs.

**Check your understanding.** Can a biword index return a false positive for a two-word phrase, such as `"warming climate"`?

Not if biwords are built from consecutive words. A two-word phrase is then a single biword, and its postings list holds exactly the documents where the two words are adjacent in that order. False positives need at least three words, split into biwords that can match in different places.

Biword indexes have two further costs. The dictionary grows enormously, since the number of distinct word pairs in a collection far exceeds the number of distinct words. And a biword index cannot answer proximity queries at all. One refinement indexes **extended biwords**, pairs of nouns separated by any number of function words, identified by part-of-speech tagging. *Cost overruns on a power plant* is then indexed as `cost overruns`, `overruns power`, and `power plant`, so queries match despite intervening words (Manning, Raghavan, and Schütze, 2008, §2.4.1). The approach is rarely used alone, but indexing selected word pairs survives as part of combined schemes, described below.

### How large, and how wrong?

Both costs can be measured on a real collection. The Cranfield collection (Cleverdon, 1967) has 1,400 abstracts of aerodynamics papers. Tokenized into lowercase words, with no stop list and no stemming, it has:

| Quantity | Count |
|---|---|
| Tokens (word occurrences) | 243,353 |
| Distinct words | 7,472 |
| Distinct biwords | 75,583 |
| Distinct three-word phrases | 157,304 |

The biword dictionary is ten times the size of the word dictionary, even for this small, specialized collection, and the dictionary of three-word phrases is twice as large again.

To measure false positives, every three-word phrase that occurs in the collection was run as a query in two ways: as the conjunction of its two biwords, and exactly. Summed over all 157,304 phrases, the biword conjunctions retrieve 298,298 documents, of which 216,055 contain the phrase. The other 82,243, 27.6 percent of what the biword index retrieves, are false positives.

Nearly all of them, 98.4 percent, come from phrases containing a stop word, which pairs with almost anything. `of the results` occurs in 26 abstracts, but `of the` and `the results` co-occur in 235. Phrases made only of content words fare far better, with 3.0 percent false positives, but are not immune. `mach number range` occurs in 31 abstracts, while `mach number` and `number range` co-occur in 36. (Stop words here are the 33-word list this site's search uses.) These figures come from `tools/experiments/boolean/phrase_queries.py`.

## Positional indexes

A biword index grows large and still guesses. Is there an exact answer at a predictable cost?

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

{{figure: positions.svg | The three documents as numbered word positions, with to in solid boxes and be in dashed boxes. Solid green arrows mark the three occurrences of the phrase to be, where be sits exactly one position after to. Notice the dashed yellow arrow in document 3: it joins be at 1 and to at 3, two words apart in the wrong order, so it satisfies to /2 be but not the phrase.}}

### Answering a phrase query

To find `"to be"`:

1. Intersect the two terms' document lists, as in an ordinary AND, to find documents containing both terms: 1, 2, and 3.
2. In each such document, look for a position of *be* exactly one greater than a position of *to*.

In document 1, *to* at 1 is followed by *be* at 2, and *to* at 5 by *be* at 6, giving two occurrences. In document 2, *to* at 4 is followed by *be* at 5. In document 3, *to* appears at 3 and 6 and *be* at 1 and 9, never adjacent. The answer is documents 1 and 2. Unlike the biword approach, this result is exact, with no false positives to filter.

The same check settles the Arctic sentences, with positions counting every word. In document 2, `warm` is at 2 and `climat` at 3, so the phrase matches. In document 1, `climat` is at 8 and `warm` at 9: the right distance in the wrong order.

How should step 2 compare the positions? It is itself a merge. Both position lists are sorted, so instead of comparing every pair, the algorithm walks them together, comparing each position of *be* with the current position of *to* plus one. Manning, Raghavan, and Schütze (2008, Figure 2.11) give longer lists for one document, number 4:

```text
to:  doc 4: 8, 16, 190, 429, 433
be:  doc 4: 17, 191, 291, 430, 434
```

| Step | *to* at | wanted *be* at | *be* at | Action |
|---|---|---|---|---|
| 1 | 8 | 9 | 17 | 17 > 9: advance *to* |
| 2 | 16 | 17 | 17 | match: phrase at 16 |
| 3 | 190 | 191 | 191 | match: phrase at 190 |
| 4 | 429 | 430 | 291 | 291 < 430: advance *be* |
| 5 | 429 | 430 | 430 | match: phrase at 429 |
| 6 | 433 | 434 | 434 | match: phrase at 433 |

Six comparisons find all four occurrences, against 25 for comparing all pairs. The cost is linear in the lengths of the two position lists, as for the docID merge.

Longer phrases extend the check with offsets. For `"to be or not to be"`, the book's Example 2.1 looks for a *to* at some position $p$, *be* at $p + 1$, and the second *to* and *be* at $p + 4$ and $p + 5$. In document 4 only $p = 429$ qualifies: *to* at 429 and 433, *be* at 430 and 434. It is a candidate, confirmed only if *or* and *not* occupy positions 431 and 432. A good implementation processes the rarest term of the phrase first, by the same reasoning as in [[boolean-query-optimization|optimizing Boolean queries]], and checks the other terms only at the offsets where they would have to appear.

### Proximity queries

What if the words need only be near each other? A **proximity operator** relaxes adjacency to a distance. Writing `to /k be` for "*to* within $k$ words of *be*, in either order", the check in each document becomes $|\,p_{\text{be}} - p_{\text{to}}\,| \le k$. For `to /2 be`, documents 1 and 2 match as before. Document 3 now matches too, because *be* at position 1 is two words before *to* at position 3.

**Check your understanding.** Which of the two Arctic sentences match `warm /1 climat`?

Both. The operator ignores order, and in each document the terms are one position apart. The proximity query gives back the ambiguity that the phrase query removed.

The algorithm for comparing the position lists within a document is again a merge. Here is the idea in one sentence: keep a **window** of the second term's positions that lie within $k$ of the current position of the first, adding new positions as the first pointer advances and dropping those that fall behind (Manning, Raghavan, and Schütze, 2008, §2.4.2, Figure 2.12). Because both lists only move forward, each position enters and leaves the window once. Apart from the cost of reporting matches, this takes time linear in the lengths of the two position lists.

```python
def window_proximity(p1, p2, k):
    """Pairs (a, b) of positions, a from p1 and b from p2, with |a - b| <= k."""
    out, window, j = [], [], 0
    for a in p1:
        while j < len(p2) and p2[j] <= a + k:   # admit positions up to a + k
            window.append(p2[j])
            j += 1
        while window and window[0] < a - k:     # drop positions more than k behind
            window.pop(0)
        out += [(a, b) for b in window]
    return out
```

For `to /3 be` in document 4, the window after each position of *to* is:

| *to* at | Window of *be* positions within 3 | Pairs reported |
|---|---|---|
| 8 | empty (17 is too far ahead) | none |
| 16 | 17 | (16, 17) |
| 190 | 191 (17 dropped) | (190, 191) |
| 429 | 430 (191 dropped; 291 admitted and dropped) | (429, 430) |
| 433 | 430, 434 | (433, 430), (433, 434) |

Position 430 stays in the window from 429 to 433 because it is within 3 of both. That is how one occurrence of *be* can pair with two of *to*, and why the window holds a list, not a single position. (A production version would use a deque or an index into `p2` rather than `pop(0)`.) The script checks this function against a brute-force comparison of all pairs on 500 random cases.

A straightforward version, which compares all pairs and is adequate when position lists are short, is:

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

Professional query languages offer richer proximity operators. Legal search systems, for example, distinguish "within $k$ words" from "in the same sentence" (`/s`) and from "in the same paragraph" (`/p`). Sentence and paragraph operators require the index to record sentence and paragraph boundaries, or to store positions as (paragraph, sentence, word) triples. [[boolean-search-in-practice|Boolean search in practice]] shows how these operators are used.

### Positions and stop words

What happens to positions when stop words are removed? They must still be counted as if the words were there, or phrases containing them will match the wrong text. Counting the original word positions lets `"department of defense"` be answered as *department* at $p$ and *defense* at $p + 2$, with the gap standing for the removed *of*. The check never looks at position $p + 1$, so *department for defense*, or any other word between the two, would match too.

This site's own search goes one step further. It counts positions with stop words included and also keeps the stop words' own positions, which only phrase matching reads. So `"department of defense"` needs *of* itself at $p + 1$, and *department for defense* does not match ([[how-this-search-works|How This Search Works]] gives the details).

## The cost of positions

Exact answers have a price. A positional index is much larger than a document-level one, because it stores an entry for every occurrence of every term rather than one per document. Its size grows with the total length of the collection, not with the number of distinct term-document pairs. In Cranfield, the 1,400 abstracts produce 122,935 document-level postings and 243,353 positions, about twice as many.

The ratio is the average number of times a term repeats within a document, and it rises with document length. Cranfield's abstracts average 174 words, while books and long filings run to tens of thousands. Positions are stored as gaps between successive occurrences and [[index-compression|compressed]] with the same variable-length codes used for docIDs. Even so, Manning, Raghavan, and Schütze (2008, §2.4.2) estimate that a positional index is two to four times as large as a non-positional one. Processing is also more expensive: a phrase query containing a frequent word, such as `"the who"`, must examine the long position lists of *the*.

## Combining the approaches

Must a system choose between biwords and positions? Williams, Zobel, and Bahle (2004) combined the approaches. Their scheme adds two partial structures to a positional index:

- a phrase index of phrases that are frequent in queries;
- a nextword index that records, for each of the most common words, the words that follow it, so that phrases containing common words do not require their long position lists.

On a realistic mix of web queries, the combined index answered phrase queries in about a quarter of the time of a positional index alone, at the cost of about a quarter more space. Indexing common-word pairs, as described in [[stop-words|stop words]], applies the same idea specifically to phrases that contain stop words. The Cranfield measurement shows why that targeting works: the biword false positives and the long position lists are both concentrated in phrases with common words.

## Positions beyond Boolean queries

Positional information is also valuable for ranking. Documents in which the query terms appear close together are more likely to be relevant than documents in which they are scattered, and retrieval models incorporate **term proximity** as a ranking signal for this reason (Tao and Zhai, 2007). Positions also make it possible to generate query-dependent snippets and to highlight the matched terms in results. A positional index built to answer phrase queries thus serves several later stages of a search engine. This is one reason production indexes store positions even though few users type quotation marks.

## What we have learned

Document-level postings cannot tell *warming climate* from *climate warms*. On Cranfield, a biword index had ten times the dictionary and returned 27.6 percent false positives on three-word phrases. A positional index answers phrase and proximity queries exactly, with a merge of position lists inside each document, at about twice the postings.

Every query so far arrived already structured. How does a typed string such as `paper OR date AND book` become a tree that an index can evaluate? The next article, [[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]], answers that question.

## References

- Cleverdon, C. W. (1967). The Cranfield tests on index language devices. *Aslib Proceedings*, 19(6), 173–194.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 2.4, Figures 2.11 and 2.12, and Example 2.1. Cambridge University Press.
- Tao, T., and Zhai, C. (2007). An exploration of proximity measures in information retrieval. In *Proceedings of SIGIR 2007*, 295–302.
- Williams, H. E., Zobel, J., and Bahle, D. (2004). Fast phrase querying with combined indexes. *ACM Transactions on Information Systems*, 22(4), 573–594.
