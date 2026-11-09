# Clustering experiments

Scripts behind the numbers in the Text Clustering wiki articles. Local only;
`tools/` is not deployed.

Setup: `pip install -r requirements-dev.txt`, then download the Reuters corpus
(see `../reuters/README.md`) and let ir_datasets fetch Cranfield on first use.

Run from this directory (set NLTK_DATA_DIR if the Reuters data is elsewhere):

    python textbook_eval.py            # IIR 16.3 example: purity, NMI, Rand index, F measure
    python eval_worked.py              # the same example step by step, adjusted Rand, degenerate and random clusterings
    python lloyd_worked.py             # six-point K-means trace, local minima, k-means++ probabilities, spherical example
    python hac_toy.py                  # six points on a line under four linkages; centroid inversion
    python cluster_hypothesis.py       # Voorhees nearest-neighbor test on Cranfield
    python cluster_hypothesis_more.py  # more Cranfield tests; writes cluster_hypothesis_more.json
    python reuters_kmeans.py           # K-means restarts, k-means++, RSS by K, HAC vs K-means
    python reuters_restarts.py         # 30-seed medians and IQRs; writes reuters_restarts.json (slow)

The figure scripts in `tools/figures/` read the two JSON files.
