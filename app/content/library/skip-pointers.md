---
title: Skip Pointers
summary: Shortcuts stored in a postings list that let an intersection pass over entries that cannot match. The skip-aware merge and why it never misses a match, traced on 49 multiples of 3 with a diagram and an interactive stepper; skip spacing as a balance of skip checks against single steps, with the square-root rule derived from a cost model and tested on 10,000 random docIDs; Pugh's randomized skip lists; where skipping cannot help; how its payoff has changed with hardware; skipping by block in compressed indexes. Worked problems on unions, a traced intersection with and without skips, and the cost model.
tags: information retrieval, Boolean retrieval, algorithms, indexing
parent: boolean-retrieval
---

A skip pointer in a postings list records a later entry's docID; an intersection follows it only when that docID is no greater than the one sought, so no match is passed over. Intersecting the 49 multiples of 3 up to 147 with 40, 41, 90 and 141, skips every 7 entries cut 49 operations to 32. A cost model for $L$ postings searched for $x$ docIDs puts the best spacing at $\sqrt{L/x}$ entries; the textbook's $\sqrt{L}$ rule is the one-docID case. On 10,000 random docIDs (30 seeds), measured minima fell near those spacings, and keeping $\sqrt{L}$ for 100 docIDs cost about three times the best. Limits: skips do not help union, are hard to keep in changing lists, and have sped up or slowed queries, depending on hardware.

An intersection of a long postings list with a short one spends most of its work on entries that cannot match. Take a list of the 49 multiples of 3 from 3 to 147 and a list of four docIDs, 40, 41, 90 and 141. The [[postings-intersection|merge]] answers 90 and 141 after 49 comparisons, one for nearly every entry of the long list. Yet the short list rules out whole stretches of the long one at a glance: it holds nothing between 41 and 90, so none of the long list's entries from 42 to 87 can match. Binary and galloping search would jump over such stretches, but they need to reach any position of the long list directly. In a compressed list each number occupies a variable number of bits or bytes, so that kind of random access is not possible (Zobel and Moffat, 2006, §10, p. 27). The intersection must jump ahead in a list that it reads in order. Skip pointers let it do so.

A **skip pointer** gives it the means. It is a shortcut stored at a position of a postings list, naming a later position and the docID found there. When the intersection is about to step past an entry smaller than the docID it seeks, it first looks at the skip pointer. If the stored docID is still no greater than the one sought, every entry in between is smaller still and can be passed over unread. Skip pointers are added when the index is built and used when queries are answered. Manning, Raghavan and Schütze (2008, §2.3, p. 36) introduce them by asking whether an intersection can usually run in time sublinear in the lengths of its lists, and answer that it can, "if the index isn't changing too fast."

This page assumes [[postings-intersection|Intersecting Postings Lists]], which defines the merge and counts its comparisons, and its last sections use the gaps of [[index-compression|Index Compression]]. It is the home of skip pointers, the skip-aware merge, the square-root rule for spacing skips and the cost model behind it. It follows Manning, Raghavan and Schütze (2008, §2.3, pp. 36–37, and the notes of §2.5, pp. 46–47), Pugh (1990) for skip lists as a general data structure, and Zobel and Moffat (2006, §10) and the Lucene documentation for skipping in compressed lists.

## The skip-aware merge never passes over a match

The skip-aware intersection is the merge of two sorted postings lists with one change: when the pointer at the smaller docID is about to advance, it first tries a skip. Manning, Raghavan and Schütze (2008, §2.3, p. 37, Figure 2.10) give it in this form:

1. If the docIDs at both pointers are equal, add the docID to the result and advance both pointers.
2. If the docID at pointer $p_1$ is smaller than the docID at $p_2$, and $p_1$'s position has a skip pointer whose target docID is **no greater than** the docID at $p_2$, follow the skip. Repeat while that remains true.
3. If $p_1$ is smaller and no skip can be taken, advance $p_1$ by one entry.
4. Symmetrically, if the docID at $p_2$ is smaller, try $p_2$'s skip pointers before advancing one entry.

They note that several variants are possible, "depending on when exactly you check the skip pointer" (p. 36). The counts on this page follow the page's script, which counts the test of lines 8 and 9 of Figure 2.10 once when it is the same test: a **docID comparison** is one pass through the main loop, one three-way comparison of the docIDs at the two pointers, and a **skip check** is one test of whether a skip pointer's target is no greater than the other docID. A position without a skip pointer costs no check. The cost of an intersection is the sum of the two.

The condition "no greater than" is what makes skipping safe. Suppose the pointer in the long list sits at an entry smaller than $d$, the docID at the other pointer, and the skip pointer's target holds $t \le d$. Each entry strictly between the current position and the target is smaller than $t$, because the list is sorted and holds each docID once, so it is smaller than $d$. It cannot equal $d$, and it cannot equal any later docID of the other list either, since those are larger than $d$. Nor can it equal an earlier docID of the other list: the merge passed each of those because it was matched or smaller than the long list's entry at that time, so it is smaller than every entry from the current position on. No passed-over entry belongs in the result. The target itself is not passed over: the pointer lands on it and compares it on the next pass through the loop, so a target equal to $d$ is still found. One stored docID thus speaks for every entry before it in the skip's span, and that is all the merge needs to rule the span out.

## Tracing skips every 7 entries on the 49-entry list

On the 49 multiples of 3 intersected with 40, 41, 90 and 141, skips every 7 entries cut 49 operations to 32. The skips run from every seventh entry to the seventh after it: 3 → 24, 24 → 45, 45 → 66, 66 → 87, 87 → 108 and 108 → 129. The entry 129 has no skip, since the list ends before a seventh entry after it. The table traces the merge.

| Long list | Short list | Action |
|---|---|---|
| 3 | 40 | 3 < 40, and the skip target 24 ≤ 40: skip to 24 |
| 24 | 40 | the next skip target, 45, is greater than 40, so step through 27, 30, 33, 36, 39 |
| 42 | 40 | 42 > 40: advance the short list to 41, then to 90 |
| 42 | 90 | no skip at 42: step to 45 |
| 45 | 90 | skip target 66 ≤ 90: skip to 66, then 87 ≤ 90: skip to 87 |
| 87 | 90 | the next skip target, 108, is too far: step to 90 |
| 90 | 90 | equal: add 90 |
| 93 | 141 | step through 96, 99, 102, 105 to 108 |
| 108 | 141 | skip target 129 ≤ 141: skip to 129 |
| 129 | 141 | step through 132, 135, 138 to 141 |
| 141 | 141 | equal: add 141 |

The plain merge needs 49 comparisons for this pair of lists. The skip-aware version makes 24 docID comparisons and 8 skip checks, 4 of which succeed, for 32 in all. The failed checks at 24 and 87 are each made twice, once to end a run of skips and again before the single step that follows, which is one of the choices about when to check that Figure 2.10 fixes. The diagram lays the long list out in rows of seven, one row per skip span, so each skip pointer runs from the start of one row to the start of the next.

{{figure: skip-path.svg | The 49-entry list in rows of seven. Solid arrows are the four skips followed; dashed arrows are skip pointers not taken. Outlined entries were compared, dotted ones never were, and the filled entries 90 and 141 are the answer. Notice that whole rows 1, 3, 4 and 6 are passed over after at most one comparison.}}

The demo runs the same intersection. It can change the spacing, so the counts can be watched as they move, and it can switch to the *Brutus* and *Calpurnia* lists of [[postings-intersection|Intersecting Postings Lists]]. Those lists, of 8 and 4 postings, are too short for skips to help: the plain merge takes 8 comparisons, the spacings of 2 and 3 cost 10 operations and those of 5 and 7 cost 9, and the longer spacings place no skips at all.

{{demo: postings-merge | Stepping the skip-aware intersection. With a skip every 7 entries the run ends at 24 docID comparisons and 8 skip checks; with no skips it takes 49 comparisons. The crossed-out entries are those jumped over.}}

The saving on this pair is modest because the long list is short. The cost model below shows how it grows: for a million postings searched for one docID, the model's cost at the best spacing is about 2,000 operations against a million for the merge.

The trace also shows where skips run out. A skip can be taken only from a position that has one. At 42 the pointer sits between skip positions, so it must step forward one entry at a time until it reaches 45, and at 93 it steps five times to reach 108. Denser skips shorten that stepping, but each covers less ground and each costs a check. That tension sets the spacing.

## Too many skips and too few

The spacing of skip pointers is a trade-off, and both extremes lose. Manning, Raghavan and Schütze (2008, §2.3, p. 37) state it: "More skips means shorter skip spans, and that we are more likely to skip. But it also means lots of comparisons to skip pointers, and lots of space storing skip pointers." Fewer skips mean fewer of those comparisons, "but then long skip spans which means that there will be fewer opportunities to skip."

**Example (a skip pointer on every entry).** A skip pointer on every entry of the 49-entry list costs 56 operations, more than the plain merge's 49. With a skip at every entry, the docID comparisons for the four docIDs fall from 49 to 8, but every position now has a skip to check, and 48 skip checks are added. The saving in comparisons is spent on checks.

The page's script runs the same query at a range of spacings:

| Spacing | Skip pointers | DocID comparisons | Skip checks | Skips followed | Total |
|---|---|---|---|---|---|
| none | 0 | 49 | 0 | 0 | 49 |
| 1 | 48 | 8 | 48 | 44 | 56 |
| 2 | 24 | 10 | 26 | 21 | 36 |
| 3 | 16 | 13 | 19 | 13 | 32 |
| 5 | 9 | 17 | 11 | 7 | 28 |
| 7 | 6 | 24 | 8 | 4 | 32 |
| 10 | 4 | 31 | 5 | 2 | 36 |
| 14 | 3 | 36 | 4 | 1 | 40 |
| 24 | 2 | 49 | 2 | 0 | 51 |

At the dense end, checks swamp the saving. At the sparse end, a skip every 24 entries is never usable, since each target overshoots the docID sought, and the two checks only add to the 49 comparisons of the plain merge. The cheapest spacing for this query lies between them, at 5.

## The square-root rule balances skip checks against single steps

For a list of $L$ postings, a skip every $\sqrt{L}$ entries is where the cost of checking skips equals the cost of stepping, in the simplest case. In words: longer skips mean fewer checks but more single steps at the end of each search, and the sum is least where the two are equal.

**The formal version.** Suppose a list of $L$ postings has a skip pointer every $s$ entries, so it has about $L/s$ of them, and the intersection must move the pointer from the start of the list to a docID near its end. The pointer follows skips until the next one would overshoot, at a cost of about one check per skip, and then steps through at most $s$ entries one at a time. The cost is therefore at most about

$$C(s) = \frac{L}{s} + s.$$

The first term falls as the skips get longer and the second rises. Setting the derivative to zero,

$$C'(s) = -\frac{L}{s^{2}} + 1 = 0 \quad\text{gives}\quad s = \sqrt{L},$$

and the second derivative $2L/s^3$ is positive, so this is a minimum, with cost $C(\sqrt{L}) = 2\sqrt{L}$. For $L = 10{,}000$, the best spacing is 100 entries, and reaching the end of the list takes about 200 operations instead of 10,000.

This is the heuristic Manning, Raghavan and Schütze (2008, §2.3, p. 37) give: for a postings list of length $P$ (this page's $L$), use $\sqrt{P}$ evenly spaced skip pointers, so that each skip spans about $\sqrt{L}$ entries. The 49-entry list used $\sqrt{49} = 7$. They report that the heuristic "has been found to work well in practice", and add that it "can be improved upon; it ignores any details of the distribution of query terms." The model shows what that omission costs.

### When the other list has several docIDs

An intersection seldom looks for a single docID. If the short list has $x$ docIDs spread through the long list, the pointer makes $x$ separate searches, each over a gap of about $L/x$ entries. Each search begins wherever the previous match left the pointer, usually between skip positions, so it first steps to the next skip position. It ends by stepping from the last usable skip to the target. Each of the two stretches averages about $s/2$ entries. Skip positions come every $s$ entries, and a docID placed at random in the list is equally likely to fall at each of the $s$ offsets from the skip position before it. Its distance back to that skip position, the offset $r$, is then one of $0, 1, \dots, s - 1$ with equal probability, with mean $(s - 1)/2$. Its distance forward to the next one is $s - r$ for an offset $r \ge 1$ and 0 when it is already at a skip position, with mean $(s - 1)/2$ as well. A search therefore costs about $s - 1 \approx s$ single steps on average, and the cost becomes about

$$C(s) = x\left(\frac{L/x}{s} + s\right) = \frac{L}{s} + x s,$$

which is least at $s = \sqrt{L/x}$, with cost $2\sqrt{Lx}$. In words: the more docIDs there are to find, the more searches end in single steps, so shorter skips pay. The $\sqrt{L}$ rule is the case $x = 1$.

On the 49-entry list with four docIDs, $\sqrt{49/4} = 3.5$, and the cheapest spacing is nearby: 5, at 28 operations, with 4 (not in the table) next at 31. The match is only rough, because two of the four docIDs, 40 and 41, are adjacent rather than spread out.

### Measured on 10,000 random docIDs

On larger lists, the measured minima fall near the spacings the model predicts. In the page's experiment, a list of $L = 10{,}000$ random docIDs drawn from a collection of a million is intersected with $x = 1$, 10 or 100 random docIDs, at 40 spacings from 1 to 5,000. The cost counted is docID comparisons plus skip checks. Each point is the median of 30 seeded runs, with the interquartile range shaded.

{{figure: spacing-cost.svg | Cost of the skip-aware intersection against skip spacing, on log scales, for 1, 10 and 100 docIDs sought in a list of 10,000. Notice that each curve is U-shaped and that its minimum falls near the dotted line for the square root of L divided by x: spacing 100 for one docID, 32 for ten, 10 for a hundred.}}

The table gives the medians beside the model's values.

| DocIDs sought, $x$ | Best spacing in the sweep (40 spacings) | Model $\sqrt{L/x}$ | Median cost at best | Model $2\sqrt{Lx}$ | Median cost at $s = 100$ | Plain merge |
|---|---|---|---|---|---|---|
| 1 | 100 | 100 | 92 | 200 | 92 | 4,387 |
| 10 | 32 | 32 | 613 | 632 | 1,026 | 9,105 |
| 100 | 11 | 10 | 2,202 | 2,000 | 6,502 | 10,017 |

Within the sweep, the best spacings are the model's, or one entry from it. The minima are shallow, so the exact best spacing depends on which spacings are tried. For a single docID the median cost stays between 87 and 96 at every spacing tried from 63 to 110. Spacings outside the sweep can do slightly better than the best inside it, such as 110 at 87 (against 92) for one docID and 30 at 610 (against 613) for ten, so the minima are better described as falling near the predicted spacings than at them.

For a single docID the measured cost is about half the model's bound of 200. The model sends the pointer to the end of the list and charges a full span of single steps, but a random docID lies on average halfway along the list, and the final stepping averages about $s/2$ entries. Where that docID falls varies from run to run, which is why the costs for one docID spread widely. For the plain merge, whose cost is set by where that docID falls in the long list, the interquartile range runs from 1,497 to 5,992 comparisons. For 100 docIDs, keeping the $\sqrt{L}$ spacing of 100 costs 6,502 operations, about three times the 2,202 at the best spacing. The script is `tools/experiments/boolean/skip_pointers.py`.

The spacing is fixed when the index is built, before any query is known, so no single spacing is best for every query. The $\sqrt{L}$ rule fits the case where the other list is very short. Processing a query's terms from the shortest list up, as [[boolean-query-optimization|Optimizing Boolean Queries]] describes, keeps the running result no longer than the shortest list, which moves real queries toward that case.

### Space

Each skip pointer stores a docID and a position, and the $\sqrt{L}$ rule adds only $\sqrt{L}$ of them to a list of $L$ postings: 100 pointers for a list of 10,000, or 1,000 for a list of a million. Relative to the list, the overhead shrinks as the list grows, from 1 percent at 10,000 postings to 0.1 percent at a million, counted in entries rather than bytes.

## Pugh's skip lists: many levels, chosen at random

A single level of skips still leaves the pointer stepping through up to a span of entries; skip lists in the algorithms literature add more levels. Pugh (1990, p. 668) builds the idea up from a sorted linked list, where a search may have to examine every node. If every other node also points two ahead, a search examines no more than $\lceil n/2 \rceil + 1$ nodes. If every $2^i$-th node points $2^i$ nodes ahead, the number of nodes examined falls to $\lceil \log_2 n \rceil$, "while only doubling the number of pointers." The catch, in Pugh's words, is that "insertion and deletion would be impractical". Pugh gives no reason there; the pattern suggests one: inserting one node shifts the position of every node after it, and with it the number of pointers each should carry.

Pugh's remedy is to keep the proportions of the levels and give up their regularity. Half the nodes are level 1, a quarter level 2, an eighth level 3, and so on, but each node's level is chosen at random when it is inserted and "need never change", so insertions and deletions "require only local modifications" (p. 668). Pugh named the result: "Because these data structures are linked lists with extra pointers that skip over intermediate nodes, I named them skip lists." The expected cost of a search is $O(\log n)$ (pp. 671–673). Manning, Raghavan and Schütze (2008, §2.5, pp. 46–47) call Pugh's the main paper on the subject in the algorithms literature: multilevel skip pointers give expected $O(\log P)$ access to a list of $P$ postings, the same expected efficiency as a tree, "with less implementational complexity."

The postings lists of a static index do not need Pugh's randomness, which exists to make insertion cheap; their skips are written once, when the index is built. That observation is this page's, and it is consistent with the textbook's single evenly spaced level: with no insertions, the regular pattern costs nothing to keep. Two levels do appear in practice, as the Lucene format described below shows.

## Where skipping cannot help

Skip pointers help only where entries can be ruled out unread: an intersection, or the subtracted list of AND NOT, and only on the lists they were built for.

- **Union.** An OR query must output every posting of both lists, so there is nothing to pass over: every entry a skip would jump is an entry of the result (Manning, Raghavan and Schütze, 2008, §2.3, p. 37; Problem 1 below works the reason).
- **AND NOT.** By the same argument, `x AND NOT y` can skip in the list being subtracted, whose entries smaller than the current docID of the kept list cannot remove anything, but not in the list being kept, every entry of which must be output or ruled out one by one. This follows from the safety argument above; it is the page's derivation, not the textbook's.
- **Intermediate results.** Skip pointers exist only on the stored postings lists. The intermediate result of a query with more than two terms is built while the query runs and has none, so in Figure 2.10 its `hasSkip` test always fails (§2.3, p. 37).
- **Lists that keep changing.** "Building effective skip pointers is easy if an index is relatively static; it is harder if a postings list keeps changing because of updates." The textbook adds that "[a] malicious deletion strategy can render skip lists ineffective" (§2.3, p. 37). Lucene sidesteps the difficulty: as [[index-construction|Index Construction]] describes, new documents go into new segments and existing segments are merged, so each segment's lists, and their skip data, are written whole rather than edited in place. That last step is this page's inference from the documented segment scheme.

## Whether skipping pays depends on what decoding and fetching cost

The cost model counts comparisons, and comparisons are not the whole cost of a query: a skip saves comparisons and decoding, but its entries take space, and a list must still be fetched before it can be skipped through. Read together, the measurements in the literature changed sign as the machines changed (the reading is this page's; the sources follow).

Moffat and Zobel (1996) added "an internal index in each compressed inverted list" of a retrieval system for "nearly two million short documents". By their abstract, the scheme cuts "the CPU component of query response time" for conjunctive Boolean and ranked queries: it "adds less than 20% to the size of the compressed inverted file", yet it can "reduce processing time for Boolean queries of 5–10 terms to under one fifth of the previous cost", and "ranked queries of 40–50 terms can be evaluated in as little as 25% of the previous time". Manning, Raghavan and Schütze (2008, §2.5, pp. 46–47) call it the classic presentation of skip pointers for information retrieval and summarize it as conjunctive queries running about five times faster.

Six years later the result had turned. Bahle, Williams and Zobel (2002, p. 217), as Manning, Raghavan and Schütze (2008, §2.5, p. 47) report them, found that with modern CPUs skip lists slow search down, because they expand the size of the postings lists and disk I/O dominates. Zobel and Moffat (2006, §10, p. 27) describe the same turn from the inside. Their skipping scheme divided each compressed list into chunks with a descriptor that showed whether a chunk could matter to a ranked query; a chunk that could not was never decoded. "However, all chunks still need to be fetched." They report that skipping gave "worthwhile performance gains" in their experiments at the time, and that "since then, processors have become much faster, while disk access times have not greatly improved, and the benefits provided by skipping have eroded."

Then it turned back. Strohman and Croft (2007), in Manning, Raghavan and Schütze's account (§2.5, p. 47), again show good gains from skipping, in a system designed for the large memories and multiple cores of processors of 2007. The textbook's verdict is a condition rather than a rule: "In practice, the effectiveness of using skip pointers depends on various system parameters." The pattern across the four results, which is this page's reading of them, is that a skip saves the work of decoding and comparing what it passes over, so it pays while that work costs more than fetching the list: on the slower processors of 1996, and again in 2007 with lists held in memory. It fails to pay when fetching dominates, as Bahle et al. reported in 2002.

## Skipping in compressed, block-based lists

A compressed list is where skips are needed most and where they are hardest to place. Postings are stored as [[index-compression|gaps]], the differences between consecutive docIDs, and a gap can be turned back into a docID only by adding up all the gaps before it. A skip into the middle of such a list must therefore carry two things: the docID at its target, so the merge can test it, and the place in the file where decoding can resume, so the decoder can start there with the right running sum. Lucene's skip data stores a close counterpart for each block: `DocDelta`, the step to the block's last docID, which "helps know by how much the doc ID should be incremented in case the block gets skipped", and `DocFPDelta`, a file-pointer delta (Apache Software Foundation, 2024).

Systems described since Ding and Suel (2011), Lucene 10.0 (2024) among them, skip whole blocks. Ding and Suel (2011, §2.1) describe inverted lists "often split into blocks of, say, 64 or 128 docIDs, such that each block can be decompressed separately", with an extra table that stores, for each block, its maximum (or minimum) docID uncompressed. If a block's largest docID is smaller than the docID being sought, the block is passed over without being decompressed. The stored docID per block plays the part of a skip pointer's target, and the block plays the part of a skip span.

Lucene is a documented example, and its layout has changed between versions. The postings format of Lucene 9.9 packs docIDs in blocks of 128 and keeps multi-level skip data with one entry per block, for terms that occur in at least 128 documents, saved "at the end of each term's postings" (Apache Software Foundation, 2023). The format of Lucene 10.0 keeps the blocks of 128 but moves the skip data in among them, on two levels: one entry before every block, and one before every 32 blocks, that is, every $32 \times 128 = 4{,}096$ documents (Apache Software Foundation, 2024). Two regular levels, one dense and one sparse, follow the deterministic pattern Pugh starts from, with a factor of 32 between levels instead of 2, and they shorten the stepping that a single level leaves.

Ranked retrieval stores more in the same table. **[[block-max-indexes|Block-max indexes]]** (Ding and Suel, 2011) add, for each block, the maximum impact score of its postings, the largest contribution any of them makes to a document's score, "thus enabling us to skip large parts of the lists" (abstract) when a query needs only the top results. Lucene 10.0's skip entries carry the same kind of information, "used to safely skip score calculation for uncompetitive documents" (Apache Software Foundation, 2024). [[dynamic-pruning-with-maxscore-and-wand|Dynamic Pruning with MaxScore and WAND]] gives the algorithms that use such bounds.

The idea also travels beyond text. Malkov and Yashunin (2020, §1) describe their [[hnsw|HNSW]] graph index for nearest-neighbor search as "an extension of the probabilistic skip list structure" of Pugh (1990), "with proximity graphs instead of the linked lists": a search starts in a sparse upper layer and descends to denser ones.

## Terms used on this page

- **Skip pointer**: a shortcut stored at a position of a postings list, naming a later position and the docID there.
- **Skip spacing** (or skip span): the number of entries between consecutive skip positions, $s$ on this page.
- **DocID comparison**: one pass through the merge's main loop, comparing the docIDs at the two pointers.
- **Skip check**: one test of whether a skip pointer's target is no greater than the docID sought.
- **Single step**: advancing a pointer by one entry, when no skip can be taken.
- **Self-indexing inverted file**: Moffat and Zobel's name for a compressed inverted file with an internal index in each list.
- **Block**: a run of postings, such as 128 docIDs, compressed so that it can be decoded on its own.
- **Block maximum**: a value stored per block, either its largest docID (for skipping) or its largest score contribution (for ranked pruning).

## Worked problems

Problem 1 is Exercise 2.5 of Manning, Raghavan and Schütze (2008, §2.3, p. 38), restated and solved in our own words. Problem 2 is adapted from their Exercise 2.6 (p. 38) with new numbers. Problem 3 is the site's own, on the cost model of this page.

**Problem 1.** Why are skip pointers of no use for a query of the form `x OR y`?

*Solution.* Because a union must output every posting of both lists, and a skip exists to avoid looking at postings. In an intersection, a skip is safe because the docIDs it jumps over are all smaller than the docID at the other pointer, so none of them can be in the result. In a union those same docIDs are all in the result, each one, and the algorithm must read every one of them to write it out. The union merge of [[postings-intersection|Intersecting Postings Lists]] therefore touches every posting of both lists whatever shortcuts they carry, and no skip can be followed without losing output.

**Problem 2.** One term of a two-word query has the 16 postings

```text
2, 5, 9, 13, 17, 21, 25, 29, 33, 38, 52, 64, 95, 101, 133, 170
```

and the other has the single posting 52. How many comparisons does the intersection make (a) with plain postings lists and (b) with skip pointers at the spacing $\sqrt{L}$?

*Solution.* (a) Eleven. The plain merge compares 52 with 2, 5, 9, 13, 17, 21, 25, 29, 33 and 38, advancing the long list each time, and then with 52 itself, which matches. Both pointers advance, the short list is used up, and the loop ends. The five postings after 52 are never read.

(b) With $L = 16$ the spacing is $\sqrt{16} = 4$, so skip pointers sit on the entries at positions 1, 5 and 9 of the list: 2 → 17, 17 → 33 and 33 → 95. The entry 95, at position 13, would point 4 further, past the end of the list, so it has no skip. The skip-aware merge then runs:

| Long list | Short list | Action |
|---|---|---|
| 2 | 52 | 2 < 52, and the skip target 17 ≤ 52: skip to 17 |
| 17 | 52 | the skip target 33 ≤ 52: skip to 33 |
| 33 | 52 | the skip target 95 > 52: no skip; step to 38 |
| 38 | 52 | no skip pointer at 38: step to 52 |
| 52 | 52 | equal: add 52 |

The pointer visits five entries instead of eleven. How many comparisons that is depends on what is counted, and the two common conventions give different numbers:

- Counting as this page does, there are 4 docID comparisons at the two pointers (2, 33, 38 and 52 against 52; the entry 17 is passed through in a run of skips) and 4 skip checks (17 and 33 succeed; 95 fails once to end the run and once more before the single step). That is 8 operations.
- Counting each distinct pair of docIDs that is compared once, there are 6: 52 against 2, 17, 33, 95, 38 and 52.

Either way the skips save work, 8 or 6 operations against 11. The saving comes from the two skips that are followed, which pass over six entries: 5, 9 and 13, then 21, 25 and 29.

**Problem 3.** A postings list has $L = 1{,}000{,}000$ entries, and it is intersected with a list of $x = 100$ docIDs spread through it. Under the cost model $C(s) = L/s + xs$, find the best spacing and its cost. What does the $\sqrt{L}$ spacing cost for this query, and what does the plain merge cost?

*Solution.* The best spacing is $s = 100$, at a cost of about 20,000 operations. The derivative is $C'(s) = -L/s^{2} + x$, which is zero at $s = \sqrt{L/x} = \sqrt{10{,}000} = 100$. It is negative for smaller $s$ and positive for larger, so this is the minimum. There

$$C(100) = \frac{1{,}000{,}000}{100} + 100 \times 100 = 10{,}000 + 10{,}000 = 20{,}000 = 2\sqrt{Lx}.$$

The two terms are equal at the minimum, which is what "balancing skip checks against single steps" means. The $\sqrt{L}$ rule gives $s = 1{,}000$, and

$$C(1{,}000) = \frac{1{,}000{,}000}{1{,}000} + 100 \times 1{,}000 = 1{,}000 + 100{,}000 = 101{,}000,$$

about five times the best. Almost all of that cost is single steps: each of the 100 searches ends with about 1,000 of them. The plain merge reads the long list to about its end, about 1,000,000 comparisons, so even the mismatched spacing is about ten times cheaper than no skips and the matched one about fifty times cheaper. These are values of the model, not measurements. The experiment above measured the same pattern at $L = 10{,}000$, where keeping the spacing at $\sqrt{L}$ cost about three times the best for $x = 100$.

## A skip pays when the work it saves costs more than the facts it stores

A skip pointer lets the merge pass over a stretch of a sorted list because one stored docID, the target's, bounds every entry before it. On the 49-entry list, six such docIDs cut 49 operations to 32, and the best spacing, $\sqrt{L/x}$ in the cost model, is where the checks spent on skips equal the single steps still taken. The same trade runs through the rest of the page, as this page reads its sources: a few stored facts about a stretch of a list (its last docID, the file position where it starts, its largest score) let a reader rule the stretch out without decoding or comparing it, and they pay only while that saved processor work costs more than storing, fetching and checking them. That is why a skip on every entry loses to no skips at all, why skipping cut the CPU component of query time in 1996, slowed search in 2002 when disk I/O dominated, and paid again in 2007 with lists held in memory, and why compressed lists skip by blocks whose maxima are stored uncompressed.

[[boolean-query-optimization|Optimizing Boolean Queries]] chooses the order in which a query's lists are intersected from the dictionary alone, so that the other list stays short, the case in which skips pay most. [[block-max-indexes|Block-Max Indexes]] extend the per-block table to score bounds and prove that ranked retrieval can skip blocks and still return the exact top results. [[modern-postings-compression|Modern Postings Compression]] works the block codes whose blocks the skips pass over.

## References

- Apache Software Foundation (2023). *Apache Lucene 9.9.0 API documentation*: `Lucene99PostingsFormat`. https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/codecs/lucene99/Lucene99PostingsFormat.html. Accessed 20 December 2026.
- Apache Software Foundation (2024). *Apache Lucene 10.0.0 API documentation*: `Lucene912PostingsFormat`. https://lucene.apache.org/core/10_0_0/core/org/apache/lucene/codecs/lucene912/Lucene912PostingsFormat.html. Accessed 20 December 2026.
- Bahle, D., Williams, H. E., and Zobel, J. (2002). Efficient phrase querying with an auxiliary index. In *Proceedings of SIGIR 2002*, 215–221. Cited from Manning, Raghavan and Schütze (2008, §2.5).
- Ding, S., and Suel, T. (2011). Faster top-k document retrieval using block-max indexes. In *Proceedings of SIGIR 2011*, 993–1002. Authors' copy.
- Malkov, Y. A., and Yashunin, D. A. (2020). Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs. *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 42(4), 824–836. https://doi.org/10.1109/TPAMI.2018.2889473. Preprint arXiv:1603.09320 (v4, 2018); the section number follows it.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §2.3 with Figure 2.10 and Exercises 2.5 and 2.6 (pp. 36–38) and §2.5 (pp. 46–47). Cambridge University Press. Online edition (2009); page numbers follow it.
- Moffat, A., and Zobel, J. (1996). Self-indexing inverted files for fast text retrieval. *ACM Transactions on Information Systems*, 14(4), 349–379. Abstract only.
- Pugh, W. (1990). Skip lists: A probabilistic alternative to balanced trees. *Communications of the ACM*, 33(6), 668–676.
- Strohman, T., and Croft, W. B. (2007). Efficient document retrieval in main memory. In *Proceedings of SIGIR 2007*, 175–182. Cited from Manning, Raghavan and Schütze (2008, §2.5).
- Zobel, J., and Moffat, A. (2006). Inverted files for text search engines. *ACM Computing Surveys*, 38(2), article 6, §10 (pp. 26–27).
