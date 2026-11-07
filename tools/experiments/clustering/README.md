# Clustering experiments

Scripts behind the numbers in the Text Clustering wiki articles. Local only;
`tools/` is not deployed.

Setup: `pip install -r requirements-dev.txt`, then download the Reuters corpus
(see `../reuters/README.md`) and let ir_datasets fetch Cranfield on first use.

Run from this directory (set NLTK_DATA_DIR if the Reuters data is elsewhere):

    python textbook_eval.py       # IIR 16.3 example: purity, NMI, Rand index, F measure
    python cluster_hypothesis.py  # Voorhees nearest-neighbor test on Cranfield
    python reuters_kmeans.py      # K-means restarts, k-means++, RSS by K, HAC vs K-means
