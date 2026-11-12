# Reuters-21578 classification experiments

Scripts behind the numbers in the Text Classification wiki articles. Local only;
`tools/` is not deployed.

Setup (once):

    pip install nltk
    python -c "import nltk; nltk.download('reuters', download_dir='nltk_data')"

Run from this directory (set NLTK_DATA_DIR if the data is elsewhere):

    python textbook_examples.py  # China/Japan (multinomial and Bernoulli), export/poultry MI and chi-square
    python reuters_nb.py         # multinomial and Bernoulli NB, feature selection curves, top terms
    python reuters_vector.py     # Rocchio and kNN on the same text processing, for the VS10 categories
                                 # (earn, acq, grain and the categories ranked 11 to 17; not the ten largest)
    python resubstitution.py     # training-set versus held-out evaluation

Added in the enrichment pass (each writes JSON to data/ for the figure scripts in tools/figures/):

    python china_japan.py    # China/Japan worked in full: counts, smoothing sweep, log tables, linear and Bernoulli weights
    python reuters_more.py   # sparse re-implementation (checks itself against reuters_nb.py), selection curves,
                             # 2x2 tables, alpha on a dev split, calibration, grain weights, thresholds,
                             # single-label confusion matrix, a hand-written rule, 10-fold cross-validation
    python reuters_knn.py    # kNN for k = 1..100, Rocchio and Naive Bayes on VS10 (checks itself against reuters_vector.py)
    python fs_worked.py      # MI and chi-square cell by cell for wheat and lt in grain
    python toy2d.py          # the two-dimensional Rocchio/kNN example and the bias-variance simulation
