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

Worked examples for the enriched articles (query 185, "experimental studies on panel flutter",
is the running example). Each writes its numbers to data/ for the figure scripts in
tools/figures/, which run with a Python that has matplotlib:

    python probability_primer.py  # probability-for-information-retrieval (parts 1-3 need no data)
    python prp_examples.py        # probability-ranking-principle (needs no data)
    python bim_example.py         # binary-independence-model: contingency tables, RSJ weights, patterns
    python twopois_eliteness.py   # two-poisson-model: EM trace, P(elite | tf), eliteness weight
    python bm25_example.py        # okapi-bm25: worked score; refreshes the bm25-tuner demo's data
    python infnet_example.py      # inference-network-model: INQUERY beliefs, operators, MAP
    python bm25_impl.py           # implementing-bm25: toy trace, pruning on Cranfield, k1 x b grid
    python compare_detail.py      # comparing-ranking-models: PR curves, per-query AP, CI, query 17
    python feedback_detail.py     # relevance-feedback: query 180 RSJ trace, Ide/Rocchio variants, expansion
    python prf_detail.py          # pseudo-relevance-feedback: query 2 trace, per-query, grid, query 134
    python lm_example.py          # language-models-for-retrieval: Example 12.3, query 185, smoothing grids
    python qe_example.py          # query-expansion: association thesaurus, global expansion, RM3
    python term_dependence.py     # term-dependence-models: sequential dependence model against query likelihood, window sizes, weights
    python rank_fusion.py         # rank-fusion: CombSUM, CombMNZ, Borda, RRF on BM25 + query likelihood + TF-IDF
    python ltr_example.py         # learning-to-rank: features, four linear rankers, 30 cross-validation runs

Related scripts outside this directory: ../feedback/rocchio2d.py (the two-term Rocchio and Ide
example, no data needed) and ../search/ (BM25F worked example, and BM25F traced on the site's own
index with bm25f_site.py, run from the repository root with the project's virtual environment).

Set IR_DATASETS_HOME to control where the collection is cached.

Retrieval-evaluation articles (test-collections, relevance-judgments, significance-testing,
online-evaluation). evalruns.py defines twelve runs shared by the others; each script writes
data/<name>.json for its figure script in tools/figures/:

    python collection_stats.py    # Cranfield's structure; tuning BM25 on half the queries (30 splits)
    python pooling.py             # pool depth, leave-one-out and narrow pools, kappa, simulated assessors
    python significance.py        # t, sign, Wilcoxon, randomization, bootstrap; stemming; topic-set size
    python interleaving_sim.py    # position bias and A/B vs team-draft interleaving with simulated users

tools/experiments/online/online_examples.py (no data) has the A/B sample sizes and the
team-draft traces.
