# Vector space model experiments

Scripts behind the numbers in the Vector Space Model library pages (tf-idf, cosine-similarity,
tf-idf-variants, computing-vector-scores, zones-and-weighted-zone-scoring, document-similarity,
vector-space-model-limits, term-weighting-constraints). Local only; `tools/` is not deployed.
Three parts are random and seeded: cluster pruning in `cranfield_elimination.py`,
`high_dimensions.py` (both seeds 790 to 819, 30 runs, median and quartiles) and the random search
of `weighting_constraints.py` (seed 790). Everything else is deterministic. The blocks headed
"Reference pass (Nov 2026)" assert every number added to the articles in that pass.

Run from this directory:

    python running_example.py        # the four-document running example: every table in these pages,
                                      # plus the Arctic sentences (computing-vector-scores) and the
                                      # three Reuters-IDF documents (tf-idf, tf-idf-variants)
    python check_demo.py              # app/static/wiki/demos/vsm-weights.js agrees with running_example.py (needs node)
    python check_cosine_score.py      # runs the code blocks of computing-vector-scores and checks them
    python zones.py                   # ZoneScore trace, learned zone weights (one and three zones)
    python cranfield_pivot.py         # Singhal-style length analysis and pivoted normalization on Cranfield
    python cranfield_elimination.py   # index elimination, champion lists and cluster pruning on Cranfield
    python reuters_pairs.py           # pairs sharing a term and inverted-index work on Reuters-21578 (NLTK subset)
    python all_pairs_timing.py OUT.json  # times the loop, parallel and sparse all-pairs methods on Gutenberg chunks
                                      # (document-similarity); records machine and versions; writes only OUT.json
    python check_all_pairs_timing.py  # asserts the page's timing numbers against data/all_pairs_timing.json (the 2026-12-20 run)
    python weighting_constraints.py   # the constraints of Fang, Tao and Zhai (2004) tested on five of these pages' schemes
    python high_dimensions.py         # cosines and distances of random directions in 2 to 10,000 dimensions

Cranfield is read from the files ir_datasets caches (`~/.ir_datasets/cranfield`, or
IR_DATASETS_HOME); see `cranfield.py`. Reuters needs nltk with the Reuters corpus (set
NLTK_DATA_DIR if it is not in a default location). The figure scripts in `tools/figures/`
import `running_example.py`, `zones.py` and `cranfield_pivot.py`.
