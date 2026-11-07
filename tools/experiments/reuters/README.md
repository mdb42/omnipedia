# Reuters-21578 classification experiments

Scripts behind the numbers in the Text Classification wiki articles. Local only;
`tools/` is not deployed.

Setup (once):

    pip install nltk
    python -c "import nltk; nltk.download('reuters', download_dir='nltk_data')"

Run from this directory (set NLTK_DATA_DIR if the data is elsewhere):

    python textbook_examples.py  # China/Japan (multinomial and Bernoulli), export/poultry MI and chi-square
    python reuters_nb.py         # multinomial and Bernoulli NB, feature selection curves, top terms
    python reuters_vector.py     # Rocchio and kNN on the same setup
    python resubstitution.py     # training-set versus held-out evaluation
