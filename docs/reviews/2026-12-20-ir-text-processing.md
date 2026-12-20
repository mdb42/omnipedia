# Information Retrieval, part 2: Text Processing and Indexing under the revised guide (2026-12-20)

The second part of the Information Retrieval collection was revised under the style guide, after the wording pilot
([2026-12-20-ir-foundations-pilot.md](2026-12-20-ir-foundations-pilot.md)). It covers the part's page and its
fourteen articles, in reading order. The owner approved merging part by part; the content goes live through the
store.

## Method

The method was the pilot's, with the owner's decisions of 2026-12-20 added to both briefs. Those decisions are: no
structural level names in page text; References notes say what was consulted; the end order Terms, Worked problems,
closing, In Python, References; and the online edition of Manning, Raghavan and Schütze named as the source of its
page numbers.

Each page went through four steps:

1. A writer revised the page.
2. `tools/analysis/fact_diff.py` listed what the revision dropped and added.
3. A separate reviewer checked the revision against the guide and the sources.
4. The writer applied the must-fixes and should-fixes, and I spot-checked and committed the page.

All writers and reviewers were Claude Opus 5.5 subagents. Memos, reviews and diffs are kept in
`vault-claude/ir-text-processing-2026-12-20/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Text Processing and Indexing | 1,056 | 2,884 |
| From Bytes to Documents | 6,370 | 9,664 |
| Tokenization | 5,248 | 7,623 |
| Term Statistics: Zipf's Law and Heaps' Law | 7,437 | 9,611 |
| Stop Words | 5,271 | 8,005 |
| Token Normalization | 4,699 | 7,446 |
| Stemming and Lemmatization | 4,914 | 9,094 |
| The Porter Stemmer | 5,777 | 9,323 |
| Spelling Correction and Phonetic Matching | 6,631 | 9,585 |
| Wildcard Queries | 6,335 | 8,544 |
| The Inverted Index | 4,982 | 8,820 |
| Index Construction | 6,562 | 9,370 |
| Dictionary Compression | 1,756 | 4,368 |
| Index Compression | 8,166 | 11,387 |
| Building an Indexing Pipeline | 3,709 | 4,941 |
| Total | 78,913 | 120,665 |

Every results paragraph is within 130 words.

## What the reviews found

The pilot's error classes came back, though less often. These were:

- hedges dropped in rewording;
- causes given without a source;
- wrong sections or pages;
- claims stronger than an abstract-only source supports;
- a closing principle stated before the closing.

New in this part:

- **Worked problems with the textbook's own numbers.** Index Construction, Dictionary Compression and Index
  Compression solved Manning, Raghavan and Schütze's exercises with the exercises' own numbers. Each now uses new
  numbers, credits the exercise ("adapted from"), and has its answers asserted in its script.
- **Numbers a page says a script checks, which the script only printed.** The part's scripts now assert them:
  `dictionary_compression.py`, `reuters_compression.py`, `stemming.py`, `porter_trace.py`, `porter_stats.py`,
  `spelling.py` and `compression_examples.py`. The assert pass found two page errors, both fixed:
  - Lancaster's *general* class holds *generalised*, not *generalized*.
  - The spelling posterior's "remaining 0.001" holds for each other candidate, not for all of them together.
- **A measured size that was an estimate.** RCV1's front-coded dictionary (5.9 MB) is the textbook's 7.1 MB
  estimate less a saving it measured. Dictionary Compression now says so.
- **Script results depend on library versions.** Building an Indexing Pipeline's counts come from CPython 3.13 with
  NLTK 3.9.1, and NLTK 3.10 gives slightly different counts. The page and the script now state the versions.
- **A search bug.** Token Normalization's account of the site's search found that a query for *Straße* matched
  nothing: the index split the word, while the query joined it. This was fixed in PR #389 before this part, and
  the page describes the fixed behavior.

Beyond the pages, the part's experiment scripts lost their course wording and old `/wiki/` paths. Three references
that the rewrites dropped or retitled keep their bibliography ids as aliases to the sources that replaced them:
Knuth (1997) to the NIST DLMF, van Leijenhorst and van der Weide (2005) to Baeza-Yates and Navarro (2000), and
Russell's 1918 patent to its new entry.

## Left for later parts

- Some pages in later parts still describe pages of this part with course wording, which their own revision will
  remove:
  - `updating-an-index` ("the course page", "the course text's exercise");
  - `parsing-boolean-queries` (an assignment number);
  - `modern-postings-compression` (about ten mentions);
  - `dynamic-pruning-with-maxscore-and-wand`.
- `reuters_compression.py` asserts only the numbers the pages say it checks. The whole-collection sizes it prints
  are described on the pages as computed, not checked.
