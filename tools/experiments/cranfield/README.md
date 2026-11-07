# Cranfield experiments

Scripts behind the numbers in the Probabilistic Retrieval wiki articles
(comparing-ranking-models, relevance-feedback, pseudo-relevance-feedback,
two-poisson-model, implementing-bm25). Local only; `tools/` is not deployed.

Setup (once):

    pip install ir_datasets nltk

Run from this directory (ir_datasets downloads Cranfield on first use):

    python cranexp.py   # Boolean / TF-IDF / BIM / BM25, significance, dev/test tuning
    python cranfb.py    # relevance feedback (residual collection) and pseudo-relevance feedback
    python twopois.py   # single vs 2-Poisson fits to term frequency distributions
    python bm25var.py   # BM25 implementation variants

Set IR_DATASETS_HOME to control where the collection is cached.
