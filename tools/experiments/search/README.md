# Experiments on this site's search

Scripts behind the wiki article *BM25F* (`/wiki/bm25f`) and the library article *How This Search Works*
(`/library/how-this-search-works`). Local only; `tools/` is not deployed. The evaluation framework itself
is in `tools/search/eval/`.

    python tools/experiments/search/bm25f_example.py   # the two-field worked example (standard library only)

The other two import the site (`app/search.py`, `app/routes.py`), so run them from the repository root
with the site's virtual environment:

    .venv/Scripts/python.exe tools/experiments/search/bm25f_site.py [query]        # parameters, one traced query, three scoring functions on the known items
    .venv/Scripts/python.exe tools/experiments/search/how-this-search-works.py     # every number the library article quotes, section by section

Both rebuild the index from the current pages, so their numbers move whenever a page is added or edited.
They write `data/bm25f_site.json` and `data/how-this-search-works.json` for the figures
(`tools/figures/bm25f.py`, `tools/figures/how-this-search-works.py`).
