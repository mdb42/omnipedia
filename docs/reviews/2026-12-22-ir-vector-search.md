# Information Retrieval, part 12: Vector Search under the revised guide (2026-12-22)

Part 12 of the Information Retrieval collection revises the part page and its seven articles. It came after part 11
([2026-12-22-ir-text-embeddings.md](2026-12-22-ir-text-embeddings.md), #402). The owner decided on 2026-12-21 that
parts are merged one at a time.

## Method

The method was the same as in parts 3 to 11. Every writer and reviewer was a Claude Opus 5.5 subagent: one writer and
one reviewer per page, with the same writer making the fix round. Part 11 added four lessons to the brief:

- This site's search is hybrid, not BM25F alone.
- Retyped paper tables are cut to the rows used.
- Numbers that no script prints are given with their source.
- A review is itself a claim, so the writer checks each must-fix against the source before applying it.

**Scripts that check the page.** Every article script in `tools/experiments/vectors/` ends by asserting that each
number it shows appears on the page (`chk` in `vsx.py`). Each writer and reviewer ran in a detached checkout of the
commit, and only in each script's checking mode (`--reuse`, `--check`, `--no-rebuild`, or no `--part`). The seeded
30-run experiments were not rerun.

**Baseline.** The main session first ran every checking mode on the base commit, plus `hnsw_runs.py --check base 0`,
`filters_runs.py --check 0` and the demo test. All passed. The GloVe file had been cleared from the system
temporary folder, as part 11's caches had been. It was fetched again with curl and matched its SHA-256.

**Fix rounds.** One fix-round brief (`FIX.md`) served every page:

- The page's own script is edited in the fix round only.
- New output is appended only: every earlier output line must stay unchanged, checked against the baseline.
- Numbers from another script are listed for the main session, not asserted by the writer.

A shared pass then added 16 cross-page checks. Each one asserts a string that a page takes from another page's script,
in the script that computes it. The same pass removed structural "unit" and coursework wording from the README and the
shared modules' docstrings. At the end, every script was run once more against the final pages: all passed.

**Paired tests.** Following part 8's lesson, seeded comparisons now carry a paired test over the seeds wherever the
page claims a difference:

- Product Quantization gives seed counts and sign tests.
- HNSW gives sign tests at equal cost, by linear and by log-cost interpolation, re-checked by its reviewer.

**Part page.** It was written last, from the seven final articles, and reviewed last. Memos, reviews and diffs are in
`vault-claude/ir-vector-search-2026-12-22/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Vector Search | 1,325 | 3,512 |
| Nearest Neighbor Search in High Dimensions | 10,665 | 12,414 |
| Locality-Sensitive Hashing | 8,010 | 9,573 |
| Inverted File Indexes for Vectors | 7,809 | 9,064 |
| Product Quantization | 12,621 | 14,033 |
| HNSW | 12,126 | 14,167 |
| Vector Search on Disk and with Filters | 9,268 | 10,888 |
| Benchmarking Vector Indexes | 7,865 | 9,327 |
| Total | 69,689 | 82,978 |

Words are counted with `wc -w` over the whole file.

Values checked on the pages, before and after:

| Page | Before | After |
|---|---:|---:|
| Nearest Neighbor Search in High Dimensions | 277 | 283 |
| Locality-Sensitive Hashing | 326 | 333 |
| HNSW | 191 | 206 |
| Vector Search on Disk and with Filters | 77 | 95 |
| Benchmarking Vector Indexes | 185 | 190 |

Inverted File Indexes for Vectors and Product Quantization gained 14 and 13 checks, mostly statements and seed counts
rather than rounded numbers. Across the scripts, the lines with `chk` or `assert` went from 1,184 to 1,267.

Every results paragraph is within 130 words by the lint counter. Course and unit wording is gone from the pages, the
scripts and the README.

## What the reviews found

**Statements about this site that were not true as written.** Four pages said the site's search is lexical and
stores no vectors:

- Benchmarking Vector Indexes
- Product Quantization (worked problem 3)
- the part page
- Nearest Neighbor Search (by omission)

In fact, `app/dense.py` scans every stored passage vector, and `app/hybrid.py` fuses that ranking with BM25F. The pages
now say so, dated. Benchmarking's opening also read as if the site's own scan had been timed; it was not.

**The pages' own experiments, stated beyond what was measured.**

- *Inverted File Indexes:*
  - "recall@1 above recall@10 at every w" fails past the table rows.
  - "the quartiles are as narrow" was false.
  - A query 0.003 "from the boundary" was a difference of centroid distances.
  - The six-point example had a second wrong answer at the tie.
- *Product Quantization:*
  - 12 percent credited to the wrong rotation.
  - The bound widened from the asymmetric estimate to every quantizer.
- *Locality-Sensitive Hashing:*
  - "On every dataset" and "guaranteed" were dropped for a fixed success probability.
  - The 35.1 degree threshold is not closer than every neighbor.
- *Vector Search on Disk and with Filters:*
  - The 1/s cost model for lazy deletion was replaced by the measured counts.
  - The 0.074 recall holds under the random filter only.
- *Nearest Neighbor Search:*
  - The k-d tree "does no better" should read "little better" (96.9 percent of distances computed for the ten
    nearest).
  - Johnson and Lindenstrauss's 620 dimensions are sufficient, not needed.

**Sources stated beyond what they say.**

- *Nearest Neighbor Search:* Friedman, Bentley and Finkel's simulation matched the curve only under the maximum norm.
  Beyer et al.'s meaningful cases carry two qualifiers.
- *Locality-Sensitive Hashing:* Leskovec, Rajaraman and Ullman prove the Euclidean family's bound in two dimensions
  (section 3.7.4); only the general case is argued. Indyk and Motwani used two families.
- *Inverted File Indexes:* Faiss's Figure 4 covers 1M to 50M vectors, not a billion.
- *Product Quantization:*
  - Jégou et al.'s main-memory condition was dropped.
  - Their GIST evidence on coordinate order (section V.C) undercuts the page's earlier reading.
  - The kNN-LM's final distances used full-precision keys.
- *HNSW:*
  - NSW links to the closest points its own search finds.
  - Kleinberg's "only when" holds for his grid models.
  - One quotation is split across a line in the PDF and is now paraphrased.
- *Vector Search on Disk and with Filters:* DiskANN's hop claim is "on large datasets" (Fig. 2c is SIFT1M), and
  ACORN's speedups are split as its section 7 gives them.
- *Benchmarking Vector Indexes:*
  - The Faiss decision tree sends small sets to the flat family, not to a scan.
  - ANN-Benchmarks names only Annoy and Faiss's inverted file as finding Rand-Euclidean easy.

**Bibliography.** No locked id was lost. Three works were added:

- Andoni and Indyk (2006), and O'Donnell, Wu and Zhou (2011), both cited from Har-Peled, Indyk and Motwani.
- The ScaNN README.

The lock holds 3,245 works.

## Left for later

- **Untested causes.** The causes the pages mark as the site's reading are listed in the open-causes table, each with
  the experiment that would test it, for one pass after the collection.
- **Manning, Raghavan and Schütze, section 7.1.6 and Exercise 16.2.** The online edition timed out for the writer, the
  reviewer and the main session. The Inverted File Indexes page keeps them as consulted, as earlier parts consulted
  them. Check them at the audit.
- **For part 13.** `hybrid-retrieval.md` says the site's search is a lexical ranker and "this unit". Its closing calls
  adding a dense stage the owner's decision, though `app/hybrid.py` fuses by default. The summary of
  `neural-ranking-and-hybrid-retrieval` opens "A unit on ...".
- **The items left by parts 5 to 11.**
