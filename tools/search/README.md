# Site search tooling

Local checks for the site search in `app/search.py`. Not deployed.

    python tools/search/check_porter.py     # app/porter.py against NLTK's original-algorithm Porter stemmer (needs nltk)
    python tools/search/evaluate.py         # MRR and success@k on the known-item queries in queries.tsv
    python tools/search/evaluate.py --tune  # grid-search BM25F weights on the first half, report the held-out half
    python tools/search/evaluate.py --set known --misses   # the evaluation framework in eval/ (see eval/README.md)
    python tools/search/test_search.py      # query language and spelling behavior (also run in CI)
    python tools/search/test_parity.py      # browser instant results rank like the server (needs Node; also run in CI)

`queries.tsv` lists queries with the one article that should come first. Add
queries when new articles are written; keep the second half as held-out data.

`eval/` holds the fuller evaluation: 200 known-item queries across the whole site, 60 topical queries
for graded judging, bootstrap confidence intervals, paired comparisons between named ranker variants,
and a failure analysis of the current ranking. See `eval/README.md`.
