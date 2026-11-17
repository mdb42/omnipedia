# Query processing experiments

Scripts behind the numbers in the library unit Efficient Query Processing
(`app/content/library/efficient-query-processing.md` and its articles). Local only; `tools/` is not deployed.

Setup: the Reuters scripts need NLTK and its `reuters` corpus (set `NLTK_DATA_DIR` to the directory that
holds `corpora/reuters`), and reuse the loader and the codes of `tools/experiments/indexing/`. The scripts
that read this site's own search index need the repository's virtual environment and git: they build
`app/search.py`'s index from the pages as they were at a fixed commit (`qp_common.SITE_COMMIT`), read with
`git archive`, so their numbers do not move as pages are added. Run from this folder:

    python qp_common.py                                  # self-test: MaxScore, WAND, Block-Max WAND against exhaustive on 4,000 random queries
    ../../../.venv/Scripts/python.exe dynamic-pruning-with-maxscore-and-wand.py   # traces on five Reuters lists; postings scored on Reuters (30 samples of 50 headline queries, seeds 0..29) and on this site; 10 to 11 minutes on a busy shared machine
    ../../../.venv/Scripts/python.exe block-max-indexes.py                        # Block-Max WAND: block sizes, postings decoded, metadata cost, docID order (30 shuffles), this site; about 20 minutes on a busy shared machine
    ../../../.venv/Scripts/python.exe modern-postings-compression.py              # binary packing, patched packing, Simple-9, Elias-Fano on the Reuters postings of /wiki/index-compression; round trips; docID shuffle (30 seeds); this site's index unless --no-site (then either Python); 3 to 7 minutes

All three accept `--no-site` (system Python: everything on Reuters is computed and checked, the rows for
this site are skipped). Each script requires every table row it prints to appear, character for character,
on its page, and stops if one does not. `QP_DRAFT=1` reports differences instead of stopping. The scripts
switch their own output to UTF-8 (the tables contain characters a cp1252 console cannot print), so
`PYTHONIOENCODING` need not be set. With `--no-site` they also run under the system Python and print the
same Reuters results.

`qp_common.py` is the shared module: the two indexes (`reuters_index()`, `site_index()`), the headline
queries (`reuters_queries(seed)`), the evaluations (`exhaustive`, `maxscore`, `wand`, `block_max_wand`, each
returning the top k and machine-independent counters), exact rounding helpers and the page check. Scores are
integers (ten-thousandths), so sums are exact and the pruned and exhaustive evaluations can be compared for
equality.

`data/` holds small result files read by the figure scripts (`tools/figures/block-max-indexes.py`,
`tools/figures/modern-postings-compression.py`).

The other three articles of the unit (their scripts use their own page check, `chk`, which asserts each
value and that the shown string is on the page; none uses `qp_common.py`):

    python updating-an-index.py                          # merge strategies counted (no merge, merge always, cascade, one pass, tiered, leveled) against the closed forms for every flush up to 4,096; LSM-tree ratios; Reuters (needs NLTK_DATA_DIR); deletion reclaim (30 seeds); about 5 minutes
    python caching-in-search-engines.py                  # synthetic Zipf query streams (no query log exists, by policy): static, trained static, LRU and mixed caches against the harmonic-number formula and the Che approximation, drift, time to live (30 seeds); NumPy only; about 10 minutes
    ../../../.venv/Scripts/python.exe federated-search.py  # Cranfield split into 10 engines (30 topical and 30 random splits): CORI, ReDDE, merging methods against the single index; imports ../cranfield/cranexp.py, so it needs ir_datasets; about 9 minutes

The figure script `tools/figures/updating-an-index.py` reads `data/updating-an-index*.json`.
`federated-search.py` accepts `EQP_CACHE=<file>` (development only) to reuse a finished run's results.
