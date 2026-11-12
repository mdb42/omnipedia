# Boolean retrieval experiments

Scripts behind the worked examples and measurements in the Boolean Retrieval wiki articles.
Local only; `tools/` is not deployed. They need numpy (the figure scripts also need matplotlib).
Randomized experiments use seeds 0 to 29 and report the median and interquartile range.

Run from this directory:

    python boolean_model.py            # incidence-matrix queries, Venn regions, CNF to DNF blow-up
    python postings_intersection.py    # AND / OR / AND NOT traces; merge vs binary vs galloping search
    python skip_pointers.py            # skip-aware intersection (IIR Fig. 2.10), traced example, spacing experiment
    python query_optimization.py       # three-term conjunction: every plan, intermediate sizes and costs;
                                       # OR-clause size estimates for a CNF query on Cranfield
    python phrase_queries.py           # positional merge and window algorithms; Cranfield biword statistics
    python pnorm.py                    # p-norm (extended Boolean) scores and rankings

`phrase_queries.py` and `query_optimization.py` read Cranfield from the ir_datasets cache
(`~/.ir_datasets/cranfield/cran.tar.gz`); set `CRAN_TAR` to use another copy.

`parsing.py` imports the site's query parser, so run it from the repository root with the site's
virtual environment:

    .venv/Scripts/python.exe tools/experiments/boolean/parsing.py

The figures are drawn by `tools/figures/<slug>.py`, which import these modules.
