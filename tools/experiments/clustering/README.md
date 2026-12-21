# Clustering experiments

Scripts behind the numbers in the Text Clustering library pages. Local only;
`tools/` is not deployed.

Setup: `pip install -r requirements-dev.txt`, then download the Reuters corpus
(see `../reuters/README.md`) and let ir_datasets fetch Cranfield on first use.

Run from this directory (set NLTK_DATA_DIR if the Reuters data is elsewhere):

    python textbook_eval.py            # IIR 16.3 example: purity, NMI, Rand index, F measure
    python eval_worked.py              # the same example step by step, adjusted Rand, degenerate and random clusterings
    python lloyd_worked.py             # six-point K-means trace, local minima, k-means++ probabilities, spherical example,
                                       # and the reference-pass checks and worked problems of the two k-means articles
    python mixture_em.py               # model-based clustering: EM for Gaussian mixtures on the six points and for the
                                       # Bernoulli mixture on the eleven documents of IIR Table 16.3; reports the stored
                                       # Reuters runs (mixture_em.json); add --reuters to recompute them (several minutes)
    python hac_toy.py                  # six points on a line under four linkages; centroid inversion
    python cluster_hypothesis.py       # Voorhees nearest-neighbor test on Cranfield
    python cluster_hypothesis_more.py  # more Cranfield tests; writes cluster_hypothesis_more.json
    python cluster_hypothesis_worked.py  # reference-pass checks and worked problems of the cluster hypothesis article
    python reuters_kmeans.py           # K-means restarts, k-means++, RSS by K, HAC vs K-means (about 20 minutes; asserts at the end)
    python reuters_restarts.py         # 30-seed medians and IQRs; writes reuters_restarts.json (slow)
    python reuters_labels.py           # cluster labels (centroid, mutual information, chi-square), RSS with one cluster,
                                       # spherical against standard k-means; writes reuters_labels.json and
                                       # reuters_spherical.json (about ten minutes); --check re-asserts the stored results
                                       # and every number the pages take from reuters_restarts.json
    python reuters_hac_samples.py      # the linkage criteria against k-means on 30 samples of 600 stories; writes
                                       # reuters_hac_samples.json (a few minutes); --check re-asserts the stored results

`cranexp.py` is not run on its own: it is the Cranfield loader and rankers that the three cluster-hypothesis
scripts import, an earlier copy of `../cranfield/cranexp.py` (which has since changed its BIM tie-breaking
and its nDCG gains).

The Reuters scripts are deterministic: `reuters_kmeans.py` orders the 3,000 feature terms by document frequency,
then by the first story containing the term, then alphabetically, so the vectors do not depend on Python's
string-hash seed (before November 2026 the order of equally frequent terms did, and a rerun could move a
borderline story and a third decimal).

The figure scripts in `tools/figures/` read `cluster_hypothesis_more.json` and `reuters_restarts.json`.
