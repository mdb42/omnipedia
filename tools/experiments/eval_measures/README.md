# Evaluation measures

Scripts behind the numbers in the Retrieval Evaluation measure articles
(precision-and-recall, ranked-retrieval-evaluation, mean-average-precision, ndcg,
implementing-evaluation-measures). Local only; `tools/` is not deployed.

    python worked_examples.py     # every hand-sized example; asserts the values the articles state.
                                  # Its "Reference pass (Nov 2026)" blocks hold the worked problems and
                                  # completed derivations of the nine Retrieval Evaluation articles, including the
                                  # hand-sized numbers of test-collections, relevance-judgments (bpref,
                                  # condensed lists, inferred AP, kappa) and significance-testing
    python user_models.py         # user-models-for-retrieval-metrics: RBP, ERR, the cascade simulation (seeded)
    python cranfield_measures.py  # Cranfield runs: 11-point curves, per-query AP, GMAP, P/R/F sweep,
                                  # ROC, graded vs binary nDCG, tie-breaking; asserts the numbers the articles
                                  # take from it, then writes cranfield_measures.json

`measures.py` holds the implementation printed in implementing-evaluation-measures, verbatim
(`worked_examples.py` checks that the article's code block matches it). `cranruns.py` reproduces
the BIM, TF-IDF and BM25 runs of `../cranfield/cranexp.py`; it uses ir_datasets if installed and
otherwise reads ir_datasets' cached Cranfield files (needs nltk). The figure scripts
`tools/figures/<slug>.py` for these articles read `cranfield_measures.json`.
