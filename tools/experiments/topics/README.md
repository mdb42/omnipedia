# Topic modeling experiments

Scripts behind the numbers in the Topic Modeling wiki articles. Local only;
`tools/` is not deployed. Requires numpy and scikit-learn, plus nltk with the
Reuters corpus and ir_datasets with Cranfield (see ../reuters and ../cranfield).

Run from this directory (set NLTK_DATA_DIR and IR_DATASETS_HOME if the data is elsewhere):

    python iir_lsi.py          # IIR 18.4 example: SVD, rank-2 approximation, folding in a query
    python cranfield_lsi.py    # LSI retrieval on Cranfield against cosine and BM25
    python plsa_toy.py         # pLSA by EM on the same five-term example
    python dirichlet_demo.py   # how the Dirichlet concentration shapes topic mixtures
    python reuters_lda.py      # LDA perplexity and NPMI by K, the 20 topics, LSI dimensions
    python reuters_perplexity.py  # held-out perplexity by document completion, against scikit-learn's figure
    python reuters_nmf.py      # NMF topics on the same stories
