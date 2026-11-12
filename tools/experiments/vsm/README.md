# Vector space model experiments

Scripts behind the numbers in the Vector Space Model wiki articles (tf-idf, cosine-similarity,
tf-idf-variants, computing-vector-scores, zones-and-weighted-zone-scoring, document-similarity,
vector-space-model-limits). Local only; `tools/` is not deployed. Nothing here is random.

Run from this directory:

    python running_example.py        # the four-document running example: every table in the topic,
                                      # plus the Arctic sentences (computing-vector-scores) and the
                                      # three Reuters-IDF documents (tf-idf, tf-idf-variants)
    python check_demo.py              # app/static/wiki/demos/vsm-weights.js agrees with running_example.py (needs node)
    python check_cosine_score.py      # runs the code blocks of computing-vector-scores and checks them
    python zones.py                   # ZoneScore trace, learned zone weights (one and three zones)
    python cranfield_pivot.py         # Singhal-style length analysis and pivoted normalization on Cranfield
    python cranfield_elimination.py   # index elimination on Cranfield
    python reuters_pairs.py           # pairs sharing a term and inverted-index work on Reuters-21578

Cranfield is read from the files ir_datasets caches (`~/.ir_datasets/cranfield`, or
IR_DATASETS_HOME); see `cranfield.py`. Reuters needs nltk with the Reuters corpus (set
NLTK_DATA_DIR if it is not in a default location). The figure scripts in `tools/figures/`
import `running_example.py`, `zones.py` and `cranfield_pivot.py`.
