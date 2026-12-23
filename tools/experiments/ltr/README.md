# Learning-to-rank experiments

Scripts behind the numbers of the Learning to Rank Methods pages (`learning-to-rank-methods` and the six articles it lists).
Local only; `tools/` is not deployed. Each article script recomputes every number its article shows
and asserts that the shown string is on the page as a whole token, after a stated context on the same line
(`ltrlib.page_checker`); `features-for-ranking.py` also checks the numbers of the part page `learning-to-rank-methods`.

Data:

- **Cranfield**, through `../cranfield/ltr_example.py` (its `build()`: BM25's top 100 candidates for each of
  the 225 queries, eight features rescaled within each query). Needs the repository environment
  (`ir_datasets`).
- **LETOR 4.0 MQ2008** (Qin and Liu, 2013), through `letor.py`. The archive is fetched once from the
  Internet Archive's capture of Microsoft Research's own file, cached in the system temp folder
  (`letor4-cache`, never committed) and checked against pinned SHA-256 hashes (archive
  `254e4c0bea025bf6570c2acd2fa68c9fa184fd0c68bf84a04ed54fa72db26838`, and each text file inside). Unpacking
  needs a program that reads RAR (Windows' own `tar.exe`, bsdtar, 7z or unrar). 784 queries, 15,211 rows,
  46 features, five predefined folds.
- **This site's judgments**, `tools/search/eval/` (60 topical queries, graded pairs), through the snapshot
  `data/site_bm25f.json`.

Shared modules:

    letor.py     # load(), by_query(), fold(k), FEATURE_NAMES; `python letor.py` prints a summary and checks counts
    ltrlib.py    # Data (stacked queries with pair indices), mq2008(k), cranfield(), ndcg / avg_prec / evaluate,
                 # ranknet (cost and per-document lambdas), train_linear, regression trees on binned features,
                 # gbrt, split_importance, page_checker, mean and randtest (math.fsum, either Python)

Article scripts (run from this directory, in this order: ranknet.py, ranking-svm.py, features-for-ranking.py,
since each later one reads the JSON results of the earlier ones):

    python features-for-ranking.py        # features-for-ranking: MQ2008 files against their documentation, per-query
                                          # normalization recomputed, normalization experiment, split-gain and
                                          # permutation importance; either Python; --cached reuses the long runs
    <venv>/python ranknet.py              # ranknet: four-document trace, identities, pair-by-pair against factored
                                          # training, linear and two-layer nets on Cranfield (30 fold assignments)
                                          # and MQ2008 (30 seeds); --cached reuses the long runs from data/ranknet.json
    <venv>/python ranking-svm.py          # ranking-svm: exact small cases, Joachims's examples, Ranking SVM on Cranfield
                                          # and MQ2008 (liblinear through scikit-learn); run after ranknet.py;
                                          # --small runs the exact cases only (either Python)
    python site_bm25f_weights.py          # ranknet's worked case: this site's BM25F field weights learned from its
                                          # judgments, from data/site_bm25f.json; either Python
    <venv>/python ../../../tools/experiments/ltr/site_bm25f_weights.py --rebuild
                                          # (from the repository root) rebuilds that snapshot from the app's index
                                          # of the pages at commit 643484d

`<venv>` is the repository environment, `.venv/Scripts/python.exe`.

Later scripts (shared module `rankers.py`: padded per-query arrays, `ranks`, `ndcg`, `lambdas` with the
second derivatives, `listnet_grad`, `listmle_grad`, `fit_tree` and `LambdaMART`, NumPy only):

    <venv>/python lambdarank-and-lambdamart.py   # lambdarank-and-lambdamart: swap identity, one boosting round by hand on
                                                 # six abstracts of query 185, Newton steps (diagonal against exact),
                                                 # LambdaLoss inequalities, LambdaMART on Cranfield (30 fold assignments)
                                                 # and MQ2008; about 35 minutes; --cached reuses the long runs saved in
                                                 # data/lambdarank-and-lambdamart.json; --quick skips them; reads
                                                 # data/ranknet.json and data/features-for-ranking.json for the
                                                 # comparison with the other articles' MQ2008 protocols
    <venv>/python listwise-losses.py             # listwise-losses: Plackett-Luce properties by enumeration, ListNet and
                                                 # ListMLE losses and gradients, the nDCG-inconsistency example, both on
                                                 # Cranfield (30 fold assignments) and MQ2008 (30 seeds); about 4 to 6 minutes;
                                                 # --quick runs the exact parts only (either Python)
    <venv>/python learning-from-clicks.py        # learning-from-clicks: simulated clicks with a known position-bias model
                                                 # over the Cranfield judgments; exact expectations of the naive and the
                                                 # propensity-weighted estimates, propensities from swaps, learning with and
                                                 # without weights (30 seeds); a few minutes

`features-for-ranking.py` also reads `data/lambdarank-and-lambdamart.json` and `data/listwise-losses.json` for the part
page's summary of the MQ2008 runs, so it checks the part page against whatever those scripts last saved.

Their figures: `tools/figures/lambdarank-and-lambdamart.py`, `listwise-losses.py`, `learning-from-clicks.py` (system
Python with matplotlib; the first and third read the JSON files the scripts write to `data/`).
