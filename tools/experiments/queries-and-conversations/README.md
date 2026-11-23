# Queries and Conversations experiments

Scripts behind the numbers in the library unit Queries and Conversations (`app/content/library/queries-and-conversations.md`).
Local only; `tools/` is not deployed. Each script's docstring names the Python environment it needs; the Cranfield
scripts reuse `../cranfield/cranexp.py` (analyzer, BM25, judgments, the development/test split) and download
Cranfield through ir_datasets on first use. Each script asserts every number its page shows.

    python query_performance_prediction.py   # query-performance-prediction: pre- and post-retrieval predictors
                                             # on Cranfield, correlations with bootstrap intervals, gated PRF;
                                             # writes data/query-performance-prediction.json for
                                             # tools/figures/query-performance-prediction.py (about 1.5 minutes)
