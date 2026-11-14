# Search evaluation framework

Measures the site search (`app/search.py`) so that changes to ranking can be judged by numbers with
confidence intervals. Local only; not deployed, not run in CI. Run from the repository root with the
project's virtual environment (numpy is needed; it comes with `requirements-dev.txt`).

| File | What it is |
|---|---|
| `known_items.tsv` | 200 known-item queries over the whole site, one target page each, with a tune/held split |
| `../queries.tsv` | the 60 original known-item queries (IR course), kept as the legacy set |
| `topical.tsv` | 60 informational queries with a stated need, for graded judging; tune/held split |
| `pool.tsv` | pooled top-20 results per topical query, to be judged |
| `qrels.tsv` | graded judgments (qid, slug, grade 0-3, judge); does not exist until judging starts |
| `judgment-sets.tsv` | one row per `judge` value in `qrels.tsv`: who judged, when, how, and the judging notes; the warehouse loader (`tools/db/load.py`) requires it |
| `judging-guide.md` | the 0-3 scale, procedure and calibration examples, for human and model judges |
| `failure-analysis.md` | the baseline's known-item misses, classified by cause |
| `landing-pages.md` | indexing topic pages' link lists in a separate field: tried, not shipped (negative result) |
| `sample.py` | draws the known-item targets (seed 20261113) and checks the query rules; assigns topical splits |
| `rankers.py` | the registry of named ranker configurations ("baseline" is the live search) |
| `metrics.py` | query sets, metrics, bootstrap intervals, judge agreement |
| `pool.py` | builds and extends `pool.tsv` from one or more rankers |
| `explain.py` | per-term, per-field score breakdown of a query for chosen pages |

## Commands

    python tools/search/evaluate.py --set known --misses               # known items, every miss with its top 3
    python tools/search/evaluate.py --set known,legacy --by type        # also break down by type, section or stratum
    python tools/search/evaluate.py --compare baseline VARIANT          # paired bootstrap of VARIANT minus baseline
    python tools/search/evaluate.py --set topical                       # nDCG@10, R@20, J@10 (needs qrels.tsv)
    python tools/search/evaluate.py --agreement                         # exact agreement and weighted kappa between judges
    python tools/search/evaluate.py --list-rankers
    python tools/search/eval/pool.py --ranker baseline --ranker VARIANT # add a variant's top 20 to the pool
    python tools/search/eval/pool.py --unjudged                         # pairs still to judge
    python tools/search/eval/sample.py --check                          # known_items.tsv against the sample and rules
    python tools/search/eval/explain.py "query" slug1 slug2

`python tools/search/evaluate.py [--tune]` without these options still runs the original evaluation on
`queries.tsv`.

## Metrics

- Known items: MRR, success at 1, 3 and 10, from the rank of the target in the top 100.
- Topical: nDCG@10 with gain $2^g - 1$ and discount $1/\log_2(r+1)$, normalized by the ideal ordering of
  the query's judged pages; R@20, the share of pages graded 2 or 3 found in the top 20; J@10, the share
  of the top 10 that has a judgment. Unjudged pages count as grade 0, so look at J@10 before trusting a
  topical comparison.
- Every mean is reported per split (tune, held, all) with a 95% percentile bootstrap interval over
  queries: 10,000 resamples, seed 20261113, the same resamples for every metric of a split.
- `--compare A B` reports the mean per-query difference B - A, its 95% paired-bootstrap interval, and
  `P(<=0)`, the share of resamples in which B is no better than A (a one-sided bootstrap p-value), and
  lists every known-item query whose rank changed.

## Adding a ranker variant

Register it in `rankers.py`:

```python
@register('link-prior')
def link_prior(pages):
    """BM25F plus a prior on in-links."""
    from app.search import SearchIndex
    class Index(SearchIndex):
        ...  # override _bm25f, title_bonus or search
    index = Index(pages)
    return lambda query, limit=100: [h['slug'] for h in index.search(query, limit=limit)['hits']]
```

Do not change `app/search.py`'s module globals for good inside a variant: every ranker in one run
shares the module. Tune a variant on the tune split only, report the held split, and pool it
(`pool.py --ranker`) and judge the new pairs before comparing it on topical queries.

## How the sets were made

**Known items.** `sample.py` puts every page in one stratum: wiki pages by course, library notes by the
first thread of `app/content/library/anthropic-research.md` that links to them, other library pages by
collection. It allocates 200 targets in proportion to stratum size (largest remainder, at least one per
stratum), draws them with seed 20261113, and splits them at random, half tune and half held, within each
section. Queries were then written for each target from its title, summary and headings, without
running the search, as a reader who remembers the page but not its title would type them. `sample.py
--check` enforces two rules: a query is not the title (same content words), and no more than half of
its content words (non-stop tokens, compared by stem) are title words.

**Topical.** 60 queries, 37 library and 23 wiki (the site's proportions), drawn from the library's
thread questions and the course topic outlines and written without running the search. Each has a
`need` that the judges grade against. `sample.py --split-topical` assigned the split by seed within
each section.

## Known limits

- All 200 new known-item queries and all 60 topical queries were written by a model (Claude), not by
  readers, and there is no query log to check them against. They were written from summaries: on
  average 89% of a query's terms occur in the target's summary and 9% in its title, against 86% and 63%
  for the legacy queries. They average 8.6 terms (legacy 3.2), and 48% contain a term found in at most
  10 pages. They are therefore easier for a lexical ranker than real queries probably are, and a variant
  that raises the summary field's weight would be favored by how they were written.
- Known-item search assumes one right page. Several misses (see `failure-analysis.md`) have a
  defensible winner.
- Topical judgments depend on the pool. Pages no pooled ranker retrieved count as not relevant.
- With 99 to 101 queries per split, the 95% interval on success at 1 is 3 to 7 points either side at the
  baseline's rates (wider on tune, which has more misses); differences
  smaller than that need the paired comparison, not separate intervals.
