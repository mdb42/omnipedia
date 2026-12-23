# Information Retrieval, part 17: Knowledge Stores and Memory for Language Models under the revised guide (2026-12-22)

Part 17 of the Information Retrieval collection revises the part page, its five articles and its ten reading notes.
It came after part 16 ([2026-12-22-ir-learning-to-rank-methods.md](2026-12-22-ir-learning-to-rank-methods.md), #409).
Parts are merged one at a time (owner, 2026-12-21). It is the first part beyond the textbook material, and the first
with reading notes in the reading order.

## Method

The method was the same as in parts 3 to 16. Every writer and reviewer was a Claude Opus 5.5 subagent: one writer and
one reviewer per page, with the same writer making the fix round. Part 16 added these lessons to the brief:

- Errors on the old page are found by checking it against its sources, not assumed absent.
- A count of wins is not a test; a comparison over runs gets a test or says it has none.
- A number computed in a scratch file is moved into the page's script, with an assert, before the page states it.
- Two-person names take an en dash (Kullback–Leibler, Plackett–Luce).

Reading notes had their own rules: no script, the note's own arithmetic on a paper's tables marked as the note's and
reproduced by the reviewer, a summary of at most 80 words, and every claim about another paper cited to that paper,
never to a library page. One rule was set for the whole part during the work: no note says what the planned page
memory-for-language-model-agents "will draw on"; the part page lists planned pages.

**Scripts that check the pages.** The five article scripts in `tools/experiments/knowledge-stores/` end by checking
that each value they show appears on their page. No script checks the part page; its writer listed the article and
script behind each number the site computed. In the fix round each article's writer owned their page's script: they
added asserts for the numbers the review found unchecked, appended only, with every earlier output line unchanged.

**Baseline.** The main session first ran every script on the base commit (a4c69b37). Four passed. Generative
Retrieval stopped at section 4: its nine trained runs, kept in the system's temporary directory, had been removed, and
the script asserts they exist. Its writer added a `--from-json` mode that recomputes from the committed
`data/generative-retrieval.json` what the file allows (medians and interquartile ranges, differences of means, query
185's nDCG@10 from the stored rankings and the judgments, the seed-0 identifiers and node sizes, the worked problems)
and checks the rest as stored values (paired tests, decoding counts, the forgetting table, the query-185
probabilities). It never writes the file. The default path is unchanged; the one call it gains, to a check shared
with the new mode, is untested until the runs are retrained (about ten hours on this machine; the owner's decision).

**Re-checks.** Nine fix rounds added results or new sourced claims and went back to their reviewers:
- Entity Linking's per-split sign test, moved from a scratch file into the script: none remaining.
- Knowledge Graph Embeddings' rank-sum and paired tests, `in_topic` and self-loop counts: none.
- GraphRAG's p-values and empowerment results from Table 6: none.
- MemGPT's fixed 50-question set and the baselines scored at 700 documents in the released code: none.
- Generative Agents, Reflexion and Voyager added one code or source fact each: Voyager's was checked by the main
  session in the released code; none remaining.
- CoALA's MemGPT mapping, now resting on the MemGPT paper: one remaining, a Table 2 wording the review itself had
  supplied ("no selection stage", which Section 5 contradicts for Voyager); the cells now quote "propose".
- Mem0's margins and the conditional A-Mem sentence: none.
- LongMemEval's values read from Tables 4 and 9: none.

**Shared pass.** It removed "library unit" and "unit-1" wording from the README and the docstrings of `sitegraph.py`
and `dsi.py`, described the pinned graph's `course:` field as a grouping field of the pinned commit (code names and
output unchanged), renamed the MemGPT note's "In this part of the collection" label and refreshed the bibliography
lock.

**Final run.** Every script was run once more at the branch head, in its own detached worktree, and all passed:
Knowledge Graphs, Knowledge Graph Embeddings, Entity Linking and Entity-Oriented Search in full, Generative Retrieval
with `--from-json` (145 values). No tracked file changed. Memos, reviews and diffs are in
`vault-claude/ir-knowledge-stores-and-memory-2026-12-22/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Knowledge Stores and Memory for Language Models | 1,636 | 6,061 |
| Entity Linking | 8,362 | 9,477 |
| Knowledge Graphs | 8,582 | 9,578 |
| Entity-Oriented Search | 7,423 | 8,142 |
| Knowledge Graph Embeddings | 8,061 | 9,374 |
| Generative Retrieval: The Model as the Index | 12,964 | 13,756 |
| Language Models as Knowledge Bases? | 3,191 | 4,155 |
| From Local to Global (GraphRAG) | 3,348 | 4,222 |
| Generative Agents | 4,110 | 5,565 |
| MemGPT | 3,705 | 5,380 |
| Reflexion | 2,929 | 4,154 |
| Voyager | 2,916 | 4,356 |
| Cognitive Architectures for Language Agents | 2,622 | 4,724 |
| Mem0 | 3,666 | 5,699 |
| Evaluating Very Long-Term Conversational Memory (LoCoMo) | 3,067 | 4,937 |
| LongMemEval | 3,076 | 5,160 |
| Total | 79,658 | 104,740 |

Words are counted with `wc -w` over the whole file. Eight notes passed the guide's 4,000-word flag for notes; each
memo says why, and each reviewer judged the length earned by new evidence (released code, version comparisons,
conditions the old notes had dropped).

Values checked by the article scripts, before and after:

| Page | Before | After |
|---|---:|---:|
| Entity Linking | 51 `chk` calls, 21 `chk3` rows, 18 asserts | 52, 21 and 21, plus the sign-test block |
| Knowledge Graphs | 108 values, 20 asserts | 108 and 35 |
| Entity-Oriented Search | 85 | 97, plus 3 asserts |
| Knowledge Graph Embeddings | 124 values, 23 asserts | 135 and 37 |
| Generative Retrieval | the default path could not run | 145 with `--from-json` |

Every results paragraph is within 130 words by the lint counter. The pages no longer use "unit" as a structural
level.

## What the reviews found

The reviews found 52 must-fixes across the fifteen articles and notes, plus 1 in the re-checks, and 9 on the part page.

**Claims about this site's experiments that the data did not support.**
- *Entity Linking:* sign-test results came from a scratch file; "untrained" contradicted the page's "pretrained";
  "reproduces the pattern the literature reports" set a 0.0008 F1 gain beside published gains of 2.70 to 6.60
  accuracy points; on this site the links were written by language models, not people.
- *Knowledge Graph Embeddings:* rank-sum, paired-test and count results came from a scratch file; the opening dropped
  that all of the reverse rule's advantage is on links with a known reverse (0.001 against at least 0.096 on the
  rest), and "short of convergence" was never measured. The old page's "`in_topic` pages mostly link to each other"
  was false (113 of 802 pairs), and WN18RR does hold nine self-loops, none in a test query.
- *Knowledge Graphs:* the writer's "correction" of Cypher's path semantics was wrong (Cypher repeats no edge but may
  repeat a node; Angles et al., 2017); containment holds "on every graph"; the linear bound is "from one source
  node". Several counts the page states were printed but not asserted.
- *Entity-Oriented Search:* the closing named a cause (the title weight) that the body says was not tested.
- *Generative Retrieval:* the opening compared the designs without the training budget (12 epochs), under which the
  body says the ordering holds.

**Sources misread, or reported one-sidedly.**
- *LAMA:* 32.3 is a mean P@1 over relations, not a share of facts; the overall gap averages three relation types, not
  the two the sentence named; DrQA's 63.5 is in Section 5, not Table 2.
- *GraphRAG:* the old opening credited GraphRAG with win ranges that every corpus-wide method shares, including
  graph-free map-reduce; a v1 sentence was quoted without its first clause.
- *MemGPT:* the document-QA lead is one question in 50 from a single run, and v1 placed MemGPT below GPT-4.
- *Reflexion:* "130 of 134" was with the hand-written evaluator; the programming baseline is one GPT-4 sample, not
  the same number of trials; the repository link was dead.
- *CoALA:* the MemGPT mapping did not hold against the MemGPT paper; Table 2 cells, a hedge and part of the version
  history had been lost.
- *Voyager:* the chest-deposit exclusion covers one task the code writes itself, not every deposit task.
- *Entity Linking:* WLM is Milne and Witten's own name; BLINK's Table 7 drops were recall, not accuracy.
- *LoCoMo:* the example conversation's sessions with turns end in October 2023; Mem0 does name its tokenizer.
- *Mem0:* Table 2 has no category columns.
- *LongMemEval:* rank merging is slightly above values alone in top-10 accuracy with sessions.

**Library pages used as sources.** The drafts of MemGPT, Reflexion and CoALA cited other library notes for claims
about papers (Mem0, Generative Agents, MemGPT). Each now cites the paper, or the claim was removed (Letta's dispute,
which no consulted published work records).

**New findings the reviews confirmed.** Several notes now report what the released code or data show beside the
paper. Two bear on how the field's memory benchmarks are read, and both pages give them as the site's reading:
- *Mem0:* Table 2's overall judge scores are question-weighted means of Table 1's columns, for all six systems within
  0.01, only if the columns labelled single-hop, multi-hop, open-domain and temporal hold 282, 96, 841 and 321
  questions, which are LoCoMo's multi-hop, open-domain, single-hop and temporal categories. The next-best assignment
  misses by 1.06. The reviewer reproduced the fit with their own script and the category counts from a fresh
  download.
- *LoCoMo:* the released scorer marks adversarial questions as a two-way choice, scored 1 or 0, not by F1; the paper
  does not say its tables came from this code. The human row and Table 3's "None" row are identical to rows of the
  arXiv version, which used a different question set.

**The part page.** Its review found 9 must-fixes: no References section (17 entries added, each checked against its source); "ten" notes where eleven are listed; three runs credited with Voyager's 63 items, which the paper reports without saying whether it is one run or the rounded mean (the runs hold 63, 58 and 67; the Voyager note made the same error and was corrected); "one to three runs" where the Anthropic post's memory result has 16; "most of DistMult's lead", which holds for seed 0 only; LongMemEval's rounds example, which the paper's Table 9 contradicts; and three closing sentences stronger than the body. The live page had also said every seeded experiment used 30 runs; the generative retriever used three seeds per design.

**Bibliography.** No locked id was lost. Seven works were added, from the notes' references. The lock holds 3,274
works.

## Left for later

- **Generative Retrieval's trained runs.** Retraining (about ten hours) would let the default path run again and
  restore the per-query values the paired tests need. The owner's decision.
- **Untested causes.** The causes the pages mark as the site's reading go to the open-causes table, with two counts
  from the LoCoMo writer's scratch work kept off the page: 332 of 446 adversarial questions name only the speaker who
  said none of their evidence turns, and 444 of 446 adversarial entries lack the `answer` field the released code
  reads.
- **Dataset counts on notes.** LongMemEval's and Mem0's counts from the released data were reproduced by reviewers
  but no committed script prints them. A small script per benchmark would let a later pass assert them.
- **The 130-word results paragraph.** Results paragraphs again ended at 126 to 130 words. The owner's question on
  the limit stays open.
- **Two-person names.** This part writes Kruskal–Wallis and Holm–Bonferroni with an en dash; the statistics pages
  write them with a hyphen. The library-wide form is the owner's choice.
- **The items left by parts 5 to 16.**
