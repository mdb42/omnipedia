# Queries and Conversations experiments

Scripts behind the numbers in the library unit Queries and Conversations (`app/content/library/queries-and-conversations.md`).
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
                                             # and the dense unit's MiniLM (../dense/encode.py) and by BLEU; replays the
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
                                             # files (standard library only, any Python 3.11+, about 15 seconds): gates' frontiers,
                                             # AUROC, thresholds fitted on 30 random 75/25 splits at four costs, the
                                             # worked problems; feeds tools/figures/deciding-whether-to-retrieve.py
