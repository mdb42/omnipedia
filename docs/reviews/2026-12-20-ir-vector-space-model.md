# Information Retrieval, part 4: The Vector Space Model under the revised guide (2026-12-20)

The fourth part of the Information Retrieval collection, the part's page and its eight articles, revised after part 3
([2026-12-20-ir-boolean-retrieval.md](2026-12-20-ir-boolean-retrieval.md)). Merged part by part, as the owner approved.

## Method

As in part 3, every writer and reviewer was a Claude Opus 5.5 subagent. The writer brief added part 3's lessons:
count the cases behind every general claim, test the closing's general sentence against every example on the page,
check the old page's claims against their sources and not only the new ones, and remove coursework wording from
scripts as well as pages. Reviewers ran `vault-claude/assert-coverage/coverage.py`, which now parses asserts with
`ast` (multi-line asserts and range checks count). Writers updated their own scripts in the fix round; each had to
exit 0 under the project's Python 3.11 and the system Python 3.13.

Two things were new in this part:

- **One shared script.** Most pages take their numbers from `tools/experiments/vsm/running_example.py`. Writers never
  edited it; they listed the asserts it needed, and one agent added them all at the end (187 asserts), retiring three
  textbook-exercise blocks no page uses any more.
- **A measurement the site could not reproduce was redone.** Finding Similar Documents had a timing table from an
  earlier write-up: one run per size, no record of the machine or library versions, no script. The site now measures
  it itself: `tools/experiments/vsm/all_pairs_timing.py` (seeded Gutenberg chunks, three methods, five repeats,
  machine and versions recorded), with the results kept in `tools/experiments/vsm/data/all_pairs_timing.json` and
  every number the page states asserted against that file.

The part page was written alongside the articles, synced to their final text, and reviewed last.

Memos, reviews and diffs are kept in `vault-claude/ir-vector-space-model-2026-12-20/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| The Vector Space Model | 1,076 | 2,873 |
| Zones and Weighted Zone Scoring | 5,676 | 7,650 |
| TF-IDF Weighting | 4,532 | 8,569 |
| Cosine Similarity | 6,384 | 8,091 |
| Computing Vector Scores | 5,351 | 7,542 |
| Variants of TF-IDF Weighting | 5,404 | 7,682 |
| Constraints on Term Weighting | 7,169 | 9,102 |
| Finding Similar Documents | 4,303 | 6,060 |
| Strengths and Limits of the Vector Space Model | 3,853 | 6,147 |
| Total | 43,748 | 63,716 |

Every results paragraph is within 130 words. The part's coursework traces are gone: "my course assignment" and a
Course materials section on the part page, the assignment framing of Finding Similar Documents, and "course text",
"unit" and "/wiki/" in script comments and docstrings.

## What the reviews found

Strength and scope were again the largest class of error. Examples:

- the commonest-terms claim about all-pairs comparison stated for every weighting, with nothing computed behind it;
- speedups from Bayardo et al. (2007) quoted without the settings where the comparisons finished;
- a measured gain on TREC set against Cranfield's held-out result when it was tuned on the queries it was measured on
  (now 10.7% held-out against about 1%);
- a ranking result about IDF ratios stated without its condition (it holds only for the unnormalized sum);
- relevance feedback said to "fail" where the textbook says it "does not work as well".

Several pages said BM25 "derives" pivoted normalization or "replaced" TF-IDF; the BM25 page itself calls its length
factor a design choice, and the pages now agree.

The writers and reviewers also corrected the old pages against their sources:

- Salton, Wong and Yang (1975) is an indexing paper (space density and term discrimination value), not an overview
  of the vector space model. Cosine Similarity already said so, from Dubin (2004); A History of Information Retrieval
  called it Salton's synthesis of the model. That page now credits the "synthesis" wording to Sanderson and Croft
  (2012), which was checked, and adds Dubin's finding.
- Early stopping on quality-ordered lists was credited to a textbook section that does not say it (now Croft, Metzler
  and Strohman, 2010).
- Salton and Buckley's (1988) `tfc.nfx` was called "best overall"; their Table 4 ranks it first on one of five
  collections.
- A Cranfield figure caption said pivoting "brings the curves together"; at that slope the gaps reverse.
- Beyer et al.'s condition holds for some fixed power p, not any.
- The orthogonality critique was credited to Raghavan and Wong (1986), whose abstract does not make it.
- Constraints on Term Weighting presented a 2004 bound that the authors' 2011 article withdrew.

Worked problems adapted from the textbook's exercises now use new numbers, and every script asserts them.

## Left for later

- Dynamic Pruning with MaxScore and WAND (a later part) still has a coursework trace and a map paragraph, and quotes
  Broder et al. (2003) as "without any loss" where their abstract says "almost without any loss"; check against the
  full paper when that part is revised.
- A History of Information Retrieval tells Spärck Jones's experiments nearly figure for figure, as TF-IDF Weighting
  now does; trim it to a few sentences and a link when the Foundations pages are next revised.
- Three part-2 pages print corpus sizes and ratios that their scripts do not assert (inverted-index,
  building-an-indexing-pipeline, index-compression; listed in `vault-claude/assert-coverage/README.md`).
- The two part pages from parts 2 and 3 place their sources differently; still for the owner, if it matters.
