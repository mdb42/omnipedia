# Query processing experiments

Scripts behind the numbers on the Efficient Query Processing pages of the library
(`app/content/library/efficient-query-processing.md` and its articles). Local only; `tools/` is not deployed.

Setup: the Reuters scripts need NLTK and its `reuters` corpus (set `NLTK_DATA_DIR` to the directory that
holds `corpora/reuters`), and reuse the loader and the codes of `tools/experiments/indexing/`. The scripts
that read this site's own search index need the repository's virtual environment and git: they build
`app/search.py`'s index from the pages as they were at a fixed commit (`qp_common.SITE_COMMIT`), read with
`git archive`, so their numbers do not move as pages are added. Only the pages are pinned: the index is built
by the search code of the working tree (`app/search.py`, `app/porter.py`, `app/query.py`), so a change there
can move the counts (the letter folding of commit 601ed5c2 took the postings from 472,166 to 472,168). Each
of the three scripts prints which search code it used (the first 12 hex digits of the SHA-256 of those three
files) and checks the index's size through `qp_common.site_check()`, which stops with that explanation on a
mismatch; rerun with `QP_DRAFT=1` to see what moved, then update the pages. Run from this folder:

    python qp_common.py                                  # self-test: MaxScore, WAND, Block-Max WAND against exhaustive on 4,000 random queries
    ../../../.venv/Scripts/python.exe dynamic-pruning-with-maxscore-and-wand.py   # traces on five Reuters lists; postings scored on Reuters (30 samples of 50 headline queries, seeds 0..29) and on this site; section 5, paired comparisons (paired t-tests), needs SciPy (in requirements-dev.txt); about 2 to 3 minutes
    ../../../.venv/Scripts/python.exe block-max-indexes.py                        # Block-Max WAND: block sizes, postings decoded, metadata cost, docID order (30 shuffles), this site; section 7, paired comparisons over the 30 samples and per query (t-tests computed in the script, no SciPy); about 6 to 8 minutes
    ../../../.venv/Scripts/python.exe modern-postings-compression.py              # binary packing, patched packing, Simple-9, Elias-Fano on the Reuters postings of /library/index-compression; round trips; docID shuffle (30 seeds); this site's index unless --no-site (then either Python); section 7, added checks; about 2 minutes

All three accept `--no-site` (system Python: everything on Reuters is computed and checked, the rows for
this site are skipped). Each script requires every table row it prints to appear, character for character,
on its page, and stops if one does not. `QP_DRAFT=1` reports differences instead of stopping. The scripts
switch their own output to UTF-8 (the tables contain characters a cp1252 console cannot print), so
`PYTHONIOENCODING` need not be set. With `--no-site` they also run under the system Python and print the
same Reuters results (the pruning script's section 5 still needs SciPy, which the system Python has).

Where one page quotes a number that another page's script computes, that script also checks the quoting page
and prints one line, `cross-page checks passed: N (pages)`, before its final line:
`dynamic-pruning-with-maxscore-and-wand.py` checks the WAND and MaxScore medians and the site's 679 pages that
Block-Max Indexes quotes, and `modern-postings-compression.py` the range of codes (6.91 to 9.57 bits) and the
shuffle's 4 percent on Block-Max Indexes, and the entropy and shuffle its own page attributes to Index
Compression.

`qp_common.py` is the shared module: the two indexes (`reuters_index()`, `site_index()`), the headline
queries (`reuters_queries(seed)`), the evaluations (`exhaustive`, `maxscore`, `wand`, `block_max_wand`, each
returning the top k and machine-independent counters), exact rounding helpers and the page check. Scores are
integers (ten-thousandths), so sums are exact and the pruned and exhaustive evaluations can be compared for
equality.

Running times above were measured on 22 December 2026, one script at a time; on a shared machine busy with
other experiments they can take several times as long.

`data/` holds small result files read by the figure scripts (`tools/figures/block-max-indexes.py`,
`tools/figures/modern-postings-compression.py`).

The other three articles (their scripts use their own page check, `chk`, which asserts each value and that
the shown string is on the page; none uses `qp_common.py`):

    python updating-an-index.py                          # merge strategies counted (no merge, merge always, cascade, one pass, tiered, leveled) against the closed forms for every flush up to 4,096; LSM-tree ratios; Reuters (needs NLTK_DATA_DIR); deletion reclaim (30 seeds); section 6, further checks (deletion rows over all 30 seeds, sign test); under a minute
    python caching-in-search-engines.py                  # synthetic Zipf query streams (no query log exists, by policy): static, trained static, LRU and mixed caches against the harmonic-number formula and the Che approximation, drift, time to live (30 seeds); section 7, per-seed comparisons and paired t-tests (computed in the script); NumPy only; about 2 minutes
    ../../../.venv/Scripts/python.exe federated-search.py  # Cranfield split into 10 engines (30 topical and 30 random splits): CORI, ReDDE, merging methods against the single index; imports ../cranfield/cranexp.py, so it needs ir_datasets; about 2 minutes

The figure script `tools/figures/updating-an-index.py` reads `data/updating-an-index*.json`.
`federated-search.py` accepts `EQP_CACHE=<file>` (development only) to reuse a finished run's results.
