# Tree migration, release 3: acceptance run (2026-12-18)

The acceptance run of `docs/design/tree-migration.md` ("Before merge: acceptance run") for PR #376, by Claude Opus 5.5
(agent). Old tree: main at `65cd3650` (release 2, #374). New tree: the PR's three commits, `bff7d2ae` (code),
`33c99077` (move), `7d270b8b` (structure). Every comparison is per item (page uid, query, URL), never an aggregate;
the counts below summarize lists that are in the raw outputs.

Tools (committed in `tools/tree_migration/`): `snapshot.py` (per-page facts of one checkout, run on both),
`compare.py` (item-by-item diff), `http_check.py`, `warehouse_facts.py`, `rollout_loader.py`, `rollout_site.py`,
`provenance_check.py`. Local only: a detached worktree of `65cd3650` for the old side, a local SQL Server Express
database `omni_tree` (created for this run, all migrations through 0009), local content stores (`STORE_DIR`). No
Azure resource was read or written.

## Summary

| Gate | Result |
|---|---|
| Rollout | pass: the release-2 loader refuses the new snapshot as `incompatible` before writing anything, by all three paths; the release-2 site refuses the new published tree and keeps serving; the new site refuses the old published tree (tree rules) and keeps serving |
| Identity | pass: all 891 uids kept; 4 added (the new collection pages); review rows resolve to the same uids |
| Navigation | pass, with the expected differences listed below (9 breadcrumbs, 3 parents, 2 child lists) |
| HTTP | pass: 3,897 old paths × GET/HEAD × with/without a query string, 0 failures |
| Rendering | pass: identical on 889 of 891 pages; the 2 differences are the allowlisted collection pages |
| Search | pass: the target's rank is unchanged on all 257 evaluation queries, lexical and full (hybrid) |
| Reviews and history | pass: review status identical on every page; revision counts and dates differ only by the migration commits, and are identical once `.mechanical-commits` lists them (trial) |
| Provenance | pass: 4 redacted pages (a collection, a unit, an article, a moved page) answer 410, the 78 pages that show them 503, assembled pages 503, before and after a generation swap; in the warehouse, the redacted collection page's text was refused and scrubbed (the four-page load was still waiting on SQL Server when this was written, see Provenance) |

## Rollout

- **Old loader, new snapshot.** The release-2 loader (`app/warehouse_load.py` of `65cd3650`, loaded by path) against
  the new tree's snapshot (`compatibility_version` 2) on a warehouse holding the old tree: `autoload` returned
  `incompatible` ("its content needs compatibility 2, this code supports 1"); the startup thread
  (`start_from_settings`) and the published-snapshot load (`apply_published`) each logged the same refusal and
  finished (`apply_published` recorded it as final). `meta.[load]` rows, pages and revisions were (1, 891, 5246)
  before and after: no load row was created.
- **Old site, new published tree.** The release-2 site with a local store whose pointer names the new tree:
  reconciliation answered `incompatible` ("state 2 needs compatibility 2; this code supports 1: waiting for a
  deploy"), and the site kept serving its own 891 pages (`/`, `/wiki/pagerank`, `/academics/csc-790`,
  `/api/browse/csc-790` all 200).
- **New site, old published tree.** The new site with a store holding only the old tree (a rollback of the store, or
  the publisher lagging the deploy): the builder refused the tree (exit 74, the tree rules: `topic:` and `course:`
  belong to the old layout), reconciliation recorded the failure for that content and code (not retried), and the
  site kept serving its own build (895 pages). On App Service the pointer's commit depth would be behind the deployed
  commit, so reconciliation would wait (`behind`) without building; that path needs the deploy's `.commit-depth` and
  was not exercised locally.
- **New site, new tree; restart.** Every new-code run above started from nothing and built or loaded the new tree; the
  provenance run below activated a published state of it. A rollback of the deploy to release 2 is the "old site,
  new published tree" case: refused, old tree served.
- **New loader, new snapshot.** Loaded (below). The new loader takes a compatibility-1 snapshot too (1 <= 2); the
  load order (commit depth) keeps it from going back.

## Identity

From `compare.py` over the before and after snapshots of the site (`snapshot.py`):
- uids: 891 before, 895 after, 0 lost; added `about-this-site`, `abstract-algebra`, `evolutionary-computation`,
  `language-models`.
- slug, type, title, summary and tags: unchanged on all 891.
- URL: `/library/<slug>` on all 895; section `library` on all 895.
- Source hash: changed on 889 pages (the frontmatter: `topic:` to `parent:`, `course:` removed), unchanged on 2
  (`anthropic-research`, `data-science`: collections with nothing to change).
- Review hash (release 2): unchanged on 889; changed on `information-retrieval` and `statistics`, the two allowlisted
  collection pages whose bodies the structure commit edits (the prose link to `/academics/...` on both; the course
  units' order on `information-retrieval`). Their review status does not change: `information-retrieval` has no
  review, `statistics` was already "changed since its last review".
- Warehouse (below): every review row resolves to the same uid; review state per page unchanged.

## Navigation

- Breadcrumbs: the chain of ancestors of every page is the same pages before and after (a course step compared as
  the collection it became), except 9, all by design: the six pages of `language-models-from-scratch` gain
  `language-models` above it (it became a unit), `language-models-from-scratch` itself gains `language-models`, and
  `how-this-search-works` and `how-the-content-analysis-tools-work` gain `about-this-site`. Every step's label is its
  page's title; the first step is Library on all 895.
- Parents: equal to the old `topic:` (or, for a course's topic page, the collection the course became) on every page
  but the 3 reparented ones above.
- Child lists (exact order, planned pages included): unchanged on every topic page except `information-retrieval` and
  `statistics`, which gain the course units. The course outlines are kept: CSC 742, CSC 790 and MTH 532's units are
  the first children of their collections in the outline's order; MTH 645's 12 units are in order, but after
  `statistical-learning-theory`, because the `statistics` page links that unit in its prose before the list (the
  members follow the page's first links; no prose was changed). Owner decision (below).
- `/api/browse/site`: before `language-models-from-scratch, anthropic-research, data-science, statistics,
  information-retrieval`; after `language-models, anthropic-research, data-science, statistics,
  information-retrieval, abstract-algebra, evolutionary-computation` (listed) and `about-this-site` (unlisted).
- Sitemap: 2,101 URLs before, 2,098 after; the 7 URLs only before are `/academics`, the five course pages and `/wiki/`;
  the 267 `/wiki/<slug>` page URLs became `/library/<slug>`; every page is in the sitemap.

## HTTP

`http_check.py` on the new site: every URL of the old sitemap, every page under `/wiki/`, `/research/` and
`/library/`, every old alias under each prefix, the old `MOVED_TO_COURSE` slugs, the old indexes and course pages, and
two unknown paths: 3,897 paths, each by GET and HEAD, without and with a query string (`?x=1&y=two`). Results: 8,380
answers 200 (URLs that stay), 7,200 answers 301 with exactly the expected `Location` (query string kept) whose target
answers 200 (one hop), 8 answers 404 (`/academics/xyz-000`, `/wiki/no-such-page`); 0 failures.

## Rendering

- Rendered HTML (each link reduced to its target page): identical on 889 of 891 pages; differs on
  `information-retrieval` (link and list order) and `statistics` (the link).
- Passages (heading, anchor, text): identical except `information-retrieval` (the reordered list).
- Resolved link targets: identical on all 891. Media: identical on all 891 (static paths unchanged).
- Backlinks: identical except 22 units that gain one backlink, from their new collection page.

## Search

Over the 257 queries of `tools/search/eval/known_items.tsv` and `tools/search/queries.tsv`, top 20, lexical (BM25F)
and full (hybrid, on both sides):
- the target's rank is the same on all 257 queries in both rankings;
- new collection pages enter some lists (lexical: `evolutionary-computation` 3 times, `abstract-algebra` 2,
  `language-models` 1; full: 4, 3 and 1);
- with them left out and the lists cut to the same length, 47 lexical and 49 full lists differ in order only (near
  ties: four more documents change every IDF slightly), and 4 lexical and 8 full lists change one member at their
  tail (listed in `compare.py`'s output, e.g. K183 "long division of polynomials..." swaps `polynomial-rings` for
  `fermats-little-theorem` at rank 19);
- grouping: the title query of each of the 85 landing pages: 24 result pages differ at all (new collection pages
  entering, near ties); no result shown on both sides folds a different landing page under it;
- CI on the PR: every article first for its own title (895, 0 failures), browser parity (2,600 typed queries and
  5,645 grouped lists, 0 differ), the hybrid tests; `section=wiki|library|research` accepted (smoke test and
  `tools/search/test_search.py`).

## Reviews and history

- Site, review status per page (`/api/page` `review`): kinds, verdicts, dates, `changed_since_review` and
  `first_published` identical on all 891 pages; only `revisions` (and the summary line that states it) differ: +1 on
  622 pages, +2 on the 267 moved pages, until the follow-up.
- Dates: 865 sitemap dates show 2026-12-18 until the follow-up.
- Follow-up trial: with `app/content/.mechanical-commits` listing the three commits (not committed),
  `app/lastmod.py` gives the same date for all 908 files that exist on both sides and the same revision count for all
  891 pages as main; the 4 new pages are dated 2026-12-18 with 1 revision each.
- Warehouse, after a real load: the old tree loaded by the release-2 `load.py` (891 pages, 5,246 revisions); then the
  new tree by the new `load.py` from its snapshot: all 891 uids kept; slug, type, title, status, word count and the
  counts of sections, passages, links and citations identical on every page; section `library` and `course` null on
  all 895; parent changed only from none to a collection (44: the 41 course topic pages and the 3 reparented); review
  hash changed only on `information-retrieval` and `statistics`; review state (`review.page_review_status`), review
  count and last review date identical on every page; history kept on every page (the old revisions are the first
  of the new); revisions added: 1 on 622 pages, 2 on 267, none on 2.
- Mechanical marks, trial: a local commit adding `.mechanical-commits` (never pushed), loaded by `load.py --repo`:
  1,160 revisions marked mechanical, exactly the 891 pages' added revisions (622 × 1 + 267 × 2); none other. The
  `/stats` "Recently updated" query (`app/home_stats.sql`) then lists the content edits of 2026-12-18 05:06
  (`19923543`), not the migration.

## Provenance

`provenance_check.py`: a local store with a suppression record (version 1) naming the source hashes of
`abstract-algebra` (a collection), `web-crawling` (a unit), `pagerank` (an article) and `division-algorithm` (a page
moved from `app/content/wiki/`), all four in one record (the design says "in turn"; one record covers the four cases
and their interactions; the expectation is computed for the union). The record is published with a tree in which one
unrelated page (`k-means`) is edited, so the site's own build and the published state differ.
- Expected, computed by the script from the snapshot (links, backlinks, parent chain, members), not by the code under
  test: 4 pages 410, 78 pages 503, 813 pages 200.
- Before the swap (the site's own build with the record applied at startup): 4 redacted, 78 withheld; every page's
  `/library/<slug>`, old `/wiki/<slug>` and `/api/page/<slug>` answered as expected (410, 503, or 200 with the old
  URL 301): 12 × 410, 234 × 503, 1,626 × 200, 813 × 301; `/`, `/library`, search, `/api/search`, `/api/browse`, the
  sitemap, llms.txt, the bibliography, `/stats`, the search index and `POST /mcp` all 503.
- After reconciliation activated the published state (the `k-means` edit served): the same, 0 failures.
- Warehouse: a load of the new tree by `load.py` with the store's record (`STORE_DIR`, load key suffix ` s1`) refused
  the redacted text: "1 redacted pages: their text refused"; page text, 2 sections, 2 passages, 10 links and 5 tags
  scrubbed. That load ran with the first attempt's record, in which only `abstract-algebra` (the collection; its file
  has LF endings) matched (see "Found during the run"); the load with the corrected four-hash record was still waiting
  for a memory grant from SQL Server Express when this was written (the machine had under 1 GB of memory free and
  SQL Server's target memory had fallen to 12 MB), and was left to finish rather than killed mid-load. The redaction
  path itself (`without_redacted`, `SCRUB`) is the one `tools/db/test_snapshot.py` and `test_load.py` cover; the
  migration does not change it.

## Found during the run

- The site's source hash normalizes CRLF to LF (`app/manifest.py`); a redaction hash computed from a Windows checkout's
  raw bytes matches nothing. The first provenance attempt did that (only the LF-only new page was redacted);
  `provenance_check.py` now hashes as the site does. `tools/redact.py` takes slugs, so the owner's path is not
  affected.
- `tools/db/load.py` reads the blob suppression record through `store_from_environ`, which answers None when
  `STORE=off`: with `STORE=off` and `STORE_DIR` both set, the load silently uses the git mirror alone. Not changed
  here (it predates the migration); worth a refusal in a later PR.
- Local test runs need `STORE` unset: `tools/test_reconcile.py`'s end-to-end test inherits the environment, and with
  `STORE=off` waits 15 minutes and fails. CI does not set it.
