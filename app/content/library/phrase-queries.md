---
title: Phrase and Proximity Queries
summary: Matching words in sequence or near each other. Why document-level postings cannot answer phrase queries; biword indexes, with their dictionary size and false positives measured on Cranfield; positional indexes, the positional merge and the linear-time window algorithm traced position by position; a six-word phrase evaluated from its rarest word; distance, sentence and paragraph operators worked to the end; stop words and positions, in general and in this site's search; the cost of positions; combined phrase, nextword and positional indexes; and the smallest window as a ranking signal. Worked problems on biword false positives, phrase conjunctions and proximity thresholds.
tags: information retrieval, Boolean retrieval, phrase queries, positional index
parent: boolean-retrieval
---

Phrase and proximity queries need word positions: document-level postings cannot tell *a warming climate* from *the climate warms*. On the 1,400 Cranfield documents, a biword index has 75,583 distinct biwords against 7,472 distinct words, and on all 157,304 distinct three-word phrases, 27.6 percent of the documents its biword conjunctions return are false positives, 98.4 percent of them from phrases containing a stop word. A positional index answers phrase and proximity queries exactly, by merging sorted position lists within each document, and on Cranfield holds about twice as many entries as document-level postings. Sentence and paragraph operators run the same merge on sentence and paragraph numbers. Limits: Cranfield's documents are short, and Manning, Raghavan and Schütze (2008, §2.4.2) estimate positional indexes at two to four times non-positional size.

Two of the four Arctic sentences of [[search-engine-architecture|The Architecture of a Search Engine]] use the same two words, *warming* and *climate*, in different orders. After stemming, both contain the terms `warm` and `climat`. Document 2 reads *A warming climate threatens Arctic seabirds and their food*, and document 1 *Arctic sea ice is declining as the climate warms*. The query `warm AND climat`, answered by [[postings-intersection|intersecting postings lists]], returns both, though only document 2 contains the phrase *warming climate*. Manning, Raghavan and Schütze (2008, §2.4, p. 39) give the same failure on a name: the sentence *The inventor Stanford Ovshinsky never went to university* satisfies `stanford AND university` without being about the institution. Postings that record which documents contain each term, and not where, cannot tell these cases apart. To answer a question about word order, the index has to keep something about order.

A **phrase query**, usually written in quotation marks, asks for words adjacent and in a given sequence. A **proximity query** asks for words within some distance of each other, in either order. Many queries name things whose words mean something only together, such as *New York* or *Department of Defense*. Manning, Raghavan and Schütze (2008, §2.4, p. 39) report that most search engines of their day supported the double-quotes syntax, that as many as 10 percent of web queries are phrase queries, and that many more are implicit phrase queries, such as person names entered without quotation marks.

This page assumes the dictionary, postings and positional postings of [[inverted-index|The Inverted Index]], the linear merge of [[postings-intersection|Intersecting Postings Lists]], and [[boolean-model|The Boolean Retrieval Model]]. It is the home of biword indexes, of the algorithms that answer phrase, proximity, sentence and paragraph queries from positions, and of combined phrase indexes. It follows Manning, Raghavan and Schütze (2008, §2.4, pp. 39–44, with Example 1.1 in §1.4, p. 15, and §7.2.2, pp. 144–145), with Bahle, Williams and Zobel (2002) and Williams, Zobel and Bahle (2004) for combined indexes and Tao and Zhai (2007) for proximity in ranking. The numbers about Cranfield and the small example collections are computed by `tools/experiments/boolean/phrase_queries.py`, except where a sentence marks them as this page's arithmetic on its output.

## Biword indexes

The first way to capture word order leaves the form of a posting unchanged and changes what counts as a term. A **biword index** treats each pair of consecutive words as a single term. The text *Friends, Romans, Countrymen* produces the **biwords** `friends romans` and `romans countrymen`, and each gets its own entry in the dictionary and its own postings list (Manning, Raghavan and Schütze, 2008, §2.4.1, p. 39). A two-word phrase query then becomes one dictionary lookup.

**Example (two-word phrases are exact).** A biword index built from consecutive words returns no false positive for a two-word phrase such as `"warming climate"`. The phrase is a single biword, and its postings list holds exactly the documents where the two words stand next to each other in that order. In the Arctic sentences, `warming climate` is a biword of document 2 and not of document 1, whose words run *the climate warms*.

A longer phrase is broken into overlapping biwords and evaluated as their conjunction. The query `"stanford university palo alto"` becomes

```text
"stanford university" AND "university palo" AND "palo alto"
```

This conjunction can return a **false positive**, a document that matches it without containing the phrase. A document might contain *stanford university* in one paragraph, *university palo* in another and *palo alto* in a third. Each biword fixes the order of its own two words, but nothing ties the *university* of the first biword to the *university* of the second. Manning, Raghavan and Schütze (2008, §2.4.1, p. 39) expect the conjunction to work "fairly well in practice", with "occasional false positives", and note that without examining the documents a system cannot verify that a match contains the four-word phrase. False positives therefore need a phrase of at least three words, split into biwords that can match in different places.

Biword indexes have two further costs. The dictionary grows, because a collection has many more distinct word pairs than distinct words; Manning, Raghavan and Schütze (§2.4.1, p. 40) note that even an exhaustive biword dictionary "greatly expands the size of the vocabulary", and that a single-word query is not naturally handled by biwords at all, so the system needs an index of single words as well. And a biword index cannot answer proximity queries (§2.4.2, p. 42): a pair of words two apart is not a biword.

One refinement targets the phrases people search for. Related nouns are often separated by function words, as in *the abolition of slavery* or *renegotiation of the constitution*. An **extended biword** index tags each word's part of speech, groups the words into nouns (N) and function words such as articles and prepositions (X), and indexes as one term every string of the form N X\* N: a noun, any number of function words, and a noun (Manning, Raghavan and Schütze, 2008, §2.4.1, pp. 39–40). *Renegotiation of the constitution* is then a single term. A query is parsed the same way, and the authors show where this goes wrong: *cost overruns on a power plant* becomes `"cost overruns" AND "overruns power" AND "power plant"`, where it might seem better to leave out the middle biword. They note that more precise part-of-speech patterns, defining which extended biwords to index, can give better results (p. 40). Indexing longer word sequences generalizes the biword index to a **phrase index**; the chance of a false positive on indexed phrases of three or more words "becomes very small indeed", but exhaustive phrase indexes for phrases longer than two words are "a daunting prospect" (p. 40). Biword and phrase indexes are not the standard solution (§2.4.2, p. 41), but a partial phrase index survives inside the combined schemes described below.

### Biword dictionary size and false positives on Cranfield

Both costs of biwords can be measured. The Cranfield collection (Cleverdon, 1967) has 1,400 documents on aerodynamics, each a title and an abstract. Tokenized into lowercase runs of letters and digits, with no stop list and no stemming, it has:

| Quantity | Count |
|---|---|
| Tokens (word occurrences) | 243,353 |
| Distinct words | 7,472 |
| Distinct biwords | 75,583 |
| Distinct three-word phrases | 157,304 |

The biword dictionary is ten times the size of the word dictionary, even for this small, specialized collection, and the dictionary of three-word phrases is about twice as large again.

To measure false positives, every distinct three-word phrase that occurs in the collection was run as a query in two ways: as the conjunction of its two biwords, and exactly. Summed over all 157,304 phrases, the biword conjunctions retrieve 298,298 documents, of which 216,055 contain the phrase. The other 82,243, 27.6 percent of what the biword index retrieves, are false positives. Every one of these phrases occurs somewhere in the collection, so the measurement says nothing about phrases that occur nowhere, which a biword conjunction can also match.

Nearly all the false positives, 98.4 percent, come from phrases containing a stop word, because the commonest stop words, such as *of* and *the*, occur in almost every Cranfield document, so a biword built on one pairs with almost anything. The word the two biwords share is the only link between them, and 73,117 of the 82,243 false positives, 89 percent, come from phrases whose shared middle word is a stop word: a word that occurs nearly everywhere ties the two biwords to no particular place. `of the results` occurs in 26 documents, but `of the` and `the results` co-occur in 235. Phrases made only of content words fare far better, with 3.0 percent false positives, but are not immune: `mach number range` occurs in 31 documents, while `mach number` and `number range` co-occur in 36. The stop words here are the 33 words of this site's search engine (`STOP` in `app/search.py`), the same list in November 2026, when the figures were first computed, and in December 2026.

## Positional indexes

A biword index grows large and still has to check its answers against the text. The standard solution, in Manning, Raghavan and Schütze's account the one "most commonly employed" (2008, §2.4.2, p. 41), stores in each posting the positions at which the term occurs in the document, each position a token index. A **positional index** entry has the form

```text
term: df
    docID: tf; position, position, ...
    docID: tf; position, position, ...
```

where the term frequency $\mathit{tf}$ is the number of positions listed and the document frequency $\mathit{df}$ the number of documents. Consider three short documents, with positions counted in words from 1:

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

{{figure: positions.svg | The three documents as numbered word positions, with to in solid boxes and be in dashed boxes. Solid arrows mark the three occurrences of the phrase to be, where be sits exactly one position after to. Notice the dashed arrow labeled to /2 be only in document 3: it joins be at 1 and to at 3, two words apart in the wrong order, so it satisfies to /2 be but not the phrase.}}

### Answering a phrase query by position

A two-word phrase query over a positional index takes two steps. To find `"to be"`:

1. Intersect the two terms' document lists, as in an ordinary AND, to find the documents containing both terms: 1, 2 and 3.
2. In each such document, look for a position of *be* exactly one greater than a position of *to*.

In document 1, *to* at 1 is followed by *be* at 2, and *to* at 5 by *be* at 6, giving two occurrences. In document 2, *to* at 4 is followed by *be* at 5. In document 3, *to* appears at 3 and 6 and *be* at 1 and 9, never adjacent. The answer is documents 1 and 2. Unlike the biword answer, this one is exact, with no false positives to filter.

The same check settles the Arctic sentences, with positions counting every word, stop words included, as [[inverted-index|The Inverted Index]] counts them. In document 2, `warm` is at 2 and `climat` at 3, so the phrase matches. In document 1, `climat` is at 8 and `warm` at 9: the right distance in the wrong order.

Step 2 is itself a merge. Both position lists are sorted, so instead of comparing every pair, the algorithm walks them together, comparing each position of *be* with the current position of *to* plus one; the pointer that is behind advances, exactly as the docID merge of [[postings-intersection|Intersecting Postings Lists]] advances the pointer at the smaller docID. Manning, Raghavan and Schütze (2008, §2.4.2, Figure 2.11, p. 41) give longer lists for one document, number 4:

```text
to:  doc 4: 8, 16, 190, 429, 433
be:  doc 4: 17, 191, 291, 430, 434
```

The trace below shows each comparison, with the position of *be* that a match would need:

| Step | *to* at | wanted *be* at | *be* at | Action |
|---|---|---|---|---|
| 1 | 8 | 9 | 17 | 17 > 9: advance *to* |
| 2 | 16 | 17 | 17 | match: phrase at 16 |
| 3 | 190 | 191 | 191 | match: phrase at 190 |
| 4 | 429 | 430 | 291 | 291 < 430: advance *be* |
| 5 | 429 | 430 | 430 | match: phrase at 429 |
| 6 | 433 | 434 | 434 | match: phrase at 433 |

Six comparisons find all four occurrences, against 25 for comparing all pairs. Each comparison advances at least one pointer, so the number of comparisons is at most the combined length of the two position lists, as for the docID merge.

Longer phrases extend the check with offsets. For `"to be or not to be"`, Manning, Raghavan and Schütze's Example 2.1 (2008, §2.4.2, p. 41) looks for a *to* at some position $p$, *be* at $p + 1$, and the second *to* and *be* at $p + 4$ and $p + 5$. In document 4 only $p = 429$ qualifies: *to* at 429 and 433, *be* at 430 and 434. It is a candidate, confirmed only if *or* and *not* occupy positions 431 and 432. Figure 2.11 gives no postings for those two words, so the example cannot be finished on document 4. The three-document collection can finish it.

### A six-word phrase, evaluated from its rarest word

Document 1 of the three-document collection is *to be or not to be that is the question*, so the query `"to be or not to be"` should return document 1, with the phrase starting at position 1. The phrase has four distinct terms, and their positional postings in the three documents are:

```text
to:   doc 1: 1, 5    doc 2: 4    doc 3: 3, 6
be:   doc 1: 2, 6    doc 2: 5    doc 3: 1, 9
or:   doc 1: 3
not:  doc 1: 4
```

A phrase starting at position $p$ needs *to* at $p$ and $p + 4$, *be* at $p + 1$ and $p + 5$, *or* at $p + 2$ and *not* at $p + 3$. Manning, Raghavan and Schütze (2008, §2.4.2, p. 41) give the order of work: start with the least frequent term and use each further term to restrict the candidates. The evaluation has two stages.

1. **Documents.** Intersect the four document lists, shortest first: *or* and *not* each occur in document 1 only, and the lists of *to* and *be* both contain document 1. The intersection is document 1, and documents 2 and 3 are never examined for positions.
2. **Positions.** Start from the rarest term. In document 1, *or* occurs once, at position 3. The phrase puts *or* at $p + 2$, so the only possible start is $p = 3 - 2 = 1$. Check each other term at the position the phrase requires.

The table gives the six checks for the start $p = 1$:

| Term | Required position | Positions in document 1 | Present? |
|---|---|---|---|
| to | $p = 1$ | 1, 5 | yes |
| be | $p + 1 = 2$ | 2, 6 | yes |
| or | $p + 2 = 3$ | 3 | yes (the starting point) |
| not | $p + 3 = 4$ | 4 | yes |
| to | $p + 4 = 5$ | 1, 5 | yes |
| be | $p + 5 = 6$ | 2, 6 | yes |

All six checks succeed, so the answer is document 1, with one occurrence at position 1.

Starting from the rarest term is the reasoning of [[boolean-query-optimization|Optimizing Boolean Queries]] applied to positions. The single position of *or* gave one candidate start, and each remaining check was one lookup in a sorted position list. Starting from *to* would have given two candidate starts, 1 and 5. The second fails at the third check, because the phrase would need *be* at 6, which is there, and then *or* at 7, which is not. In a long document a common word such as *to* has many positions and a rarer one few, and the number of candidate starts falls in the same proportion: the rare word decides how much work is done, and the common words are only looked up. The script's `phrase` function works this way. The script checks it against a scan of the text in both directions: for every sequence of one to three words of the collection's vocabulary, 15,657 phrase-document pairs in all, whether the sequence occurs or not, the function returns exactly the starting positions the scan finds in each of the three documents.

### Proximity queries and the window algorithm

A **proximity operator** relaxes adjacency to a distance. Writing `to /k be` for "*to* within $k$ words of *be*, in either order", the notation of Manning, Raghavan and Schütze (2008, §2.4.2, p. 42), the check in each document becomes $|\,p_{\text{be}} - p_{\text{to}}\,| \le k$, where $p_{\text{to}}$ and $p_{\text{be}}$ are positions of the two words. For `to /2 be`, documents 1 and 2 match as before. Document 3 now matches too, because *be* at position 1 is two words before *to* at position 3.

Worked to the end on the three documents, the query returns these pairs of positions (*to*, *be*) for $k = 1$, 2 and 3:

| Query | Document 1 | Document 2 | Document 3 | Documents returned |
|---|---|---|---|---|
| `to /1 be` | (1, 2), (5, 6) | (4, 5) | none | 1, 2 |
| `to /2 be` | (1, 2), (5, 6) | (4, 5) | (3, 1) | 1, 2, 3 |
| `to /3 be` | (1, 2), (5, 2), (5, 6) | (4, 5) | (3, 1), (6, 9) | 1, 2, 3 |

In document 3 the smallest distance between a *to* (at 3 or 6) and a *be* (at 1 or 9) is $|3 - 1| = 2$, so the document enters at $k = 2$. At $k = 3$ a second pair appears there, *to* at 6 with *be* at 9, and document 1 gains the pair (5, 2): the second *to* is three words after the first *be*. The set of documents stops growing at $k = 2$, but the list of matches does not.

**Example (the proximity query on the Arctic sentences).** Both Arctic sentences match `warm /1 climat`. The operator ignores order, and in each document the two terms are one position apart. The proximity query gives back the ambiguity that the phrase query removed.

The comparison of the two position lists within a document is again a merge, with one change: a position of the first term can match several positions of the second. The idea in one sentence: keep a **window** of the second term's positions that lie within $k$ of the current position of the first, adding new positions as the first pointer advances and dropping those that fall behind. Manning, Raghavan and Schütze's algorithm for proximity intersection keeps such a list (2008, §2.4.2, Figure 2.12, p. 42). Because both lists only move forward, each position enters and leaves the window at most once, so, apart from the cost of reporting matches, the work is linear in the lengths of the two position lists; this argument is the page's.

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

The same function produces the table of the three documents above. The trace for document 3, with *to* at 3 and 6 and *be* at 1 and 9, shows each admission and each drop:

| Query | *to* at | Admitted | Dropped | Window | Pairs reported |
|---|---|---|---|---|---|
| `to /2 be` | 3 | 1 (at most $3 + 2$) | none | 1 | (3, 1) |
| `to /2 be` | 6 | none (9 is more than $6 + 2$) | 1 (less than $6 - 2$) | empty | none |
| `to /3 be` | 3 | 1 | none | 1 | (3, 1) |
| `to /3 be` | 6 | 9 (at most $6 + 3$) | 1 (less than $6 - 3$) | 9 | (6, 9) |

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

With `ordered=True` and `k=1`, it answers a two-word phrase query, and with `ordered=False` it answers a proximity query. Biword indexes cannot answer proximity queries at all; positional indexes answer both kinds with the same postings (Manning, Raghavan and Schütze, 2008, §2.4.2, p. 42).

### Sentence and paragraph operators

Professional query languages offer proximity operators measured in units of text as well as in words. Manning, Raghavan and Schütze (2008, §1.4, Example 1.1, p. 15) describe the legal search service Westlaw, in which `/s`, `/p` and `/k` ask for matches in the same sentence, in the same paragraph, or within $k$ words. [[boolean-search-in-practice|Boolean Search in Practice]] shows how searchers use these operators; here they are evaluated. To answer them, an index must know where sentences and paragraphs begin. One way, this page's illustration, stores each position as a (paragraph, sentence, word) triple.

The three documents are one sentence each, so they cannot show a sentence boundary. Join them instead into a single document of two paragraphs. The first paragraph has two sentences and the second has one, and words are numbered from 1 to 29 through the whole document:

| Paragraph | Sentence | Words | Text |
|---|---|---|---|
| 1 | 1 | 1 to 10 | to be or not to be that is the question |
| 1 | 2 | 11 to 19 | the question is to be decided by the board |
| 2 | 3 | 20 to 29 | be sure to read it to them and be kind |

Each position in a posting is now a triple (paragraph, sentence, word):

```text
question:  (1, 1, 10)  (1, 2, 12)
decided:   (1, 2, 16)
board:     (1, 2, 19)
kind:      (2, 3, 29)
```

The check for `/s` compares the sentence numbers of two positions, and the check for `/p` compares their paragraph numbers. The word numbers play no part. The table runs five queries:

| Query | Check | Matching pairs of word positions | Result |
|---|---|---|---|
| `question /s board` | same sentence number | (12, 19), both in sentence 2 | match |
| `question /5 board` | word positions differ by at most 5 | none: $19 - 12 = 7$ and $19 - 10 = 9$ | no match |
| `question /p board` | same paragraph number | (10, 19) and (12, 19), all in paragraph 1 | match |
| `board /p kind` | same paragraph number | none: paragraphs 1 and 2 | no match |
| `board /10 kind` | word positions differ by at most 10 | (19, 29): $29 - 19 = 10$ | match |

Neither kind of operator can stand in for the other. *Question* and *board* share a sentence although they are seven words apart, so `/s` finds what `/5` misses. *Board* and *kind* are ten words apart but in different paragraphs, so `/10` accepts what `/p` rejects. A count of words approximates the unit of text a searcher means, and the two disagree in both directions.

The algorithm for `/s` is the docID merge once more. Within a document, each term's triples are sorted, so their sentence numbers never decrease. Walk the two lists together. When the sentence numbers at the two pointers differ, advance the pointer at the smaller one, since that sentence cannot contain the other term. When they agree, report every pair of positions in that sentence and move both pointers past it. For `question /s board`, the pointers start at sentences 1 and 2. Sentence 1 is smaller, so *question* advances to (1, 2, 12). The sentences now agree, and the pair (12, 19) is reported. For `/p` the same walk compares paragraph numbers. The script runs this merge for every pair of words in the document, at both levels, and checks it against a comparison of all pairs.

An index that stores plain word positions can answer the same queries from a sorted list of the positions at which sentences begin, here 1, 11 and 20, and of paragraphs, here 1 and 20. A binary search of that list turns a word position into its sentence number: position 12 lies between 11 and 20, so it is in sentence 2.

### Positions and stop words

When stop words are removed from the index, positions must still be counted as if the words were there, or phrases containing them will match the wrong text. Counting the original word positions lets `"department of defense"` be answered as *department* at $p$ and *defense* at $p + 2$, with the gap standing for the removed *of*. The check never looks at position $p + 1$, so *department for defense*, or any other word between the two, would match too.

This site's search engine goes one step further. It counts positions with stop words included and also keeps the stop words' own positions, in a separate table that only phrase matching reads (`stop_positions` and `_phrase_ok` in `app/search.py`). So `"department of defense"` needs *of* itself at $p + 1$, and *department for defense* does not match. Positions are kept per field, so a phrase must lie within one field, such as the title or the body, to match. The site's query language has quoted phrases but no proximity operator. [[how-this-search-works|How This Search Works]] gives the details, and [[stop-words|Stop Words]] weighs this design against the others.

## The cost of positions

A positional index pays for its exact answers in space. It stores an entry for every occurrence of every term rather than one per document, so its size grows with the total length of the collection, not with the number of distinct term-document pairs. In Cranfield, the 1,400 documents produce 122,935 document-level postings and 243,353 positions, about twice as many (1.98 times).

The ratio is the average number of times a term occurs in a document that contains it, and it rises with document length. Cranfield's documents average about 174 words (this page's arithmetic: 243,353 tokens over 1,400 documents). Manning, Raghavan and Schütze (2008, §2.4.2, p. 43) note that the average web page has fewer than 1,000 terms, while SEC stock filings, books and some epic poems easily reach 100,000. A term that occurs once in every 1,000 words gets one posting with one position in a 1,000-word document, and one posting with about 100 positions in a 100,000-word document: two orders of magnitude more space for the same document-level posting. Positions can be compressed too (§2.4.2, pp. 42–43); [[index-compression|Index Compression]] shows them stored as gaps between successive occurrences and coded like docID gaps. Even so, the authors' rules of thumb are that a positional index is two to four times as large as a non-positional one, and that a compressed positional index is about one third to one half the size of the raw text (p. 43).

Processing costs more too. With positions, the number of items a Boolean query may have to check is bounded by the number of tokens in the collection, $T$, rather than by the number of documents, $N$: the complexity of a Boolean query becomes $\Theta(T)$ rather than $\Theta(N)$ (§2.4.2, p. 43). The authors add that most applications have little choice but to accept this, since users expect phrase and proximity search. The cost falls hardest on phrases made of common words. A phrase query such as `"the who"` must walk the long position list of *the* to find a phrase that occurs in few documents.

## Combined phrase, nextword and positional indexes

Biwords and positions can be combined, using each where it is cheaper. Manning, Raghavan and Schütze (2008, §2.4.3, p. 43) describe a combination strategy that answers some phrase queries from a phrase index, or only a biword index, and the rest from the positional index. Which phrases to put in the phrase index is the design question. Phrases known to be common in recent queries are one choice, but the authors argue that the most expensive phrases to evaluate are those whose words are common while the phrase is comparatively rare. Their illustration: adding *Britney Spears* to the phrase index might speed that query up by a factor of about 3, since most documents that mention either word contain the phrase, while adding *The Who* might speed its query up by a factor of 1,000. The second entry is the more valuable, even for a less common query.

The search for a practical combination ran through several structures. A **nextword index** records, for each term, the terms that follow it in a document (Manning, Raghavan and Schütze, 2008, §2.4.3, p. 44). Bahle, Williams and Zobel (2002) start from previous research showing that nextword indexes evaluate phrase queries quickly but are twice as large as conventional inverted files. Their remedy was an auxiliary nextword index beside a conventional inverted file, which evaluated phrase queries in half the time of the inverted file alone, for a space overhead of 10 percent of the inverted file's size. Williams, Zobel and Bahle (2004) added a partial phrase index, since it is not feasible to index all phrases. With a partial nextword index, a partial phrase index and a conventional inverted index together, they report phrase queries evaluated in a quarter of the time needed with the inverted file alone, for additional space of 26 percent of its size; Manning, Raghavan and Schütze (p. 44) describe the workload as a typical mixture of web phrase queries and the baseline as a positional index. Both papers' figures are as their abstracts state them.

Indexing common-word pairs, as described in [[stop-words|Stop Words]], applies the same idea to phrases that contain stop words. The Cranfield measurement is consistent with that targeting, on this page's reading: the biword false positives are concentrated in phrases with stop words.

## Proximity in ranking: the smallest window

Positions also serve ranking. Manning, Raghavan and Schütze (2008, §7.2.2, pp. 144–145) observe that users, especially of free-text web search, prefer a document in which most or all of the query terms appear close together, because this is evidence that the document's text is focused on the query. Their measure is the width $\omega$, in words, of the smallest window of the document that contains every query term. The book's illustration is a document consisting of *The quality of mercy is not strained* and the query *strained mercy*: the smallest window runs from *mercy* at position 4 to *strained* at position 7, so $\omega = 4$. The smaller $\omega$ is, the better the document matches; a document missing a query term can be given an enormous $\omega$, and $\omega$ can enter a scoring function as one more feature (p. 145).

**Example (the smallest window on the three documents).** For the free-text query *to be question*, document 2 has the tighter window, $\omega = 4$ against $\omega = 6$ in document 1, and document 3 has none. The postings are *to* `1, 5`, *be* `2, 6` and *question* `10` in document 1, and *to* `4`, *be* `5` and *question* `2` in document 2. Document 3 lacks *question*.

- In document 1 every window must contain position 10, the only *question*. The nearest *to* before it is at 5 and the nearest *be* at 6, so the smallest window is positions 5 to 10, six words: *to be that is the question*.
- In document 2 every window must contain position 2. The only *to* is at 4 and the only *be* at 5, so the smallest window is positions 2 to 5, four words: *question is to be*.

A Boolean AND treats the two documents alike. A ranking function that rewards a small $\omega$ puts document 2 first. The widths come from a search over all windows in the script, which also reproduces the book's $\omega = 4$.

Later models turn proximity into weighted features. Tao and Zhai (2007) study five proximity measures and report, on five TREC collections, that one of them is highly correlated with relevance and that adding it to the KL-divergence language model and to Okapi BM25 significantly improves retrieval. [[term-dependence-models|Term Dependence Models]] scores ordered and unordered windows of query terms, the ranked counterparts of the phrase and proximity operators. A dense retriever that encodes each passage as one vector keeps no positions at all, and [[limits-of-single-vector-retrieval|Limits of Single-Vector Retrieval]] counts queries whose exact tokens decide relevance, quoted phrases among them, as a case where a lexical ranker is the better first stage or a necessary partner. Positions also let a system build query-dependent snippets and highlight matched terms. On this page's reading, these later uses are a reason to store positions even where only a minority of queries are quoted phrases.

## Terms used on this page

- **Phrase query**: a query for words adjacent and in order, usually written in quotation marks.
- **Proximity query**: a query for words within a given distance of each other, in either order; `w1 /k w2` asks for *w1* within $k$ words of *w2*.
- **Biword**: a pair of consecutive words indexed as one term. An **extended biword** is a noun, any number of function words, and a noun, indexed as one term.
- **Phrase index**: an index whose terms include word sequences of more than one word; a biword index is the two-word case.
- **False positive**: a document that matches the evaluated query, such as a conjunction of biwords, without containing the phrase asked for.
- **Positional index**: an inverted index whose postings list, for each document, the positions at which the term occurs.
- **Window**: in the proximity merge, the positions of the second term within $k$ of the current position of the first. In ranking, the **smallest window** $\omega$ is the width in words of the shortest stretch of a document containing every query term.
- **Nextword index**: an index that records, for each term, the terms that follow it in a document.

## Worked problems

Problems 1 and 2 are adapted from Exercises 2.8 and 2.9 of Manning, Raghavan and Schütze (2008, p. 44), with a new phrase and new postings, and solved in this page's own words. Problem 3 asks the question of Exercise 2.10 (p. 44) of the three-document collection. The script checks every answer.

**Problem 1 (adapted from Exercise 2.8).** Assume a biword index. Give an example of a document that is returned for the query `"high school teacher"` although it does not contain the phrase, and say how a positional index rejects it.

*Solution.* The biword index evaluates the query as `"high school" AND "school teacher"`, so any document that contains both biwords in different places is returned. The way to build one is to use the middle word twice: once after *high* and once before *teacher*, with something else in between. One such document is

```text
She left high school to become a school teacher.
```

Counting words from 1, it contains *high school* at words 3 and 4 and *school teacher* at words 8 and 9, so both biwords' postings lists include it. The three words *high school teacher* never occur in a row: the *school* that follows *high* is followed by *to*, and the *school* that precedes *teacher* is preceded by *a*. A positional index has *high* at 3, *school* at 4 and 8, and *teacher* at 9. The phrase needs *school* at $p + 1$ and *teacher* at $p + 2$ for some position $p$ of *high*. The only $p$ is 3, *school* is at 4, but *teacher* is not at 5, so the document is rejected.

**Problem 2 (adapted from Exercise 2.9).** A positional index holds these postings for three documents, in the form `term: document: positions`:

```text
angels:  3: 88, 156, 410        5: 44, 230            8: 300, 512
fools:   3: 5, 21, 140          5: 40, 97, 310        8: 7, 200, 455
fear:    3: 89, 300             5: 45, 120, 231       8: 301, 600
in:      3: 23, 64, 143, 350    5: 12, 42, 99, 260    8: 15, 202, 390
rush:    3: 22, 141, 290        5: 41, 180            8: 9, 201, 456
to:      3: 91, 157, 402        5: 46, 232, 333       8: 302, 513, 700
tread:   3: 92, 158             5: 47, 234            8: 304, 514
where:   3: 30, 87              5: 43, 150            8: 299, 640
```

Which documents match (a) `"fools rush in"` and (b) `"fools rush in" AND "angels fear to tread"`?

*Solution.* (a) Documents 3, 5 and 8. The phrase needs *fools* at some position $p$, *rush* at $p + 1$ and *in* at $p + 2$. For each position of *fools*, look up $p + 1$ in the positions of *rush*, and if it is there, $p + 2$ in the positions of *in*:

| Document | *fools* at $p$ | *rush* at $p + 1$? | *in* at $p + 2$? | Phrase at |
|---|---|---|---|---|
| 3 | 5 | 6: no | | |
| 3 | 21 | 22, yes | 23, yes | 21 |
| 3 | 140 | 141, yes | 142: no | |
| 5 | 40 | 41, yes | 42, yes | 40 |
| 5 | 97, 310 | 98, 311: no | | |
| 8 | 7 | 8: no | | |
| 8 | 200 | 201, yes | 202, yes | 200 |
| 8 | 455 | 456, yes | 457: no | |

The phrase occurs once in each document. Document 3 shows the near miss a document-level index cannot see: *fools rush* at 140 and 141 is followed by some other word at 142, and *in* comes one word later, at 143.

(b) Document 5 only. The second phrase needs *angels* at $q$, *fear* at $q + 1$, *to* at $q + 2$ and *tread* at $q + 3$.

- Document 3: *angels* at 88 is followed by *fear* at 89, but *to* is at 91, not 90. *Angels* at 156 and 410 have no *fear* at 157 or 411. No match.
- Document 5: *angels* at 44 is followed by *fear* at 45, *to* at 46 and *tread* at 47. The phrase occurs at 44. (*Angels* at 230 is followed by *fear* at 231 and *to* at 232, but *tread* is at 234, not 233.)
- Document 8: *angels* at 300 is followed by *fear* at 301 and *to* at 302, but *tread* is at 304, not 303. *Angels* at 512 has no *fear* at 513. No match.

So `"angels fear to tread"` matches document 5 alone, and the conjunction of the two phrases is the intersection of $\{3, 5, 8\}$ and $\{5\}$, which is document 5. There the text runs *fools rush in where angels fear to tread* from position 40 to 47, with *where* at 43. Three of the six failed starts in (b) fail only at the third or fourth word, which is why a phrase check must test every offset and cannot stop after the first pair.

**Problem 3 (the question of Exercise 2.10, on the three-document collection).** On the three-document collection, describe the documents returned by `to /k be` and by `question /k be` for every positive whole number $k$.

*Solution.* `to /k be` returns documents 1 and 2 for $k = 1$ and all three documents for every $k \ge 2$. `question /k be` returns nothing for $k \le 2$, document 2 for $k = 3$, and documents 1 and 2 for every $k \ge 4$.

A document matches `w1 /k w2` exactly when $k$ is at least the smallest distance between a position of the first word and a position of the second. So each document has a threshold, and the answer changes only at the thresholds. The table gives each document's positions and thresholds:

| Document | Positions | Smallest distance *to*, *be* | Smallest distance *question*, *be* |
|---|---|---|---|
| 1 | *to* 1, 5; *be* 2, 6; *question* 10 | $\lvert 1 - 2 \rvert = 1$ | $\lvert 10 - 6 \rvert = 4$ |
| 2 | *to* 4; *be* 5; *question* 2 | $\lvert 4 - 5 \rvert = 1$ | $\lvert 2 - 5 \rvert = 3$ |
| 3 | *to* 3, 6; *be* 1, 9 | $\lvert 3 - 1 \rvert = 2$ | no *question* |

For *to* and *be* the thresholds are 1, 1 and 2, which gives the two answers stated. For *question* and *be* they are 4 and 3, and document 3 can never match, which gives the three answers stated. Raising $k$ never removes a document, so each query's answers form a chain that grows with $k$ and then stays fixed.

## Phrases made only of common words are the expensive ones

Word order is information that document-level postings discard, and every method on this page pays to keep it. A biword index pays in dictionary size, ten times the word dictionary on Cranfield, and its biword conjunctions still returned 27.6 percent false positives on three-word phrases. A positional index answers phrase, proximity, sentence and paragraph queries exactly, with merges of sorted position lists inside each document, at about twice the postings on Cranfield's short documents and, by Manning, Raghavan and Schütze's estimate, two to four times in general.

Where that cost lands is the page's own synthesis of these cases. A positional index can find a phrase only through its words, so the work is set by the least common of them: every candidate start comes from that word's positions, and each other word costs one lookup. A phrase is cheap when any of its words is rare, and expensive when all its words are common, however rare the phrase itself is. A biword built on a stop word shares a word that ties nothing down, which is where the false positives came from; the six-word phrase had one candidate start, from *or*; `"the who"` has no rare word to start from and must walk the long position list of *the*; and precomputing *The Who* as a phrase entry removes exactly that case. The schemes described here start from the rare end and store in advance the combinations of common words.

[[parsing-boolean-queries|Parsing and Evaluating Boolean Queries]] shows how a typed string with phrases and operators becomes a tree an index can evaluate. [[boolean-query-optimization|Optimizing Boolean Queries]] develops the rarest-first order for whole queries. [[term-dependence-models|Term Dependence Models]] turns phrase and window matches into ranking features, and [[how-this-search-works|How This Search Works]] shows the phrase check in this site's engine.

## References

- Bahle, D., Williams, H. E., and Zobel, J. (2002). Efficient phrase querying with an auxiliary index. In *Proceedings of SIGIR 2002*, 215–221. Abstract only.
- Cleverdon, C. W. (1967). The Cranfield tests on index language devices. *Aslib Proceedings*, 19(6), 173–194.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §1.4 with Example 1.1 (p. 15), §2.4 with Figures 2.11 and 2.12, Example 2.1 and Exercises 2.8–2.10 (pp. 39–44), and §7.2.2 (pp. 144–145). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Tao, T., and Zhai, C. (2007). An exploration of proximity measures in information retrieval. In *Proceedings of SIGIR 2007*, 295–302. Abstract only.
- Williams, H. E., Zobel, J., and Bahle, D. (2004). Fast phrase querying with combined indexes. *ACM Transactions on Information Systems*, 22(4), 573–594. Abstract only.
