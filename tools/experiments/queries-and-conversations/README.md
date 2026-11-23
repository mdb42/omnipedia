# Queries and Conversations experiments

Scripts behind the numbers in the library unit Queries and Conversations (`app/content/library/queries-and-conversations.md`).
Local only; `tools/` is not deployed. Each script's docstring names the Python environment it needs; the Cranfield
scripts reuse `../cranfield/cranexp.py` (analyzer, BM25, judgments, the development/test split) and download
Cranfield through ir_datasets on first use. Each script asserts every number its page shows.

    python query_performance_prediction.py   # query-performance-prediction: pre- and post-retrieval predictors
                                             # on Cranfield, correlations with bootstrap intervals, gated PRF;
                                             # writes data/query-performance-prediction.json for
                                             # tools/figures/query-performance-prediction.py (about 1.5 minutes)
    python conversational-query-rewriting.py # conversational-query-rewriting: conversational versions of the 225
                                             # Cranfield queries (seeded rule, 30 seeds), ten rewrites scored by BM25
                                             # and the dense unit's MiniLM (../dense/encode.py) and by BLEU; replays the
                                             # stored google/flan-t5-large outputs in data/conversational-query-
                                             # rewriting-t5.json.gz (`--rewrite` regenerates missing ones, CPU, about
                                             # 25 minutes); writes data/conversational-query-rewriting.json for
                                             # tools/figures/conversational-query-rewriting.py (about 6 minutes with
                                             # cached vectors, 15 the first time)
