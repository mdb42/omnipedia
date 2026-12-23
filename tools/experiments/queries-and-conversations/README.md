# Queries and Conversations experiments

Scripts behind the numbers in the library part Queries and Conversations (`app/content/library/queries-and-conversations.md`).
Local only; `tools/` is not deployed. Each script's docstring names the Python environment it needs; the Cranfield
scripts reuse `../cranfield/cranexp.py` (analyzer, BM25, judgments, the development/test split) and download
Cranfield through ir_datasets on first use. Each script asserts every number its page shows.

    python query_performance_prediction.py   # query-performance-prediction: pre- and post-retrieval predictors
                                             # on Cranfield, correlations with bootstrap intervals, gated PRF;
                                             # writes data/query-performance-prediction.json for
                                             # tools/figures/query-performance-prediction.py (about 1.5 minutes;
                                             # the .venv or the rag-venv: Python 3.11 with NumPy, SciPy, NLTK,
                                             # ir_datasets)
    python conversational-query-rewriting.py # conversational-query-rewriting: conversational versions of the 225
                                             # Cranfield queries (seeded rule, 30 seeds), ten rewrites scored by BM25
                                             # and the dense experiments' MiniLM (../dense/encode.py) and by BLEU; replays the
                                             # stored google/flan-t5-large outputs in data/conversational-query-
                                             # rewriting-t5.json.gz (`--rewrite` regenerates missing ones, CPU, about
                                             # 25 minutes); writes data/conversational-query-rewriting.json for
                                             # tools/figures/conversational-query-rewriting.py (about 6 minutes with
                                             # cached vectors, 15 the first time; the rag-venv or the .venv: Python
                                             # 3.11 with NumPy, NLTK, ir_datasets, torch, transformers and
                                             # sentence-transformers)
    python deciding_whether_to_retrieve_run.py fetch|run 0.5B|run 1.5B
                                             # deciding-whether-to-retrieve: 1,000 PopQA questions, Wikipedia
                                             # introductions as the passage corpus (MediaWiki API, cached in the temp
                                             # folder), BM25 top passage, Qwen2.5-0.5B and -1.5B closed book and with
                                             # the passage on CPU (`run`: the rag-venv or the .venv, with PyTorch
                                             # and transformers; `fetch`: standard library only; about 45 and 95
                                             # minutes on a shared machine); writes data/dwtr-sample.json, data/dwtr-0.5B.json, -1.5B.json
    python deciding-whether-to-retrieve.py   # deciding-whether-to-retrieve: every number on the page from those
                                             # files (standard library only, any Python 3.11+, about 30 seconds): gates' frontiers,
                                             # AUROC, thresholds fitted on 30 random 75/25 splits at four costs, paired tests
                                             # (corrected resampled t-test, paired AUROC test, paired bootstrap) with
                                             # Holm's correction per family, the
                                             # worked problems; feeds tools/figures/deciding-whether-to-retrieve.py

Three articles register their design before running: the frozen files in `prereg/` are kept byte for byte
(`.gitattributes`), and each script checks the hash of its own.

    python asking-clarifying-questions.py    # asking-clarifying-questions: the page's propositions on exact cases;
                                             # the Qulac authors' stored single-turn effectiveness (MIT; downloaded to
                                             # the temp folder, SHA-256 checked; the pickle is read by an unpickler
                                             # that refuses every global but NumPy's scalar and dtype) for
                                             # one-question-per-topic policies; 205 two-word Cranfield heads for an
                                             # ideal hedge, BM25 term questions and an xQuAD hedge. Design frozen in
                                             # prereg/asking-clarifying-questions.md. Writes
                                             # data/asking-clarifying-questions.json (about 25 s once the Qulac cache
                                             # exists, two minutes the first time; the .venv)
    python query-intent-and-segmentation.py  # query-intent-and-segmentation: design frozen in
                                             # prereg/query-intent-and-segmentation.md. Cranfield (test half of
                                             # cranexp's split): PMI, Wikipedia-title, naive n-gram and random (30
                                             # seeds) segmentations restricting ../cranfield/term_dependence.py's
                                             # sequential dependence pairs, and quoted as BM25 phrase filters; ORCAS-I
                                             # gold (1,000 labeled queries, CC BY 4.0): Jansen's rules, the click
                                             # rule, logistic regression over 30 splits, break-even ratios; this
                                             # site's known-item queries with segments quoted (index built in-process,
                                             # BM25F only). Downloads the ORCAS-I gold file and the 2026-12-01
                                             # Wikipedia title dump (110 MB) to the temp folder, hash-checked
                                             # (about 2.5 minutes; the .venv with scikit-learn)
    python query-autocompletion.py           # query-autocompletion: this site's links read as an anchor log
                                             # (12,916 distinct links over 896 page titles at the run commit),
                                             # completed by alphabetical prefix, most popular completion (prefix and
                                             # word-start, with a headings variant) and the site's instant search
                                             # (app/static/js/search-core.js under Node 18+) on 30 random halves
                                             # (seeds 1-30); per-target-page Wilcoxon with Holm; the keystroke
                                             # oracle (min-cost assignment) at k = 1 and 8; the worked problems.
                                             # Design frozen in prereg/query-autocompletion.md. Writes
                                             # data/query-autocompletion.json (about 14 minutes; the .venv with NumPy
                                             # and SciPy, plus Node). QAC_CHECK=1 checks the page against the stored
                                             # JSON only; QAC_DRAFT=1 reports instead of failing. The full run reads
                                             # the library of the working tree; the page's numbers are those of commit
                                             # 4cc2c637's library (this page left out), so a full run on a later tree
                                             # gives that tree's numbers and the page check fails: rerun on a checkout
                                             # of 4cc2c637 with the script, page and prereg copied in.
