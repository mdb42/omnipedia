# Landing pages: indexing their link lists apart (negative result, two comparisons)

14 November 2026, site of 651 pages. Not shipped: `app/search.py` is unchanged.

## The problem

Topic landing pages (`type: topic`: the library's collection pages and the course units' topic pages)
are largely bullet or numbered lists of `[[links]]`, each with the linked page's title, often a date,
and a one-line description of that page. *Anthropic Research* is 16,853 words, 13,127 of them in such
list items. Two effects were diagnosed:

1. Such a page matches nearly every query a little and takes top-3 places from the articles it lists
   (`failure-analysis.md`: K060, K110).
2. Landing pages rank poorly for their own subject: known-item S@1 0.375 for the 16 topic targets,
   against 0.920 overall. The guess was that list text dilutes the page's own words.

## Variants (`rankers.py`)

A list item counts as a link item when its text begins with a `[[link]]` (optionally in bold or
italics). Only `type: topic` pages are changed; all other pages, weights and scoring are the baseline's.
Snippets still come from the whole page.

| Ranker | Link items of a topic page |
|---|---|
| `landing-links-W` | whole item (link text, date and description) in a separate field `links` of weight W, b = 0.5; `W = 0` is not indexed at all |
| `landing-anchors-W` | only the leading link text and a parenthesized date in `links` (weight W); the description stays in the body |

W was swept on the **tune** split only (0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75 and 1 for `landing-links`; 0, 0.1,
0.3 and 0.5 for `landing-anchors`), by topical nDCG@10
(skim judgments), then known-item MRR. For `landing-links`, nDCG on tune was 0.759 for every W from
0.05 to 0.5 (0.758 at 0, 0.757 at 0.75 and 1), and MRR was highest from 0.5 up, so **W = 0.5** was
chosen. `landing-anchors` was best at W = 0 (nDCG 0.753, MRR 0.938 on tune). Reproduce with

```text
python tools/search/evaluate.py --set known,topical --by type --judge claude-sonnet-5-5-skim --compare baseline landing-links-0.5
```

## Results

Paired bootstrap, 10,000 resamples, seed 20261113; variant minus baseline, 95% interval.

| Measure | Baseline | `landing-links-0.5` | Difference [95% CI] |
|---|---|---|---|
| Known-item MRR, all (n = 200) | 0.951 | 0.948 | -0.003 [-0.014, +0.005] |
| Known-item MRR, held (n = 101) | 0.974 | 0.963 | -0.010 [-0.029, +0.000] |
| Known-item S@1, all | 0.920 | 0.920 | +0.000 [-0.015, +0.015] |
| Landing pages MRR (n = 16) | 0.604 | 0.529 | **-0.075 [-0.186, -0.009]** |
| Landing pages S@1 (n = 16) | 0.375 | 0.313 | -0.062 [-0.188, +0.000] |
| Topical nDCG@10 held, skim (n = 31); J@10 | 0.775; 1.000 | 0.773; 1.000 | -0.002 [-0.011, +0.007] |
| Topical nDCG@10 all, skim (n = 60) | | | +0.004 [-0.005, +0.015] |
| Topical R@20 all, skim | | | **-0.015 [-0.027, -0.005]** |
| Topical nDCG@10 held, full (n = 11); J@10 | 0.845; 0.500 | 0.801; 0.473 | -0.044 [-0.095, +0.002] |
| Topical nDCG@10 held, mdb (n = 11); J@10 | 0.805; 0.500 | 0.799; 0.473 | -0.006 [-0.025, +0.017] |
| *Anthropic Research* in the top 3 of the 6 realistic queries | 5 | 0 | |

`landing-links-0` (not indexed) gave the same picture: landing-page MRR -0.096 [-0.214, -0.021], skim
nDCG@10 held +0.000 [-0.009, +0.010], R@20 -0.015 [-0.027, -0.005], crowding 0 of 6.
`landing-anchors-0` kept the descriptions and so kept the crowding (5 of 6) and still lost on landing
pages (MRR -0.047 [-0.116, -0.005]); skim nDCG@10 held +0.000 [-0.006, +0.007].

The full and mdb judgments cover only 6 pages per query (J@10 0.5). Under the variant, 12 pages
outside those judgments entered a top 10 (for example `next-generation-constitutional-classifiers` on
T15, `alphaevolve-llm-guided-evolution` on T18), so their nDCG falls partly because unjudged pages count
as grade 0. All 12 have skim judgments; the skim J@10 stayed at 1.000.

The six queries (in the baseline the second already had no *Anthropic Research* in its top 3): `reward hacking
generalize deception evaluator manipulation misaligned behavior`, `evaluation awareness model
recognizes being tested strategic behavior`, `causal faithfulness reasoning traces chain of thought
hidden cues`, `automated red teaming jailbreak search human red teams`, `predeployment safety
evaluations predict real-world deployment incidents`, `detecting hidden objectives interpretability
auditing backdoors`. In each, the freed place went to a reading note on the subject (for example
`reasoning-models-dont-always-say-what-they-think`, `abstractive-red-teaming-of-character`,
`introspection-adapters`).

## Decision

The rule was to ship if the best variant improved topical nDCG@10 (skim) or landing-page S@1 with a
paired interval excluding zero, without significantly hurting known-item MRR. Neither improved: skim
nDCG@10 is flat on held, and landing-page S@1 and MRR got worse (MRR significantly). Not shipped.

## Why it did not work

- **The diagnosis of (2) was wrong for course topic pages.** Their link items are mostly their own
  words: each is a sentence describing what the unit's article covers (`[[one-way-anova|...]]: how can
  one test compare several means? The partition ...`). The page's summary, and the known-item queries
  written from it, condense those sentences. Moving them out removed the very terms the queries use:
  K184 fell from rank 1 to 6, K190 from 6 to 11, K162 from 6 to 10. The 9 topic-page misses in
  `failure-analysis.md` are losses to a child article with a query term in its title, which list text
  does not cause.
- **The judges count the hub as relevant.** The skim judge graded *Anthropic Research* 2 (relevant) on 11
  of the 15 library queries where it was in the baseline's top 10 (T04, T06, T14, T18, T24, ...),
  as a page that lists the right notes. Removing it from those top 10s therefore costs nDCG and R@20,
  offsetting what the articles that replace it gain. The owner graded it 1 on T18, the one of these
  queries in the calibration set. Whether a hub belongs in the top 10 is a presentation question
  (grouping results, the next planned step) more than a ranking one.
- What the variant does deliver is the crowding fix (5 of 6 to 0 of 6, and K110 rank 2 to 1). A version
  limited to library collection pages, whose list descriptions are other papers' summaries rather than
  the page's own, might keep that without the course-page losses. It was tried as a follow-up (below).

## Follow-up: library collection pages only (`landing-library-W`)

This is a **second comparison**, chosen after seeing the first one's results: one more forking path. Its
intervals are not corrected for that, so a borderline result should be discounted accordingly.

The rule is `landing-links-W` applied only to `type: topic` pages in the library (*Anthropic Research*,
*Data Science*, *Language Models from Scratch*); course topic pages are indexed exactly as in the
baseline. W was pre-registered on the **tune** split before held was looked at, by skim nDCG@10 and then
MRR: nDCG on tune was 0.754 at W = 0 and 0.753 for every W from 0.05 to 1, MRR 0.934 throughout, so
**W = 0** (link items not indexed).

| Measure | Baseline | `landing-library-0` | Difference [95% CI] |
|---|---|---|---|
| Known-item MRR, all (n = 200) | 0.951 | 0.954 | +0.003 [+0.000, +0.007] |
| Known-item MRR, held (n = 101) | 0.974 | 0.974 | +0.000 [+0.000, +0.000] |
| Known-item S@1, all | 0.920 | 0.925 | +0.005 [+0.000, +0.015] |
| Landing pages MRR / S@1 (n = 16) | 0.604 / 0.375 | 0.604 / 0.375 | 0 (no library collection page is a target) |
| Topical nDCG@10 held, skim (n = 31); J@10 | 0.775; 1.000 | 0.771; 1.000 | -0.004 [-0.008, -0.000] |
| Topical nDCG@10 all, skim (n = 60) | | | +0.001 [-0.005, +0.007] |
| Topical R@20 all, skim | | | -0.011 [-0.019, -0.004] |
| Topical nDCG@10 held, full (n = 11); J@10 | 0.845; 0.500 | 0.818; 0.473 | -0.027 [-0.061, +0.000] |
| Topical nDCG@10 held, mdb (n = 11); J@10 | 0.805; 0.500 | 0.799; 0.473 | -0.008 [-0.020, +0.000] |
| *Anthropic Research* in the top 3 of the 6 realistic queries | 5 | 0 | |

The only known-item change is K110 (rank 2 to 1). Under the full and mdb sets, 7 unjudged pages entered
a top 10 (all have skim judgments). **Not shipped:** landing-page S@1 cannot move, since none of the 16
topic targets is a library collection page, and skim nDCG@10 on held is slightly worse, not better.
Removing the course-page losses leaves the second cause above: the judges count the hub as relevant,
so taking it out of the top 10 costs about as much as the notes that replace it gain.

## Follow-up: grouping in the display (shipped)

The ranking stays the baseline's. On a results page (and in the instant results), a landing page that has
one of its listed pages (a `[[link]]` in its body, or a page whose `topic:` names it) on the same page is shown
as an "in: <title>" line under the first of them, with the count of its other listed pages there
(`group_hits` in `app/search.py`, `Index.group` in `search-core.js`, checked identical by
`test_parity.py`). A landing page whose title holds every query term (a search for "web crawling") stays an
ordinary result. The evaluation measures are unaffected: they read the ranking, not the display.

## If it is revisited

- The export for instant results (`/search-index.json`) needs no change for a new field: it holds the
  per-(term, page) BM25F weights computed by `_bm25f`, so `search-core.js` ranks like the server as long
  as `_bm25f` includes the field.
- `body:` queries would need to search `links` as well, or a page would stop matching words in its lists.
- The library article *How This Search Works* (`app/content/library/how-this-search-works.md`, frozen)
  describes five fields; a sixth would need its field table, the pipeline figure caption ("five weighted
  fields"), and the limitations list updated.
