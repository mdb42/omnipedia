# Topic modeling experiments

Scripts behind the numbers in the Topic Modeling library pages. Local only;
`tools/` is not deployed. Requires numpy and scikit-learn, plus nltk with the
Reuters corpus and ir_datasets with Cranfield (see ../reuters and ../cranfield).

Run from this directory (set NLTK_DATA_DIR and IR_DATASETS_HOME if the data is elsewhere):

    python iir_lsi.py          # IIR 18.4 example: SVD, rank-2 approximation, folding in a query
    python cranfield_lsi.py    # LSI retrieval on Cranfield against cosine and BM25
    python plsa_toy.py         # pLSA by EM on the same five-term example; the second-best fit (worked problem 4)
    python dirichlet_demo.py   # how the Dirichlet concentration shapes topic mixtures
    python reuters_lda.py      # LDA perplexity and NPMI by K, the 20 topics, LSI dimensions, the usair count
    python reuters_perplexity.py  # held-out perplexity by document completion, against scikit-learn's figure
    python reuters_nmf.py      # NMF topics on the same stories
    python lsi_walkthrough.py  # every intermediate value of the LSI example (SVD, layers, Eckart-Young check, fold-in)
    python cranfield_spectrum.py  # Cranfield singular values -> cranfield_singular_values.csv (needs ir_datasets)
    python plsa_trace.py       # pLSA EM traced from a fixed start; toy perplexities; plsa_curves.csv
    python lda_gibbs_toy.py    # collapsed Gibbs on the example (same generator as demos/lda-gibbs.js), exact posterior
    python variational-inference-for-lda.py  # E[log theta], the variational bound and updates, variational EM against the exact evidence
    python reuters_coherence_hand.py  # UMass and NPMI by hand, intrusion item, reuters_lda20_topics.json
    python reuters_perplexity_baselines.py  # uniform and unigram perplexity on the document-completion halves
    python beyond_toy.py       # topic-smoothed document model and NMF on the example

The CSV and JSON files written here are read by the figure scripts in tools/figures/.

The scripts assert the numbers the pages take from them, computed from unrounded values and rounded as
the pages print them. A failing assert means a page's number no longer holds.
