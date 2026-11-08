---
title: Skip Pointers
summary: Shortcuts stored within postings lists that let an intersection jump over entries that cannot match. How the skip algorithm works, a traced example, the square-root placement heuristic and its trade-off, and how skipping works in compressed, block-based indexes.
tags: information retrieval, Boolean retrieval, algorithms, indexing
topic: boolean-retrieval
---

The [[postings-intersection|merge algorithm]] advances through two postings lists one entry at a time. When one list is short and the other long, nearly all of that work is wasted: the pointer in the long list walks past thousands of docIDs that cannot possibly match, because the short list contains nothing in their range. **Skip pointers** let the algorithm jump over such stretches. At intervals along a postings list, a skip pointer records a later position in the list and the docID found there. If that docID is still no larger than the docID being sought, everything in between can be skipped.

Skip pointers are added when the index is built and used during intersection. This article describes the algorithm, traces an example, and explains the trade-off that determines where to place them, following Manning, Raghavan, and Schütze (2008, §2.3) and Moffat and Zobel (1996).

## The algorithm

The skip-aware intersection is the ordinary merge with one change. When the pointer at the smaller docID is about to advance, it first checks for a skip:

1. If the docIDs at both pointers are equal, add the docID to the result and advance both pointers.
2. If the docID at pointer $p_1$ is smaller than the docID at $p_2$:
   - if $p_1$ has a skip pointer and the docID at the skip's target is **no greater than** the docID at $p_2$, follow the skip, and repeat while that remains true;
   - otherwise, advance $p_1$ by one entry.
3. Symmetrically, if the docID at $p_2$ is smaller, try $p_2$'s skip pointers before advancing one entry.

The condition "no greater than" is what makes skipping safe. If the skip's target docID is at most the docID being sought, every docID between the current position and the target is smaller still, so none of them can match.

## A traced example

Take a long postings list containing every multiple of 3 from 3 to 147, which has 49 entries, and a short list containing 40, 41, 90, and 141. The intersection is 90 and 141. Place a skip pointer every 7 entries along the long list, so the skips run 3 → 24, 24 → 45, 45 → 66, 66 → 87, 87 → 108, and 108 → 129.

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

The plain merge needs 49 comparisons for this pair of lists. The skip-aware version makes 24 docID comparisons and 8 skip checks, 4 of which succeed, for 32 in all. (The failed checks at 24 and 87 are each made twice, once to end a run of skips and again before the single step.) The saving here is modest because the long list is short. For a list of a million postings and a query term with a handful, the proportion skipped is far larger.

The example also shows a limitation. Skips can only be taken from positions that have skip pointers. At 42, the pointer is between skip positions, so the algorithm must step forward one entry at a time until it reaches one. Denser skips reduce this stepping but cover less ground each. Multi-level structures get both, combining short skips at the lowest level with long skips above them that span many short ones.

## Where to place the skips

Placement involves a trade-off (Manning, Raghavan, and Schütze, 2008, §2.3):

- **Many short skips** give many opportunities to skip, but each skip covers little ground. They also cost more comparisons, since a skip check happens at every skip position, and more space to store.
- **Few long skips** are cheap to store and check, but a long skip is often unusable, because its target overshoots the docID being sought, and between skips the algorithm falls back to stepping one entry at a time.

A simple heuristic that works well in practice is to place $\sqrt{L}$ evenly spaced skip pointers on a list of length $L$, so that each skip spans about $\sqrt{L}$ entries. The example above used $\sqrt{49} = 7$. The heuristic balances the two costs. In the worst case, reaching any position takes about $\sqrt{L}$ skips plus up to $\sqrt{L}$ single steps, so about $2\sqrt{L}$ steps rather than $L$. It ignores the distribution of query terms, and more refined placements exist, but it is a reasonable default.

Skip pointers have three further limitations:

- **They do not help union.** A union must output every posting from both lists, so there is nothing to skip. AND NOT can skip in the list being subtracted, but not in the list being kept.
- **They are easiest to build in static indexes.** Inserting postings into a list changes the positions skips point to. In a dynamic index, skip pointers are usually rebuilt when segments are merged rather than maintained continuously (see [[index-construction|index construction]]).
- **Their benefit depends on hardware.** A skip saves comparisons but costs storage and memory traffic. If a whole postings list must be read from disk anyway, the time saved in comparisons may be small compared with the time spent reading. The benefit is largest when lists are in memory and the comparison work dominates.

## Skipping in compressed indexes

In a real index, postings are [[index-compression|compressed]] as sequences of gaps, and a gap can only be turned into a docID by adding up all the gaps before it. A skip pointer in a compressed list must therefore record two things: the docID at its target and the byte offset where decoding can resume. With both, the intersection can jump into the middle of a compressed list and continue decoding from there. Moffat and Zobel (1996) introduced this design, calling the result a **self-indexing** inverted file, and showed that it made queries substantially faster despite the extra space.

Modern systems store postings in fixed-size compressed blocks, typically of 128 docIDs, and keep for each block the largest docID it contains. Skipping then means skipping whole blocks: if a block's largest docID is smaller than the docID being sought, the block is never decompressed. Lucene has long used multi-level skip data over such blocks, and recent versions use a simpler two-level layout stored alongside the postings. Ranked retrieval extends the idea further. **Block-max indexes** also store, for each block, the highest score any document in it can receive, so a query that only needs the top results can skip blocks that cannot contain any of them (Ding and Suel, 2011). The basic principle of skip pointers is unchanged: store a little extra information so that most of a long list is never examined.

## References

- Ding, S., and Suel, T. (2011). Faster top-k document retrieval using block-max indexes. In *Proceedings of SIGIR 2011*, 993–1002.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 2.3. Cambridge University Press.
- Moffat, A., and Zobel, J. (1996). Self-indexing inverted files for fast text retrieval. *ACM Transactions on Information Systems*, 14(4), 349–379.
