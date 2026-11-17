# Foundations experiments

Scripts behind the worked examples in the Foundations of Information Retrieval articles
(search-applications, enterprise-personal-and-product-search, search-in-professional-domains,
search-at-scale). Local only; `tools/` is not deployed. Run with the system python
(scipy needed for product_search.py; nltk and the Reuters corpus for shard_statistics.py, set up
as in ../indexing/README.md).

    python filtering_utility.py   # TREC 2002 linear utility on a twelve-document stream; threshold sweep
    python product_search.py      # facet counts on the twelve-item catalog, query relaxation, late-binding cost
    python review_strategy.py     # concept-block Boolean strategies on 30 invented citations
    python scale_arithmetic.py    # index size for 10^9 documents, shards and replicas, bytes moved, fan-out
    python shard_statistics.py    # shard-local vs global idf on Reuters-21578 (30 random splits)
    python modular_sketch.py      # designing-a-modular-search-engine: the article's sketch, the course project
                                  # (BM25 ranker, shell, persistence, six tests); needs nltk's PorterStemmer
    python worked_examples.py     # what-is-IR six-document example (AND, OR, count) and scan arithmetic; relevance
                                  # two-assessor and click-preference examples; web-search MMR,
                                  # funnel and latency budget (writes data/worked_examples.json)

Run these two with the repository's .venv python from the repository root (they import app/):

    site_engine_trace.py          # the four-document collection of search-engine-architecture through
                                  # app/search.py stage by stage, plus a dated snapshot of the live index
                                  # (writes data/site_engine_trace.json)
    pipeline_trace_check.py       # checks the pipeline-trace demo's terms, AND sets and scores against
                                  # app/search.py (needs Node)

For what-is-information-retrieval, relevance, how-web-search-answers-a-query and
search-engine-architecture (run these with the project's .venv python, which has Flask):

    python worked_examples.py       # small worked examples for the first articles of the topic
    python site_engine_trace.py     # the architecture article's four documents through app/search.py
    python pipeline_trace_check.py  # checks demos/pipeline-trace.js against app/search.py (needs Node)

Figure scripts: tools/figures/search-applications.py, search-in-professional-domains.py,
search-at-scale.py, designing-a-modular-search-engine.py, what-is-information-retrieval.py,
history-of-information-retrieval.py, relevance.py, search-engine-architecture.py,
how-web-search-answers-a-query.py (diagram helpers in fdiag.py). The demo
app/static/wiki/demos/facet-explorer.js uses the catalog and counting rule of product_search.py;
app/static/wiki/demos/pipeline-trace.js is checked by pipeline_trace_check.py.
