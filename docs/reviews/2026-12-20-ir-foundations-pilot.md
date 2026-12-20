# Wording pilot: Information Retrieval landing page and Foundations unit (2026-12-20)

The first application of the revised style guide (PR #383, with its Meaning section) to real pages: the
Information Retrieval collection page, the Foundations unit page and the unit's ten articles, in reading order.
The owner chose the scope (IR first, in sequence) and decides whether the result ships.

## How each page was done

1. A writer (Claude Opus 5.5 subagent) revised the page from the brief (the guide, the owner's decisions, the
   live page, the vault drafts for that page, the earlier revised pages and every earlier review), and wrote a
   memo: what changed, why, every source read and where, and questions for the owner.
2. `tools/analysis/fact_diff.py` (new) listed every number, citation, link, figure, quotation and reference the
   revision dropped or added.
3. A reviewer (a separate Claude Opus 5.5 subagent) checked the revision against the guide and the sources,
   reading the papers themselves where reachable, and wrote must-fix and should-fix lists.
4. The writer applied the review; I spot-checked the fixes and ran the text check, then committed the page.

Memos, reviews, diffs, both briefs and the transfer test are kept in `vault-claude/ir-foundations-pilot-2026-12-20/`.

## What changed

| Page | Words before | After |
|---|---:|---:|
| Information Retrieval (collection) | 714 | 1,425 |
| Foundations of Information Retrieval (unit) | 1,066 | 1,651 |
| What Information Retrieval Is | 6,182 | 9,045 |
| Relevance | 5,802 | 8,534 |
| A History of Information Retrieval | 4,790 | 8,968 |
| Search Engine Architecture | 6,746 | 8,589 |
| How Web Search Answers a Query | 6,326 | 9,372 |
| Search at Scale | 7,128 | 10,341 |
| Search Applications | 6,449 | 9,441 |
| Search in Professional Domains | 6,799 | 11,634 |
| Enterprise, Personal, and Product Search | 5,717 | 10,418 |
| Designing a Modular Search Engine | 5,924 | 8,469 |

Word counts include frontmatter and References. No page passed twice its siblings' median, so none was split.

On every page:

- **Map paragraphs and course traces removed.** The page outline (#385) now does the map's work. Designing
  a Modular Search Engine was rewritten as a general article. Its passages about the owner's course code are
  quoted in full in its memo, under "For the Coursework page".
- **Momentum.** Each section opens on what the previous one left open. The histories (field history, relevance,
  legal and medical search) are told as problems, attempts and the evidence that settled them.
- **One principle per article,** surfacing in several places and stated in full only in a closing headed in the
  subject's terms. Examples: "The system estimates relevance and never observes it"; "What is computed before
  the query bounds what the query can find"; "A search cannot see its own misses".
- **Sources read, not recalled.** Writers read most cited works in full. References now mark every source not
  read in full ("Abstract only read", "Cited from X; not read for this page").
- **Terms block.** A "Terms used on this page" block now sits before Worked problems.

## Errors found in the live pages

Writers found these while rereading sources, and reviewers confirmed them.

- **Instant results said to rank "exactly" as the server does.** The full results are hybrid; the instant
  results match only the BM25F part. Pages: Search Engine Architecture, Designing a Modular Search Engine.
- **Code claims the code does not bear out.** The engine has five BM25F fields, not four; the parity test's
  real rule; the hybrid search depends on the index's internals; second rankers did arrive. A stop-word-only
  phrase such as "to be or not to be" finds nothing, even quoted.
- **Misattributions.**
  - Cucerzan and Brill's spelling corrector does not learn from retyped queries.
  - The "Hawking list" was mostly Fagin et al.'s.
  - "Early/late binding" is not Bailey et al.'s terminology; it is industry usage.
  - Sorokina and Cantú-Paz say neither that purchases are the strongest evidence nor that price is a feature.
  - "Two sides of the same coin" is Belkin and Croft's question, not their claim.
  - A Lupu and Hanbury phrase, and Zeng and Tse's examples, are not in those papers.
- **Overstatements.**
  - Croft et al. find one ranking can serve all query intents; the page said each intent needs a different one.
  - Blair and Maron's recall is "at most" about 20 percent, measured on 40 of 51 requests, with paralegals
    searching and lawyers judging.
  - Cranfield did not "justify automatic indexing": indexers chose the terms.
  - Shard-local statistics are poor for most terms, not close for most.
  - WAND and MaxScore are exact; the page called them risky early termination.
- **Facts.**
  - PubMed's default sort has been Best Match since 2020.
  - Google Scholar's age bias is an open tension within Beel and Gipp's paper, not a settled finding.
  - The MEDLARS date is 1963 per its cited source.
  - Excite replaced by WebCrawler, which Robertson names.

## Errors the writers introduced and the reviewers caught

Every page needed fixes after review. Twelve reviews gave 4 to 13 must-fixes each. The kinds recurred:

- **Dropped hedges and conditions.** "rarely" lost from "rarely replace"; "when measured by peak query
  throughput" lost; "at rank 1000" lost; "nearly the same order" shortened to "the same order".
- **The page's own synthesis credited to a source.** Robertson and Soboroff on calibration; Sahami et al.'s
  cost ratio; a closing that presented the page's reading as "what the sources note".
- **Unsourced causes in transitions.** A "so" or "because" the source does not give.
- **Wrong locations.** Page and section numbers off by one; a chapter that does not exist.
- **One real reasoning error.** On Relevance, kappa was said to be lifted by shared rejections. In fact it only
  approaches 2J/(1+J) and never passes it. The bound is now asserted in `worked_examples.py`.
- **One false arithmetic claim.** On Search at Scale, a 100-shard query was said to meet "the slow 1 percent of
  most" shards. Corrected: the median query waits for one shard's 99.3rd percentile.

The second reader was necessary on every page. No page went out as the writer first left it.

## Transfer test

A blind test compared the old and new article views of What Information Retrieval Is (results paragraph,
figures and References removed; versions labeled A/B at random).

- **Questions.** A Claude subagent wrote six questions answerable from either version. Each asked the reader to
  explain a mechanism, then apply it to a case neither version discusses. One more question covered the vocabulary
  section given alone.
- **Readers.** Codex (gpt-6.3-astra) and Gemini 4 Neon (via Antigravity) each read each version in a fresh run,
  in an isolated folder with no `.env` and no vault. That is eight runs.
- **Grading.** A grader blind to version and model scored the answers against the key.

**Result.** Every answer scored full marks, so the test cannot separate the versions by score: these readers
know the subject. The grader's account of the answers, unblinded, does separate them:

- **Full-article readers.** Readers of the new version used its topical-versus-user relevance distinction,
  Manning et al.'s three reasons to index rather than scan, and the point that an index fixes in advance what
  a query can distinguish. Readers of the old version used none of these.
- **Section readers.** Readers of the new section could explain from the text why widening a match costs
  precision. Readers of the old section had to supply the reason themselves.
- **Shared gap.** Readers of both versions said the section used precision and recall without defining them.
  The section now defines them.

A useful test of this kind needs readers who do not already know the subject, or questions about details only
the article can supply. The cross-family reading should be repeated that way before it is used to choose
between versions.

## For the owner

Decisions the pilot raised (details in the memos and reviews):

1. **"Unit."** Decided (owner, 2026-12-20): pages name no structural level below "collection"; the two
   structural pages were reworded and the guide amended (#383).
2. **Scope rule.** Decided: the source list and its date are named only where a collection has one (#383).
3. **Collection-page closing.** Decided: collection pages need none, since collections keep growing (#383).
   Page 1's closing stays as written; it is not required.
4. **Terms block placement.** Left to me: before Worked problems, named in the guide's End order (#383). It may
   later link to a glossary.
5. **Provenance in References.** Decided: entries say what was consulted, not how much was read ("Abstract
   only.", "Cited from X.", version notes; no note means consulted). The guide states it (#383) and the twelve
   pages follow it (2715445b). Five claims carried over from the earlier pages are marked "Cited from the
   earlier version of this page."
6. **Search Applications framework.** It keeps three properties, with a "What is retrieved" column (after
   Croft et al., Table 1.1). The alternative is a fourth property.
7. **Kingdomware example.** Approved: Search in Professional Domains uses Kingdomware (579 U.S. 162), not Roe
   v. Wade, as its citation-format example.
8. **Coursework passages.** The passages removed from Designing a Modular Search Engine wait in its memo for the
   Coursework page.
9. **The 130-word limit.** Plan (owner): extend the pilot across the whole IR collection, then, once it is live,
   have models from different families read each Results page beside its article and report whether the
   results are reasonably comprehensive. If they consistently miss things, raise the limit and redo those
   parts and the later ones. The test needs the Results tab, whose build is not yet approved.
10. **Review ledger.** Rows for these reviews are to be added on approval, once the texts are final.

Follow-ups outside the pages (not in this PR):

- **Collection summaries in the guide.** The guide's summary limit (80 words for pages other than articles)
  should except listed collections. Their summary is the /library panel's blurb, which
  `tools/test_tree_depth.py` holds to one sentence of at most 40 words. The pilot's longer collection summary
  failed CI and was reverted to the live one.

- **`tools/search/check_porter.py`** still reads `app/content/wiki`, so it no longer checks the stemmer on page words.
- **`tools/experiments/foundations/modular_sketch.py`** still says "the unit project" and uses `/wiki/` URLs.
- **`modules-site.svg`** has no dense or hybrid modules.
- **`tools/bibliography/test_bibliography.py`'s startup budget** fails on this machine on main as well
  (about 1,250 ms against 1,000 ms without the parse cache); CI is the reference.
