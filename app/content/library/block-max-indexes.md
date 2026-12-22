---
title: Block-Max Indexes
summary: Storing an upper bound for every block of a postings list, and using it to skip without losing exactness. Why block maxima in WAND's pivot test are unsafe, shown on two lists; Block-Max WAND with shallow and deep cursor movements; a proof of its safety from the lemma for MaxScore and WAND; a full trace on five Reuters lists; what skipping needs from an index, Lucene's design included; and postings scored, postings decoded and the cost of the block table on Reuters-21578 and on this site's index. Worked problems run the correct algorithm where the shortcut failed, work one block check by hand, and price the table.
tags: information retrieval, query processing, dynamic pruning, block-max index, WAND, indexing
parent: efficient-query-processing
---

A **block-max index** (Ding and Suel, 2011) stores, for each block of a postings list, the largest contribution in that block. Adding those maxima into WAND's pivot test is unsafe. **Block-Max WAND**, which keeps WAND's pivot and then checks the block maxima at it, is proved here to return exactly the top $k$ for any stored bounds at least the true maxima, so maxima rounded up to 8 bits stay exact. On Reuters-21578 (30 samples of 50 headline queries, medians; BM25, $k = 10$, blocks of 64) it scored 8.3 percent of the postings against WAND's 9.7, and decoded 81 percent against 84. Limits: both collections are small; on this site's 679-page index such blocks added almost nothing; and in the Python script Block-Max WAND was slower than WAND.

WAND judges a whole postings list by its single best posting. On the Reuters query `palladium platinum nickel bullion krugerrand`, the list of *platinum* is judged by 11.8369, its largest contribution, reached in story 1521, although the list's first four postings never contribute more than 6.7243. [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] traces WAND on this query. A bound that describes the best posting of a list describes most of the list poorly, and a bound for each stretch of the list would let WAND pass over the weak stretches, provided it can use such bounds without losing its guarantee of returning exactly the top $k$.

A **block-max index** (Ding and Suel, 2011) provides those bounds. It cuts every postings list into blocks of a fixed number of postings and stores, for each block, the largest contribution among its postings. **Block-Max WAND** is WAND with a second test on those block maxima. The second test has to be placed with care, because the most obvious way to use the new numbers is wrong, as two small lists below show. Placed correctly, it is safe, and with version 8.0, in March 2019, it became the default query evaluation of Apache Lucene, which Grand, Muir, Ferenczi and Lin (2020, section 3) call "the world's most popular search library".

This page assumes [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]], whose setting, notation ($s_t(d)$, $U_t$, $\theta$, the tie rule), safety lemma and statement of WAND are used without being repeated, and the per-block table of [[skip-pointers|Skip Pointers]]. It is the home of the block-max index, Block-Max WAND and its proof of safety, shallow and deep cursor movements, and the cost of block metadata. It follows Ding and Suel (2011, sections 3 and 5), Tonellotto, Macdonald and Ounis (2018, section 3.4 and Algorithm 3.3), and, for Lucene, Grand and coauthors (2020, section 3). Every number not credited to a paper is computed by `tools/experiments/query-processing/block-max-indexes.py`, which asserts on every query and every block size that the result equals the exhaustive top $k$.

## A block-max index adds one bound per block

Compressed postings lists are already stored in blocks. Ding and Suel (2011, section 2.1) describe the layout: postings are packed in blocks of, say, 64 or 128, each of which can be decompressed separately, and an extra table keeps the last docID of each block, so that a search for a docID can pass over a whole block without decoding it. [[skip-pointers|Skip Pointers]] works the same table, and [[modern-postings-compression|Modern Postings Compression]] the codes that fill the blocks. Ding and Suel add one entry to that table. In their words, the block-max index "stores the maximum impact score for each block of a compressed inverted list in uncompressed form" (abstract).

Write $U_{t,j}$ for the **block upper bound** of block $j$ of the list of term $t$: the largest contribution $s_t(d)$ among the postings of that block. The list's upper bound $U_t$, as [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] defines it, is the largest of its block bounds. With blocks of 4 postings, the five lists of the running example become:

| List | Block | docIDs | Last docID | Block maximum |
|---|---|---|---|---|
| *palladium* | 1 | 1467, 1521, 1792, 1795 | 1795 | 11.6261 |
| *palladium* | 2 | 8079 | 8079 | 10.8247 |
| *platinum* | 1 | 179, 260, 358, 400 | 400 | 6.7243 |
| *platinum* | 2 | 1467, 1521, 1792, 1795 | 1795 | 11.8369 |
| *platinum* | 3 | 2224, 3686, 5361, 7392 | 7392 | 11.1748 |
| *platinum* | 4 | 8079, 8515, 8567, 9254 | 9254 | 11.7725 |
| *platinum* | 5 | 9403, 9561, 9709 | 9709 | 10.8976 |
| *nickel* | 1 | 601, 1467, 1521, 2645 | 2645 | 11.4768 |
| *nickel* | 2 | 3192, 4071, 5209, 5876 | 5876 | 7.7317 |
| *nickel* | 3 | 6113, 6518, 7189, 7662 | 7662 | 11.9005 |
| *nickel* | 4 | 7820 | 7820 | 10.9351 |
| *bullion* | 1 | 351, 983, 2070, 2230 | 2230 | 10.6555 |
| *bullion* | 2 | 2442, 3773, 5605, 5637 | 5637 | 5.6283 |
| *bullion* | 3 | 5646, 6033, 6418, 8459 | 8459 | 9.2255 |
| *bullion* | 4 | 8515, 9403 | 9403 | 9.3763 |
| *krugerrand* | 1 | 2442, 5646 | 5646 | 5.5680 |

Some blocks are far below their list's bound. The second block of *bullion* tops out at 5.6283 against the list's 10.6555, and the second block of *nickel* at 7.7317 against 11.9005. Others are not: a block that holds a list's best posting has the list's bound.

The block table defines a block's **range** of docIDs without reference to its contents. Block $j$ covers the docIDs greater than the last docID of block $j - 1$ and at most its own last docID. Every docID up to the list's last one falls in the range of exactly one block, whether or not the list contains it, and if the list does contain it, its posting is in that block. So for any docID $d$, the table alone gives a bound on $s_t(d)$: the maximum of the block whose range holds $d$, or zero if $d$ is beyond the list's last docID. Looking that block up needs no decoding. Ding and Suel (2011, section 5.1) call it a **shallow** movement, as against the **deep** movement of a cursor, which lands on a posting and usually has to decompress its block.

{{figure: block-maxima-oil.svg | The BM25 contributions of the 1,038 postings of the Reuters list for oil (dots), the list's upper bound (dashed line) and the maxima of its 17 blocks of 64 postings (stepped line). The steps sit close under the dashed line: every block of 64 holds at least one posting that scores near the list's best, so even the lowest block maximum, 4.19 in the short last block, is nine tenths of the upper bound, 4.64, while the mean contribution of a posting is about 3.}}

## Block maxima in WAND's pivot test are unsafe

WAND orders the cursors by docID and adds up list bounds until the sum exceeds $\theta$. The obvious improvement is to add up, in that loop, the maximum of the block each cursor is currently in. Ding and Suel (2011, section 3) warn that this "does not guarantee correctness". A small example with whole-number contributions, constructed for this page, shows the failure.

List $a$ has the postings 2: 1, 3: 1, 6: 5, 7: 1 (docID: contribution), and list $b$ has 1: 4, 9: 4. With blocks of two postings, $a$ has the blocks (2, 3) with maximum 1 and (6, 7) with maximum 5, and $b$ has one block with maximum 4. The exhaustive scores are 4, 1, 1, 5, 1 and 4 for documents 1, 2, 3, 6, 7 and 9, so the top 1 is document 6 with score 5.

Run the shortcut with $k = 1$. Document 1 is scored first: 4, so $\theta = 4$. Now the cursor of $a$ is on document 2, in a block with maximum 1, and the cursor of $b$ is on document 9. In cursor order the sums of current block maxima are 1, which does not exceed 4, and then $1 + 4 = 5$, which does. The pivot is document 9. So the cursor of $a$ is moved to its first posting at or after 9, and the list is exhausted. Document 6 has been jumped over. Only $b$ remains, its bound 4 does not exceed $\theta$, and the shortcut returns document 1 with score 4. That is the wrong answer.

The error is in what the sum was taken to mean. The pivot test must bound the score of *every* document below the pivot. The maximum of the block that the cursor of $a$ is in bounds only the documents in that block's range, 2 and 3. Document 6 is below the pivot but in the next block, whose maximum is 5. A block maximum says nothing about documents outside its own range. The correct algorithm keeps the list bounds for choosing the pivot, where the claim is about a whole stretch of the list, and uses block maxima only for docIDs known to lie in the ranges of the blocks consulted.

## Block-Max WAND checks the block maxima at WAND's pivot

Block-Max WAND finds the pivot as WAND does, with list bounds, and then asks the block tables whether any document from the pivot up to the nearest block boundary could beat the threshold. If none could, a cursor jumps past that boundary without decoding anything in between.

The algorithm follows Ding and Suel (2011, Algorithm 1 and Figure 5) and the version in Tonellotto, Macdonald and Ounis (2018, Algorithm 3.3). It repeats these steps with the lists that are not exhausted.

1. Order the lists by the docID under their cursor, and find the pivot position $p$ and the pivot $\pi$ exactly as in WAND, with the list bounds $U_t$ and with lists on the same docID kept in query order. If there is no pivot, stop. Then extend $p$ to include every later list whose cursor is also on $\pi$.
2. For each list in positions 1 to $p$, look up the block whose range holds $\pi$. Let $\beta$ be the sum of the maxima of those blocks (a list with no docID as large as $\pi$ adds nothing), and let $e$ be the smallest of their last docIDs.
3. If $\beta > \theta$ and every cursor in positions 1 to $p$ is on $\pi$: score $\pi$ in those lists, advance their cursors by one posting, and offer $\pi$ with its score.
4. If $\beta > \theta$ and some cursor in those positions is below $\pi$: move one such cursor to its first posting at or after $\pi$, as WAND does.
5. If $\beta \le \theta$: let $d'$ be the smaller of $e + 1$ and the docID under the cursor in position $p + 1$, if there is one. Choose a list in positions 1 to $p$ and move its cursor to its first posting at or after $d'$.

Step 5 is the new one. When the block maxima at the pivot do not add up to more than $\theta$, the pivot document cannot qualify. Neither can any document after it up to $e$, the first place where one of the blocks ends, because all of those documents lie in the ranges of the same blocks. And no list beyond position $p$ can reach them before its own cursor position. So one cursor may jump to $d'$, which is always beyond the pivot, where WAND could have moved the same cursor only to the pivot. The proof below establishes each of these claims.

Three choices separate the version traced here from the published listings. In step 5 it moves the list with the largest upper bound among positions 1 to $p$, the counterpart of the choice by largest IDF that Ding and Suel describe; the target $d'$ is their GetNewCandidate, the smallest of the block boundaries plus one and the next list's docID (section 5.2). In step 4, Ding and Suel's listing moves the list to the docID after the pivot. We move it to the pivot, as WAND and the version of Tonellotto, Macdonald and Ounis do: a move beyond the pivot could pass a posting of a document that has passed the block test in the same step, and the proof below needs that not to happen. And their algorithm stops scoring a document partway when its partial score shows it cannot qualify (EvaluatePartial, section 5.2). The version here scores in full, which keeps the proof short and changes no result.

### The trace on five Reuters lists

With $k = 2$ and blocks of 4, the first nine steps score the same nine stories as WAND does in [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]], and the threshold reaches 31.2542. The column $\beta$ is the sum of block maxima of step 2.

| Step | Cursors: pal, pla, nic, bul, kru | Pivot | Sum of block maxima | Action |
|---|---|---|---|---|
| 1 | 1467 179 601 351 2442 | 179 | 6.7243 | score 4.9434, enters |
| 2 | 1467 260 601 351 2442 | 260 | 6.7243 | score 6.5295, enters |
| 3 | 1467 358 601 351 2442 | 351 | 10.6555 | score 10.6555, enters |
| 4 | 1467 358 601 983 2442 | 358 | 6.7243 | score 4.0756, rejected |
| 5 | 1467 400 601 983 2442 | 400 | 6.7243 | score 6.7243, enters |
| 6 | 1467 1467 601 983 2442 | 601 | 11.4768 | score 5.2176, rejected |
| 7 | 1467 1467 1467 983 2442 | 983 | 10.6555 | score 6.3249, rejected |
| 8 | 1467 1467 1467 2070 2442 | 1467 | 34.9398 | score 31.2542, enters |
| 9 | 1521 1521 1521 2070 2442 | 1521 | 34.9398 | score 31.3290, enters |
| 10 | 1792 1792 2645 2070 2442 | 2070 | 32.6550 | move pla to the pivot |
| 11 | 1792 2224 2645 2070 2442 | 2224 | 32.6550 | move bul to the pivot |
| 12 | 1792 2224 2645 2230 2442 | 2230 | 32.6550 | move pla to the pivot |
| 13 | 1792 3686 2645 2230 2442 | 2645 | 33.4978 | move kru to the pivot |
| 14 | 1792 3686 2645 2230 5646 | 2645 | 27.9298 | ≤ $\theta$: move nic to 2646 |
| 15 | 1792 3686 3192 2230 5646 | 3192 | 24.1847 | ≤ $\theta$: move nic to 3686 |
| 16 | 1792 3686 4071 2230 5646 | 3686 | 27.6278 | ≤ $\theta$: move pla to 4071 |
| 17 | 1792 5361 4071 2230 5646 | 4071 | 24.1847 | ≤ $\theta$: move nic to 5361 |
| 18 | 1792 5361 5876 2230 5646 | 5361 | 27.6278 | ≤ $\theta$: move pla to 5638 |
| 19 | 1792 7392 5876 2230 5646 | 5876 | 27.7819 | ≤ $\theta$: move nic to 5877 |
| 20 | 1792 7392 6113 2230 5646 | 6113 | 31.9507 | move kru to the pivot |
| 21 | 1792 7392 6113 2230 end | 6113 | 31.9507 | move bul to the pivot |
| 22 | 1792 7392 6113 6418 end | 6418 | 31.9507 | move nic to the pivot |
| 23 | 1792 7392 6518 6418 end | 6518 | 31.9507 | move bul to the pivot |
| 24 | 1792 7392 6518 8459 end | 7392 | 33.9000 | move nic to the pivot |
| 25 | 1792 7392 7662 8459 end | 7662 | 34.4977 | move pla to the pivot |
| 26 | 1792 8079 7662 8459 end | 8079 | 22.5972 | ≤ $\theta$: move nic to 8080 |
| 27 | 1792 8079 end 8459 end | 8459 | 20.9980 | ≤ $\theta$: move pla to 8460 |
| 28 | 1792 8515 end 8459 end | 8515 | 21.1488 | ≤ $\theta$: move pla to 9255 |
| 29 | 1792 9403 end 8459 end | 9403 | 20.2739 | ≤ $\theta$: move pla to 9404 |
| 30 | 1792 9561 end 8459 end | 9561 | 10.8976 | ≤ $\theta$: move pla to 9710 |

Eleven of the thirty steps fail the block test. Step 14 is the first, and the second worked problem redoes it by hand. From step 14 to step 18 the cursor of *bullion* stays on story 2230 while the pivots run from 2645 to 5361. Its second block, with maximum 5.6283, covers the docIDs up to 5637, and with that block in the sum no pivot there can qualify. WAND, judging *bullion* by its list bound of 10.6555, moved that cursor to story 3773 and then to 5605, both in the second block, before moving it past the block to 6033.

On this small query the gain is slight, and the counts of decoding show where it stops:

| Method | Postings scored | Blocks decoded (of 16) | Postings decoded (of 53) |
|---|---|---|---|
| Exhaustive | 53 | 16 | 53 |
| MaxScore | 39 | 14 | 47 |
| WAND | 13 | 13 | 48 |
| Block-Max WAND | 13 | 12 | 45 |

Both forms of WAND score the same 13 postings: here the list bounds were already enough to reject everything after the two best stories. The block maxima save one step and one block. The last two columns count something that scoring does not: a cursor that lands in a block must decode it, even if it then scores nothing there. WAND scores a quarter of the postings and decodes nine tenths of them.

## Block-Max WAND is safe for any block bounds at least the true maxima

The proof that Block-Max WAND returns exactly the top $k$ checks the three conditions of the safety lemma of [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]], following that page's proof for WAND. The only new case is a jump made by step 5, and it is covered because every document the jump passes lies in the ranges of the blocks whose maxima were summed.

**Theorem.** Block-Max WAND, as stated in steps 1 to 5 and with any choice of list in steps 4 and 5, ends with the heap holding exactly the top $k$ matching documents with their exact scores, provided every stored block bound is at least the largest contribution in its block.

*Proof.* As in the proof for WAND, a cursor *passes* a posting when it moves beyond it, and *skips* it when it does so in a step that scores nothing (steps 4 and 5 here).

*Fact A.* Step 3 scores $\pi$ only when every cursor in positions 1 to $p$ is on $\pi$. Position 1 holds the smallest cursor, so all cursors are at or beyond $\pi$, and after the step all are strictly beyond it: the extension in step 1 put every cursor that was on $\pi$ among positions 1 to $p$. So offers strictly increase, which is condition 1, and every document offered so far is smaller than the docID under every cursor.

*Fact B.* Suppose a skip moves a list from docID $c$ to its first posting at or after a target $g$, where $g = \pi$ in step 4 and $g = d'$ in step 5. Let $d$ be a document with $c \le d < g$. Then the contributions to $d$ from postings that no cursor has passed sum to at most $\theta$. There are two cases.

- $d < \pi$. This is the case of WAND. An unpassed posting of $d$ lies in a list whose cursor is at or before $d$, hence below $\pi$, hence before the position at which the sum of list bounds first exceeded $\theta$. (The extension of $p$ only added lists whose cursor is on $\pi$.) The bounds of the lists before that position sum to at most $\theta$.
- $\pi \le d < d'$, which can happen only in step 5. An unpassed posting of $d$ lies in a list whose cursor is at or before $d$. Since $d$ is below $d'$, and $d'$ is at most the docID under the cursor in position $p + 1$ (and every later cursor is further on), that list is in positions 1 to $p$. For each such list, $d$ lies in the range of the block looked up in step 2: $d$ is at least $\pi$, which is beyond the last docID of the block before it, and $d \le d' - 1 \le e$, which is at most that block's last docID. So the list's contribution to $d$ is at most that block's stored bound. A list in those positions with no docID as large as $\pi$ contains no posting of $d$. Summing over positions 1 to $p$, the unpassed contributions to $d$ are at most $\beta$, and $\beta \le \theta$ in step 5.

*Fact C.* When the algorithm stops, no pivot exists, so the bounds of all lists that are not exhausted sum to at most $\theta$.

*Condition 3.* Let $d$ be a matching document that is never offered exactly. First, an offer of $d$ made while no posting of $d$ has been passed is exact. By Fact A every cursor is at or beyond $d$ when $d$ is offered, and since no posting of $d$ has been passed, every cursor of a list containing $d$ is also at or before $d$; so every such list has its cursor on $d$, and every such list is among positions 1 to $p$ by the extension in step 1, so step 3 adds every contribution. There are now two cases.

Suppose some posting of $d$ is skipped, and let $\tau(d)$ be the moment immediately before the first such movement. Before $\tau(d)$ no posting of $d$ has been passed: not by a skip, since this is the first, and not by step 3, since that would have been an offer of $d$ with no posting passed, which is exact, against the choice of $d$. So at $\tau(d)$ every posting of $d$ is unpassed, and the movement about to happen passes one of them, so it starts at some $c \le d$ and its target exceeds $d$. By Fact B, $S(d) \le \theta$. By Fact A, every document accepted so far is smaller than the docID under the cursor about to move, which is at most $d$.

Suppose no posting of $d$ is ever skipped. Then $d$ is never offered, since an offer would find all its postings unpassed and would be exact. So no posting of $d$ is ever passed, and when the algorithm stops, every list that contains $d$ has its cursor at or before $d$ and is not exhausted. By Fact C, $S(d) \le \theta$ at the stop. By Fact A every accepted document is smaller than the docID under those cursors, hence smaller than $d$. Take the stop as $\tau(d)$.

*Condition 2.* Suppose an offer of $d$ with $\sigma$ is not exact. Some list containing $d$ did not contribute, so its cursor was not on $d$, and by Fact A it was beyond $d$: the posting of $d$ had been passed. It was not passed by step 3, which would have been an earlier offer of the same document, and offers strictly increase. So it was skipped, at a moment when, as shown under condition 3, $S(d) \le \theta$. The threshold has not decreased since, and $\sigma \le S(d)$ because contributions are not negative. So $\sigma \le \theta$ with a full heap, and the offer is not accepted. Every accepted offer is therefore exact, and the lemma gives the theorem. $\blacksquare$

The proof asks one thing of the stored block numbers: each must be at least the largest contribution in its block. It need not be equal. A block maximum may be rounded up, or replaced by any larger number, and the result stays exact; only the amount of skipping suffers. That freedom is what lets the table be stored in few bits, as the measurements below price it.

## What Block-Max WAND needs from the index

Four requirements follow from the steps of the algorithm, as this page reads them.

**Moving to a docID without reading what lies between.** Every step 4 and step 5 is a jump to "the first posting at or after $g$". In a list stored as gaps this requires the last docID of each block, which is the skip data of [[skip-pointers|Skip Pointers]], and the position where each block starts. The [[modern-postings-compression|Elias–Fano representation]] offers the same operation from its upper bits, without a separate table. Inside a decoded block, the search for the first docID at least $g$ can be the galloping search of [[postings-intersection|Intersecting Postings Lists]], which probes the entries 0, 1, 3, 7, 15 and so on positions ahead of the cursor and then searches between its last two probes.

**Decoding one block at a time.** A cursor that lands in a block must decode it to find its posting. If blocks could not be decoded independently, a jump would save comparisons and no decoding. Block-max indexes reuse the blocks that list-adaptive compression already has (Tonellotto, Macdonald and Ounis, 2018, section 3.4), and so they inherit that grain. The grain limits what can be saved: a method may score a tenth of the postings and still decode most of the blocks, if the postings it needs are spread one to a block.

**A bound per block that can be read without decoding.** This is the block-max table itself. It must sit outside the compressed block, next to the last docIDs; Ding and Suel store the maxima "in uncompressed form".

**A scoring function that is known when the bound is written.** A stored maximum contribution is the maximum under one ranking function with fixed parameters. Change $k_1$ or $b$, or the collection statistics behind the IDF, and the stored numbers are no longer the true maxima. Grand and coauthors (2020, section 3) note that storing the maximum per block, as Ding and Suel describe, "fixes the scoring function at indexing time", and describe what Lucene stores instead. For each block it keeps the pairs of term frequency and document length that could yield the block's best score under any function that grows with the frequency and shrinks with the length. It discards a pair when another has at least its frequency and at most its length, and computes the block bound from the surviving pairs at query time. The pairs are kept in Lucene's skip lists, so that the bound is available for groups of 8, 64, 512, 4,096 and more blocks and a query can pass over several blocks at once. The format documentation of Lucene 9.9 lists them as the `CompetitiveFreqDelta` and `CompetitiveNormDelta` entries of the skip data, "used to safely skip score calculation for uncompetitive documents" (Apache Software Foundation, 2023).

Updates raise a fifth requirement, which this page only names. Block boundaries and block maxima describe a list as it was written. In an index that grows in immutable segments, as [[updating-an-index|Updating an Index]] describes, it follows that each segment's tables are written once, with the segment, and must be rebuilt when segments merge.

Later work varies each of these choices. Dimopoulos, Nepomnyachiy and Suel (2013) apply block maxima to MaxScore as well as to WAND and report "a factor of 2 speed-up over the best results" of Ding and Suel "with acceptable space overheads" (abstract). Mallia, Ottaviano, Porciani, Tonellotto and Venturini (2017) let the blocks vary in size. In the accounts of Tonellotto, Macdonald and Ounis (2018, section 3.4) and of Mallia and Porciani (2019, section 2), they choose each list's block boundaries so that the block bounds represent the scores beneath them as closely as possible, measured by the sum over postings of the difference between the block maximum and the posting's own score, and solve that problem approximately by dynamic programming. (The accounts cited do not state how the number or size of blocks is limited, without which blocks of one posting would be optimal.) In the same account (Tonellotto, Macdonald and Ounis, 2018, section 3.4), their experiments showed the method outperforming Block-Max WAND with a speedup of roughly 2, and a quantized form of the block bounds reduced their space by 50 percent with only a minimal loss of speed.

## Measured on Reuters-21578

The queries are the 1,500 headline queries of [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]]: 30 samples, drawn with seeds 0 to 29, each of the headlines of 50 Reuters stories chosen at random, every headline's distinct words used as a disjunctive query. Scores are BM25 and $k = 10$ unless stated. Counts are sums over a sample's queries divided by the exhaustive count, and the tables give the median over the 30 samples with the quartiles in brackets. The first table counts postings scored.

| Method | Postings scored |
|---|---|
| MaxScore | 11.7% [10.8, 12.3] |
| WAND | 9.7% [9.2, 10.2] |
| Block-Max WAND, blocks of 8 | 6.0% [5.8, 6.4] |
| Block-Max WAND, blocks of 16 | 7.0% [6.7, 7.4] |
| Block-Max WAND, blocks of 32 | 7.8% [7.4, 8.1] |
| Block-Max WAND, blocks of 64 | 8.3% [7.9, 8.7] |
| Block-Max WAND, blocks of 128 | 8.8% [8.3, 9.2] |
| Block-Max WAND, blocks of 64, maxima rounded up to 8 bits | 8.6% [8.2, 9.1] |

Block maxima reduce the postings scored at every block size, and smaller blocks reduce them more: blocks of 64 take WAND's 9.7 percent to 8.3, and blocks of 8 take it to 6.0. The same order holds in every sample, not only in the medians. In all 30 samples Block-Max WAND scored fewer postings than WAND at every block size, and fewer at each block size than at the next larger one; at blocks of 64 the mean difference from WAND was 1.35 points (paired t-test over the 30 samples, $p < 10^{-25}$), a cut of about a seventh. On no single query of the 1,500 did Block-Max WAND with blocks of 64 score more postings than WAND: it scored fewer on 1,487 and as many on 13.

The block test can fail only where, for some list up to the pivot, the block that holds the pivot has a maximum below the list's bound, or the list ends before the pivot. If every list up to the pivot had a block at the pivot with its list's bound, $\beta$ would be at least the sum of list bounds that chose the pivot, which exceeds $\theta$. (In the first worked problem the test fails at its step 4 for the second reason.) On Reuters the blocks sit close under their lists' bounds on average, as the figure of the *oil* list shows for one list. Averaged over the lists that have more than one block, a block's maximum is 0.92 of its list's bound at blocks of 64, and 0.81 at blocks of 8:

| Block size | Lists with two or more blocks | Mean of block maximum / list maximum |
|---|---|---|
| 8 | 6,009 | 0.81 |
| 16 | 4,082 | 0.86 |
| 32 | 2,625 | 0.90 |
| 64 | 1,603 | 0.92 |
| 128 | 933 | 0.94 |

Both the ratio and the share scored fall as blocks get smaller. That the closeness of block maxima to list bounds is why the gain on Reuters is modest is this page's reading; no experiment here varies the ratio alone.

The last row of the first table rounds every block maximum up to a multiple of 0.0689, so that it fits in 8 bits (255 steps reach the largest contribution in the index, 17.5572). The top 10 is still exact on every query, as the proof requires, and the share scored rises from 8.3 to 8.6 percent. Rounding cost more postings in all 30 samples, by a mean of 0.27 points (paired t-test, $p < 10^{-22}$).

For other values of $k$, with blocks of 64:

| $k$ | Block-Max WAND, blocks of 64 |
|---|---|
| 1 | 1.8% [1.7, 2.0] |
| 10 | 8.3% [7.9, 8.7] |
| 100 | 26.6% [26.2, 27.4] |
| 1,000 | 70.7% [70.2, 71.3] |

Each median is below the WAND median that [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] reports for the same $k$ on the same queries (2.1, 9.7, 28.8 and 72.8 percent), by between 0.3 and 2.2 points. The per-sample differences agree: Block-Max WAND scored fewer postings than WAND in all 30 samples at each $k$ (paired t-tests, $p < 10^{-19}$), by a mean of 0.31 points at $k = 1$, 1.35 at $k = 10$, 2.25 at $k = 100$ and 1.97 at $k = 1{,}000$.

### Postings decoded

Scoring a posting is one cost, and decoding the block it sits in is another. The second table counts the postings in every block that some cursor landed in, as a share of all the postings of the query's terms. Blocks here are an accounting device, since the lists of the experiment are not compressed, but the count is what a block-compressed index would have to decode. A block counts when a cursor first rests on a posting in it, so a list's first block always counts. A jump past a list's end decodes nothing, and looking up a block maximum decodes nothing.

| Block size | MaxScore | WAND | Block-Max WAND |
|---|---|---|---|
| 8 | 27.0% [25.3, 28.1] | 50.6% [48.9, 52.3] | 38.7% [37.1, 39.9] |
| 16 | 34.0% [32.3, 34.9] | 62.4% [60.8, 64.0] | 53.4% [52.6, 55.0] |
| 32 | 42.5% [40.9, 43.9] | 74.0% [72.9, 75.5] | 68.5% [67.1, 69.8] |
| 64 | 52.9% [51.5, 54.2] | 84.0% [82.3, 85.1] | 81.4% [79.6, 82.2] |
| 128 | 64.1% [62.7, 65.6] | 90.8% [89.9, 91.9] | 89.8% [88.2, 90.7] |

Block maxima cut decoding much less than scoring. With blocks of 64, WAND scores 9.7 percent of the postings and decodes 84 percent of them, and Block-Max WAND scores 8.3 percent and decodes 81 percent. Block-Max WAND decoded less than WAND in all 30 samples at every block size (paired t-tests, $p < 10^{-15}$), but at blocks of 64 by a mean of 2.87 points: averaged over the 30 samples, it decoded about 3 percent less than WAND and scored about 14 percent less. MaxScore decodes far less than either, about half at blocks of 64 and less than Block-Max WAND in all 30 samples at every block size, although it scores more than both. Two readings, both this page's and neither tested here, fit these counts. Reuters has 10,788 stories, and the long lists of a headline query hold a posting every few stories, so a jump of a few hundred docIDs still lands in the next block or the one after. And MaxScore consults its non-essential lists only for the candidates that the essential lists propose, while the long lists of common words are the non-essential ones. The papers point both ways. Tonellotto, Macdonald and Ounis (2018, section 3.4) report from Shan and coauthors (2012) a block-max form of MaxScore that scored more documents than Block-Max WAND and was faster, and Tonellotto, Macdonald and Ounis explain it by MaxScore's choosing the next document among the essential lists only. Dimopoulos, Nepomnyachiy and Suel (2013, section 3.2) found Block-Max WAND faster than their block-max MaxScore overall, although the MaxScore form, with many more evaluations and calls, was only slightly slower; they conclude that these counts "are not the only indicator of performance". The gap between scoring and decoding is not peculiar to Reuters either. Ding and Suel (2011, Table 2) report that on their TREC 2006 queries over GOV2, WAND evaluated under 5 percent of the documents that exhaustive evaluation scored (178,391 against 3,815,676 per query) yet still decoded 6.3 million of the 9.4 million integers per query, and Block-Max WAND decoded 2.6 million.

### What the table of maxima costs

Each block needs its last docID, 14 bits for 10,788 stories, and its maximum. Over the whole index:

| Block size | Blocks in the index | Bits per posting, 32-bit maxima | Bits per posting, 8-bit maxima |
|---|---|---|---|
| 8 | 110,629 | 7.01 | 3.35 |
| 16 | 68,059 | 4.31 | 2.06 |
| 32 | 47,362 | 3.00 | 1.44 |
| 64 | 37,446 | 2.37 | 1.14 |
| 128 | 32,789 | 2.08 | 0.99 |

Against the docIDs themselves, these are large additions. The gap codes and Elias–Fano measured on [[index-compression|Index Compression]] and [[modern-postings-compression|Modern Postings Compression]] take 6.91 bits (Elias–Fano) to 9.57 bits (variable byte) per docID of this index, so blocks of 8, which prune best, would add a table about as large as the docIDs under Elias–Fano. Most of the cost comes from short lists. Of the 29,187 lists, 27,584 fit in one block of 64, and a list of one block gains nothing from a block maximum, since it equals the list's bound. The third worked problem prices the table for the long lists alone, at 0.79 bits per posting. Ding and Suel (2011, section 6.1) report the other end of the scale: on GOV2, with blocks of 64 and 32 bits per maximum, the block maxima added about 400 megabytes to a compressed index of 8,759.

### DocID order

Ding and Suel (2011, section 6.3 and Tables 1 and 3) found that assigning docIDs so that similar pages have close IDs, by sorting pages by URL, helped Block-Max WAND most of the methods they compared for disjunctive queries. On their TREC 2006 queries its mean time fell from 27.9 to 8.89 milliseconds after reordering, while WAND's fell from 77.6 to 50.1. They attribute the gain to the scores inside a block becoming smoother, so block maxima sit closer to typical contributions.

Reuters can be tested only in the other direction, by destroying the weak order that filing sequence gives it. The docIDs were shuffled with 30 seeds, the lists rebuilt, and the 50 queries of seed 0 run again:

| Method | Filing order | Random order, median [quartiles] of 30 |
|---|---|---|
| WAND | 10.5% | 10.1% [10.1, 10.2] |
| Block-Max WAND, blocks of 64 | 8.7% | 8.5% [8.5, 8.7] |
| Block-Max WAND, blocks of 16 | 7.4% | 7.4% [7.3, 7.4] |

The medians of the 30 shuffles differ from filing order by less than half a point, and for WAND and for blocks of 64 they are lower, not higher. A reading consistent with this, and not tested here, is that filing order does not group stories by the things that set a BM25 contribution, a story's length and the term's frequency in it, so there was no smoothness inside blocks to destroy. This experiment therefore neither confirms nor contradicts the paper's finding, which concerned a URL order on web pages. It shows only that the filing order of Reuters, which makes its gamma-coded gaps about 4 percent smaller than a random order does ([[index-compression|Index Compression]]), does not help block maxima.

### This site's index

On the 320 evaluation queries of this site's search, with the BM25F contributions and the fixed set of 679 pages that [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] describes, at $k = 10$, the shares of postings scored are:

| Query set | WAND | Block-Max WAND, blocks of 64 | Blocks of 16 | Blocks of 8 |
|---|---|---|---|---|
| title | 37.6% | 37.2% | 33.6% | 30.5% |
| known-item | 25.5% | 24.9% | 23.0% | 21.2% |
| topical | 24.0% | 23.3% | 21.9% | 20.1% |

Block maxima of 64 postings added almost nothing to WAND here, under one point on each query set, and smaller blocks recovered a few points. Per query, Block-Max WAND with blocks of 64 never scored more postings than WAND: it scored fewer on 192 of the 320 queries (21 title, 140 known-item, 31 topical) and as many on the other 128 (two-sided sign test over the 192 that differ, $p < 10^{-57}$). No list of this index has more than 679 postings, so blocks of 64 divide a list into at most eleven. For an index of this size, on these measurements, term bounds do most of what pruning can do and a table of block bounds would not pay for itself. The experiment prunes only the BM25F sum; the site's full results for free-text queries also fuse a dense ranking with BM25F, as [[how-this-search-works|How This Search Works]] describes, and that part is not pruned here.

### Postings scored are not seconds

Block-Max WAND scored fewer postings than WAND and took longer in the Python script. In eight runs of the script on 22 December 2026 (Python 3.11.0, pure Python, on a shared machine whose load was not controlled), WAND took 6.6 to 7.9 milliseconds per Reuters query and Block-Max WAND 9.2 to 11.0, at $k = 10$ with blocks of 64; Block-Max WAND was the slower in every run, by a factor of about 1.4: wall-clock time by `time.perf_counter`, summed over the 1,500 queries and divided by 1,500. A reading consistent with this, and not tested here, is that each step of Block-Max WAND does WAND's work and then looks up a block in every list up to the pivot, so that the saving in postings is smaller than the added work. The measured speeds of compiled implementations are in the papers. Ding and Suel (2011, Table 1) report 225.7 milliseconds per query for exhaustive evaluation, 77.6 for WAND and 27.9 for Block-Max WAND on their TREC 2006 queries over GOV2. Grand and coauthors (2020, section 4) report that Lucene's implementation improved query evaluation by a factor of 3 to 7 on Lucene's internal benchmark suite. The advantage is not universal: in the account of Tonellotto, Macdonald and Ounis (2018, section 3.4), Crane and coauthors (2017) found on a collection of 50 million documents that WAND began to outperform Block-Max WAND on queries of four or more terms.

## What is proved here, what is cited, what the experiment shows

**Proved on this page.** That Block-Max WAND as stated returns exactly the top $k$ with exact scores, for any block bounds at least the true maxima, including bounds rounded up; and, by example, that using the maxima of the cursors' current blocks in the pivot test does not.

**Cited.** The block-max index and the algorithm, from Ding and Suel (2011), whose paper says of the jump past the block boundaries that "the proof should be obvious" (section 5.2) and gives none; the version of the algorithm in Tonellotto, Macdonald and Ounis (2018); Lucene's design, from Grand and coauthors (2020) and the Lucene documentation; every time and every count on GOV2; the variable-sized blocks of Mallia and coauthors (2017), which were not implemented here.

**Measured.** Postings scored, postings decoded and the size of the block table, on Reuters-21578 and on this site's index, with the top $k$ asserted equal to the exhaustive one on every query, block size and $k$. Wall-clock time per query in one pure-Python implementation, which depends on the machine and its load. Both collections are small. On them, at blocks of 64, block maxima cut the postings WAND scores by about a seventh on Reuters and by under a point on this site, and cut decoding little.

## Terms used on this page

- **Block.** A run of a fixed number of consecutive postings of one list, decoded together.
- **Block upper bound** $U_{t,j}$. A stored number at least the largest contribution in block $j$ of the list of term $t$; in a block-max index, that largest contribution itself.
- **Range of a block.** The docIDs above the last docID of the previous block and at most the block's own last docID.
- **Shallow movement.** Finding, from the block table alone, the block whose range holds a docID; nothing is decoded.
- **Deep movement.** Moving a cursor onto a posting, which decodes the block that holds it.
- **Postings scored.** Postings whose contribution was added to a document's score.
- **Postings decoded.** Postings in the blocks that some cursor landed in.
- **Safe.** Returning exactly the top $k$ of exhaustive evaluation, with exact scores.

## Worked problems

The first problem is posed on the two constructed lists of the section on the unsafe shortcut, the second on the running example, and the third on the Reuters index. The script recomputes every number.

**Problem 1 (the correct algorithm on the example that broke the shortcut).** Run Block-Max WAND with $k = 1$ on list $a$ (2: 1, 3: 1, 6: 5, 7: 1) and list $b$ (1: 4, 9: 4), with blocks of two postings.

*Solution.* It returns document 6 with score 5, after scoring two postings. The list bounds are $U_a = 5$ and $U_b = 4$. The block table of $a$ has last docIDs 3 and 7 with maxima 1 and 5, and that of $b$ has last docID 9 with maximum 4.

| Step | Cursors $a$, $b$ | Pivot (by list bounds) | Blocks consulted | $\beta$ | Action |
|---|---|---|---|---|---|
| 1 | 2, 1 | 1 ($b$: $4 > -\infty$) | $b$: block 1 | 4 | score document 1: 4; $\theta = 4$ |
| 2 | 2, 9 | 2 ($a$: $5 > 4$) | $a$: block 1 | 1 | $1 \le 4$: $d' = \min(3 + 1, 9) = 4$; move $a$ to its first posting at or after 4, document 6 |
| 3 | 6, 9 | 6 ($a$: $5 > 4$) | $a$: block 2 | 5 | $5 > 4$ and the cursor is on the pivot: score document 6: 5; $\theta = 5$ |
| 4 | 7, 9 | 9 ($a$: 5, then $a + b$: $9 > 5$) | $a$: none, $b$: block 1 | 4 | $4 \le 5$: $d' = 9 + 1 = 10$; move $a$ past its end |
| 5 | end, 9 | none ($b$: $4 \le 5$) | | | stop |

At step 2 the shortcut and the correct algorithm look at the same block of $a$, with maximum 1. The shortcut concluded that $a$ could add at most 1 to any document before document 9. The correct algorithm concludes only that documents 2 and 3 are out, and moves $a$ to document 4 or later, where it finds document 6. At step 4, list $a$ has no docID as large as the pivot, so it adds nothing to $\beta$. Plain WAND returns the same answer after scoring four postings. It also scores documents 2 and 3, since $U_a = 5$ exceeds the threshold of 4 when the cursor reaches document 2, and equals but does not exceed 5 only after document 6.

**Problem 2 (one block check by hand).** At step 14 of the trace the cursors are on 1792 (*palladium*), 3686 (*platinum*), 2645 (*nickel*), 2230 (*bullion*) and 5646 (*krugerrand*), and $\theta = 31.2542$. Find the pivot, the blocks consulted, $\beta$, and the movement.

*Solution.* The pivot is story 2645, $\beta = 27.9298$, and *nickel*'s cursor moves to story 3192. In cursor order the lists are *palladium* (1792), *bullion* (2230), *nickel* (2645), *platinum* (3686) and *krugerrand* (5646). The list bounds sum to 11.6261, then $11.6261 + 10.6555 = 22.2816$, then $22.2816 + 11.9005 = 34.1821 > \theta$. So the pivot list is *nickel* and the pivot is story 2645. No later cursor is on 2645.

The blocks whose ranges hold 2645 are, from the block table: block 2 of *palladium* (docIDs above 1795 up to 8079, maximum 10.8247), block 2 of *bullion* (above 2230 up to 5637, maximum 5.6283), and block 1 of *nickel* (up to 2645, maximum 11.4768). Then

$$\beta = 10.8247 + 5.6283 + 11.4768 = 27.9298 \le 31.2542.$$

Story 2645 cannot qualify, and neither can any story up to the smallest of the last docIDs, $e = \min(8079, 5637, 2645) = 2645$. The cursor in the next position is on 3686, so $d' = \min(2646, 3686) = 2646$. The list with the largest bound among the three is *nickel*, and its cursor moves to its first posting at or after 2646, story 3192. Here the block test saved little distance, because the pivot was the last docID of *nickel*'s block. What it saved was work: WAND at the same point had a pivot it could not reject and moved *bullion*'s cursor to story 3773, decoding a block whose best posting contributes 5.6283.

**Problem 3 (pricing the table).** For blocks of 64 on the Reuters index, how many bits per posting does a table of 14-bit last docIDs and 32-bit maxima cost if it is kept only for lists longer than one block?

*Solution.* About 0.79 bits per posting of those lists. Of the 29,187 lists, 27,584 have at most 64 postings. For them the dictionary's list bound is the block maximum and no table is needed. The other 1,603 lists hold 573,263 postings in 9,862 blocks. At $14 + 32 = 46$ bits a block the table takes 9,862 times 46 bits, which is 453,652 bits, or 0.79 bits per posting. With 8-bit maxima, safe by the remark after the proof, it is $9{,}862 \times 22 / 573{,}263 = 0.38$ bits. The figure of 2.37 bits in the table above charged all 37,446 blocks of the index, most of them the single block of a short list.

## A block bound rules out only its own block

A stored upper bound lets an evaluation rule out exactly the documents it covers, and no others. A list bound covers every document of its list, so WAND can choose a pivot with it; a block bound covers only its block's range, so Block-Max WAND can only test documents in that range, which is where the two-list shortcut went wrong and what the proof of safety turns on. Any number at least the true maximum keeps the result exact, so 8-bit maxima cost exactness nothing and on Reuters raised the share scored from 8.3 to 8.6 percent. Finer bounds rule out more, at a price: on Reuters, blocks of 8 took the share scored from WAND's 9.7 percent to 6.0 against 8.3 at blocks of 64, for 7.01 bits per posting of table against 2.37 with 32-bit maxima. Two limits recur. Block bounds can reject a pivot only where some block sits below its list's bound or a list ends before the pivot. On Reuters, blocks of 64 averaged 0.92 of their list's bound, which this page reads as the reason the gain was modest; on this site's index no list has more than eleven blocks of 64. And decoding goes by block, so on Reuters, at blocks of 64, Block-Max WAND still decoded 81 percent of the postings against WAND's 84.

[[modern-postings-compression|Modern Postings Compression]] works the block codes and the Elias–Fano representation that set what landing in a block costs. [[updating-an-index|Updating an Index]] measures how an index that grows in segments is merged, and so how often block tables would be rebuilt. [[caching-in-search-engines|Caching in Search Engines]] takes up another way to avoid work on a query: keeping the results and postings lists of earlier queries in memory.

## References

- Apache Software Foundation (2023). *Apache Lucene 9.9.0 API documentation*: `Lucene99PostingsFormat`. https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/codecs/lucene99/Lucene99PostingsFormat.html. Accessed 22 December 2026.
- Crane, M., Culpepper, J. S., Lin, J., Mackenzie, J., and Trotman, A. (2017). A comparison of document-at-a-time and score-at-a-time query evaluation. In *Proceedings of WSDM 2017*, 201–210. Cited from Tonellotto, Macdonald and Ounis (2018, section 3.4).
- Dimopoulos, C., Nepomnyachiy, S., and Suel, T. (2013). Optimizing top-k document retrieval strategies for block-max indexes. In *Proceedings of WSDM 2013*, 113–122. Authors' copy.
- Ding, S., and Suel, T. (2011). Faster top-k document retrieval using block-max indexes. In *Proceedings of SIGIR 2011*, 993–1002. Authors' copy.
- Grand, A., Muir, R., Ferenczi, J., and Lin, J. (2020). From MaxScore to Block-Max WAND: The story of how Lucene significantly improved query evaluation performance. In *Advances in Information Retrieval (ECIR 2020), Part II*, Lecture Notes in Computer Science 12036, 20–27. Springer. Authors' preprint; section numbers follow it.
- Mallia, A., Ottaviano, G., Porciani, E., Tonellotto, N., and Venturini, R. (2017). Faster BlockMax WAND with variable-sized blocks. In *Proceedings of SIGIR 2017*, 625–634. Cited from Tonellotto, Macdonald and Ounis (2018, section 3.4) and Mallia and Porciani (2019, section 2).
- Mallia, A., and Porciani, E. (2019). Faster BlockMax WAND with longer skipping. In *Advances in Information Retrieval (ECIR 2019)*. Springer. https://doi.org/10.1007/978-3-030-15712-8_52. Authors' copy.
- Shan, D., Ding, S., He, J., Yan, H., and Li, X. (2012). Optimized top-k processing with global page scores on block-max indexes. In *Proceedings of WSDM 2012*, 423–432. Cited from Tonellotto, Macdonald and Ounis (2018, section 3.4).
- Tonellotto, N., Macdonald, C., and Ounis, I. (2018). Efficient query processing for scalable web search. *Foundations and Trends in Information Retrieval*, 12(4–5), 319–500. Authors' copy of 23 November 2018; section and algorithm numbers follow it.
