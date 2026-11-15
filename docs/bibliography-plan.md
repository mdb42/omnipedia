# Bibliography engine: plan (draft, Nov 2026)

A plan for one bibliography across omnipedia.tech, written for review before and during the build.
Context: `docs/site-roadmap.md` (section "Bibliography engine").

## The site today

- About 650 Markdown pages: course wiki articles and a library of ~500 reading notes, mostly on
  Anthropic research. Flask, no database; content is loaded at startup (`app/wiki.py`), and search is
  built at startup too (`app/search.py`). Every push to `main` deploys.
- Each page ends with a `## References` list in roughly APA style, written by hand (by models, reviewed by
  other models). There are no citation keys; in-text citations are author-year prose.
- `tools/analysis/refs.py` (local only, not deployed) already parses every entry and groups entries into
  works. Current output:
  - 3,306 entries → 2,048 works; 25 entries unparsed; 104 entries are notes, not citations.
  - By type: 806 websites, 502 journal articles, 310 proceedings, 144 preprints, 142 books, 70 chapters,
    12 theses, 7 datasets, 55 other.
  - Identifiers: 80 works have a DOI, 257 an arXiv id, 962 a URL.
  - 1,615 works are cited by one page; 433 by two or more; the top work (Manning et al., *Introduction to
    Information Retrieval*) by 80.
  - Flagged for review: 93 possible duplicates, 29 works whose renderings disagree (year, venue,
    pages), 94 in-text citations with no matching entry.
- **Constraint:** the library is frozen while the owner writes a paper from it. The bibliography must
  not edit library notes. Problems it finds there are logged for later, unless one is major.

## Goals

1. Transparency: every claim's source is one click away, with every page that relies on the same source.
2. A clean record: one canonical entry per work, with duplicates and conflicting renderings resolved.
3. Expansion: the bibliography's citation graph points to what we should read next.
4. One BibTeX source for the site's LaTeX papers.
5. Machine-readable, so agents using the JSON API can follow sources too.

## Design decisions (proposed)

**D1. Derived first, canonical later.** For now the bibliography is *derived* from the pages' References
sections at startup, as search is, plus a small reviewed overrides file. Pages are not rewritten to cite
by key, since that would touch every page and break the freeze. Citation keys (`[@id]`) can come later, page
by page, once the record is clean.

**D2. Overrides file.** `app/content/bibliography/overrides.yaml` holds the decisions the parser cannot
make:
- merges ("these two ids are one work");
- splits;
- canonical metadata (the correct year, venue and pages, a DOI found by enrichment);
- the source of each correction (who decided it and why, a DOI or URL).

The pages keep whatever they say; where a page disagrees with the canonical record, a report lists it.

**D3. Stable ids.** Ids look like `<first-author>-<year>-<first title words>`, e.g.
`manning-2008-introduction-information-retrieval`. Once published an id never changes. If the
canonical metadata changes (a corrected year), the old id becomes an alias that redirects, as
`SLUG_ALIASES` does for pages.

**D4. The parser moves into `app/`.** `app/bibliography.py` (deployed) holds the parser and the work
index; `tools/analysis/refs.py` becomes a thin report over it, so the site and the tools never
disagree. Budget: the build must add well under a second to startup (it takes ~5 s today in the
analysis tool, which also does reporting work).

**D5. Work pages are not search competitors.** CI requires every article to be the top search result
for its own title. A work page titled like a paper would compete with our note on that paper. So work
pages stay out of the main search index (or enter as a separate section), and a work page links to our
note on the work when one exists. Notes are matched to works by their `source:` URL or arXiv id.

**D6. Honest status.** Entries already state a read status in some places ("abstract only", "not
read", "secondary"). The work page shows it, so readers know which sources we actually read.

## What gets built

### M1: the engine and public pages (no content edits)
- `app/bibliography.py`: parse, group into works, apply overrides, build at startup.
- `/bibliography`: every work, filterable by type and year, sortable by title, year or citation count,
  with a search box over authors and titles.
- `/bibliography/<id>`: the full record; every citing page with the locators cited (chapter 4, §7.1);
  the variant renderings; our note on it if there is one; DOI, arXiv and URL links; BibTeX; read status.
- Each References entry on every page links to its work page. This is done at render time, so no
  Markdown changes.
- `/bibliography.bib` (everything) and per-work BibTeX.
- API: `/api/bibliography` and `/api/work/<id>` in the JSON API and `/openapi.json`.
- Tests: smoke-test every work page; ids unique; every alias resolves; BibTeX parses; startup budget.

### M2: cleaning the record
- Work through the 93 possible duplicates, 29 conflicts and 25 unparsed entries, as overrides with
  stated sources. Each decision is checked by a second model.
- Course pages (not frozen) may be fixed in place. Library notes get overrides and a logged item for
  after the freeze.
- Add the bibliography checks to the lint report: citations with no entry, entries never cited, and
  unresolved identifiers.

### M3: enrichment and the reading queue (local tools, `tools/bibliography/`)
- Look each work up in open metadata: OpenAlex first (no key needed), then Crossref and the arXiv API.
  Match by DOI or arXiv id where we have one, otherwise by title, authors and year with a strict
  threshold. Low-confidence matches go to review, never straight into the record.
- Cache every response, and record the source and date of each enriched field.
- From the enriched works' own reference lists, build the **reading queue**: works cited by several of
  our sources that have no note of ours, ranked by how many of our sources cite them and how central those
  sources are.
  - First a local report; later perhaps a public page.
  - It pairs with the roadmap's "missing articles" tool (concepts mentioned with no page).
- Citation graph data for later: which of our works cite each other.

### M4 (later, separate): the Sources tab
The page tabs (Article · Sources · History · View source) are a separate project. Sources is the page's
own works drawn from the bibliography, grouped by section of the page where they are cited.

## Revisions after review 1 (Fable, Nov 13)

Adopted; these override the sections above where they differ.

- **Id lock file** (`app/content/bibliography/ids.lock.json`): each work id maps to fingerprints of its
  entries (page slug plus a hash of the normalized text). A cluster keeps the locked id of any member;
  CI fails if a locked id disappears without an alias. Overrides refer to locked work ids. Overrides
  for a single entry (splits, unparsed fixes) key to page plus entry hash.
- **Fail-soft build:** a bad entry renders as plain text. If the whole build fails, pages still serve
  without bibliography links.
- **Read status per citation**, shown per citing page; "not stated" where none is given.
- **Verification status per work** (identifier resolves and title matches, or unverified), shown
  beside read status. This also defines "major" for the freeze exception: a cited work that does not
  exist, or a claim attributed to the wrong work.
- **biblatex** (`@online` for websites); the citation key is the work id, and is as permanent as the id.
  CSL-JSON records in the API.
- **Variants shown openly:** the canonical record, then each rendering with the pages that use it.
- **Search engines (owner: everything findable).** A work page is indexable once its work is verified
  (it exists and its title matches); until then `noindex`, so search engines never spread a citation
  that may be wrong. Verification also brings the abstract and citing sentences that keep pages from
  being thin. One rule in code decides this.
- **The owner's paper** cites by hand; the `.bib` export is not urgent, but worth a mention on the site's
  reflection page if it ships first.
- **Tests:** a golden file of hard entries, overrides still apply, entry counts reconcile.
- **New order:** M1 → M2 *lookup* (identifier resolution, metadata, existence check; results go in a
  cached enrichment file, never in overrides; precedence overrides > enrichment > parsed text) →
  M3 *cleaning* (with sources from the lookup) → M4 *reading queue* → Sources tab.
- **Rules for "one work"**, to be written before cleaning: a preprint and its published version are one
  work with several identifiers; an Anthropic landing page for a paper merges into the paper; a chapter
  of a single-author book is a locator, while a chapter in an edited volume is its own work; editions
  follow a stated rule.
- **Websites:** same model, own id rule (often no author or year), URL normalization, an archive snapshot
  link; grouped by site on the index.
- **Reading queue tiers:** first, works cited by several of our own pages with no note (no lookup
  needed); then the citation graph, normalized for age, weighted by topical closeness to our notes,
  open access preferred. Never present citation counts as quality.
- **Later:** show the sentence in which each page cites a work (from the in-text matcher); public
  maintenance lists for unverified works and orphan citations.
- **To verify at lookup time:** the reviewer reports that OpenAlex has required a free API key since
  Feb 2026, and suggests Semantic Scholar for ML reference lists.

## Open questions for review

1. Is derived-first (D1) right, or should we invest in citation keys sooner?
2. Should the 806 website works (mostly Anthropic pages cited by library notes) be treated like papers,
   or grouped by site with a lighter page?
3. How should a work page present conflicting renderings: show only the canonical one, or list the
   variants openly?
4. What should the reading queue rank by, beyond co-citation count?
5. Anything Wikipedia (citation templates, "citation needed"), arXiv, Zotero or Semantic Scholar does
   that we should copy, and anything to avoid?

## Stage 2 built: lookup (Nov 14)

`tools/bibliography/lookup.py` resolves DOIs and arXiv ids (free single-work calls to OpenAlex, with
Crossref, the doi.org handle service and the arXiv API as fallbacks), searches titles of books, articles,
proceedings, chapters, theses and preprints without identifiers (OpenAlex while the daily budget lasts,
then Crossref and arXiv), and checks website URLs. Matching is strict: title similarity at least 0.9 (with
the same numbers in both titles), year within one, same first-author surname. Results go to
`app/content/bibliography/enrichment.json`. `app/bibliography.py` shows each work's status. It applies the
canonical title, year, venue and identifiers only to works verified through their own identifier: a
title-search match makes a page indexable but does not rewrite the record. Raw responses are cached in
`tools/bibliography/cache/` and the owner's report goes to `tools/bibliography/out/lookup-report.md`
(both gitignored). Tests: `tools/bibliography/test_lookup.py`. The verified answer on OpenAlex: a free
key is required ($1/day; single works free, searches $0.001).

**Checks by hand (Nov 14).** Works the indexes miss or misdate (a reprint's year, a book review listed as
the book, an affiliation read as an author) get a `verified` override with the source checked by hand
(publisher, author or DOI page) and a reason. The site then shows them as verified, whatever the lookup
found; the lookup report lists them under "Verified by hand". First pass: 60 works; the library pages
concerned are listed in `docs/reviews/2026-11-14-citation-fixes.md`.
