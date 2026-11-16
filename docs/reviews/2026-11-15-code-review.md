# Code review of the site (2026-11-15)

A review of everything the site runs: `app/` (5,200 lines of Python, 1,600 of templates, 1,160 of JS and
CSS), the deploy workflow, and the database tools. Nothing was changed.

**Method.** One reviewer (Claude Fable 5.2, orchestrating) read the core (`__init__`, `routes`, `wiki`,
`render_cache`, `static_media`, the workflow) and measured the live site. Four independent reviewers
(same model, separate contexts) each read one area in full: search, bibliography, database, and
templates with the front end. Each finding is marked **confirmed** (reproduced by running something or
measured) or **plausible** (from reading). The orchestrator re-checked the findings marked ✔.

## The findings that matter most

| # | Finding | Status |
|---|---|---|
| 1 | **Each server process uses about 1 GB of memory.** Locally: 650 MB after rendering the pages, 1,036 MB after the search index (about 380 MB of it the index: 115,820 per-sentence sets and nested postings), 1,056 MB with the bibliography. In production the page part is probably lower, since pages come from the render cache. | confirmed ✔ |
| 2 | **Responses are not compressed.** The evidence map is 380 KB of HTML with no `Content-Encoding`. | confirmed ✔ |
| 3 | **`restore.py` cannot restore any backup taken since migration 0002.** It recreates every table in one target schema, so `content.page` and `stage.page` collide. The backups themselves are intact; the restore test passed only for the old single-schema tables. | confirmed ✔ |
| 4 | **Search has no pagination.** "claude" has 292 results; 20 are shown and `page=2` is ignored. | confirmed |
| 5 | **Two request paths grow memory without limit:** `fold` (bibliography search) and `stem` (site search) use unbounded caches fed by request input. | confirmed |
| 6 | **Spelling correction has no per-request cap:** a query of 50 unknown words takes 430 ms against 4 ms normally, and any unknown word is corrected even when the rest of the query matches (`foo:bar` becomes `too:bar`). | confirmed |
| 7 | **No security headers, no integrity hashes on CDN scripts, no custom error pages.** | confirmed ✔ |
| 8 | **The instant-search index is a 2.3 MB download** (5.9 MB parsed), fetched on first focus of a search box, and it grows with every page. | confirmed ✔ |
| 9 | **A malformed correction or lookup record can stop the site from starting** (`routes.py:233` builds `_BIB_TEXT` outside the bibliography's fail-soft guard) or break `/bibliography.bib` (`bibliography.py:872`). CI is the only gate today. | confirmed |
| 10 | **The warehouse load lock is held on a separate session from the work.** If that session drops mid-load, a second loader can delete the first one's staged rows, and the first then retires every page (recoverable by reloading, since pages are retired, not deleted). | plausible ✔ (read the code) |

Finding 1 sets the site's capacity: the number of worker processes that fit in the App Service plan's
memory. It also explains the owner's workstation running out of RAM while agents ran local copies.

## By area

### Core: startup, routing, rendering (orchestrator)

- **Everything is built at import time as module globals** (`routes.py:17-24`, `76-84`): pages, search
  index, bibliography, counts, background threads. Nothing can be reloaded without restarting the
  process, which is the opposite of the roadmap's "no rebuild when content changes".
- **`routes.py` mixes four jobs** in 625 lines: page routes, bibliography routes, the JSON API, and a
  130-line OpenAPI document.
- **Per-request recomputation** of static values: `wiki.all()` sorts all pages on every `/wiki/`,
  `/library` and course view; `/bibliography` recomputes types, years and the verified count each time.
- **No render cache locally:** a local start renders all 654 pages (25 s). Production takes them from the
  cache built at deploy. Writing the cache after a fresh render would fix local starts too.
- **The server's startup command and worker count are not in the repository.** App Service's default is
  one worker unless `PYTHON_ENABLE_GUNICORN_MULTIWORKERS` or a custom command is set. With one
  synchronous worker, one slow request delays everyone.
- **`SECRET_KEY` falls back to a random value per process** (`__init__.py:12`): harmless now, wrong as
  soon as sessions exist with more than one worker.
- **Deploys:** the deploy job rebuilds the caches the build job already built (about 3 minutes), and a
  docs-only change still deploys and restarts the site.
- Solid: route parameters are clamped and validated, redirects for renamed and moved pages are
  consistent, shortcode arguments are checked by regex, and the render cache can only make startup
  faster, never change what is served.

### Search

| Finding | Where | Status |
|---|---|---|
| Index costs ~380 MB per process | `search.py:186-203` | confirmed |
| No cap on spelling correction; auto-corrects any unknown word | `search.py:383, 492-572` | confirmed |
| `stem` cache unbounded, fed by queries | `search.py:34` | confirmed |
| `passages()` re-tokenizes every hit per `/api/search` call (44 to 86 ms against 5 ms for the search) | `search.py:411-423` | confirmed |
| No pagination | `routes.py:154` | confirmed |
| Section filter dropped by correction links, instant results and "All results" | `search.html:24-29`, `search-ui.js:57,85` | confirmed (links); read (JS) |
| Browser matches finished words only through surface forms, the server stems: "recombining" finds 30 pages on the server and nothing instantly; the parity test's queries come from titles and miss this | `search-core.js:76-78` | confirmed server side |
| Query-language edge cases: `-pagerank` alone, `k-means*`, `μ*` | `search.py:389`, `query.py:182` | confirmed |
| `gzip;q=0` ignored | `routes.py:168` | confirmed |

Solid: escaping holds on the server and in the browser (also for untrusted content), the query parser
never raised on adversarial input, grouping matches between server and browser.

### Bibliography

| Finding | Where | Status |
|---|---|---|
| Import-time fail-soft gap (`_BIB_TEXT`) | `routes.py:233` | confirmed |
| Non-string `edition` crashes BibLaTeX output | `bibliography.py:872` | confirmed |
| Entry-level overrides lose to enrichment (latent: none exist yet) | `bibliography.py:957-1000` | confirmed |
| `fold` cache unbounded, fed by `q` | `bibliography.py:51` | confirmed |
| DOI capture keeps trailing `>` or `**` | `bibliography.py:145, 299-301` | confirmed (no current page hits it) |
| BibLaTeX escapes `doi` and `url`, which are verbatim fields (1 DOI, 4 URLs affected) | `bibliography.py:877, 882` | confirmed in output |
| Quadratic regex on a crafted 48 KB entry (2 s) | `bibliography.py:164` | confirmed |
| Partial enrichment not rolled back on error | `bibliography.py:974-1008` | plausible |

Solid: link insertion cannot inject markup, lock and alias handling is covered by CI, filters and paging
are clamped, both templates escape every field.

### Database

| Finding | Where | Status |
|---|---|---|
| Restore broken for multi-schema backups; no backup or restore test | `restore.py:145-147` | confirmed ✔ |
| Load lock on a separate session | `warehouse_load.py:794-861` | plausible ✔ |
| Imported tables (ledger, judgments) have no mass-delete guard: a missing file reads as zero rows | `load.py:309-355`, `warehouse_load.py:488-625` | confirmed by reading |
| No retry when the database is unreachable at startup | `warehouse_load.py:902-931` | confirmed by reading |
| `/stats` can stay stale for six hours after a deploy | `home_stats.py:210-214` | confirmed by reading |
| Backup is not a consistent snapshot; drops collations, CHECKs, indexes | `backup.py:42-99` | plausible |
| Whole snapshot held in memory in a serving worker during the load | `warehouse_load.py:722-843` | confirmed (measured) |
| "Lowercase only" CHECKs accept uppercase under the default collation | migrations 0002, 0004, 0006 | plausible |

Solid: reconciliation order, idempotency and NULL-safe comparisons; no statement touches an
authoritative table; only constants are formatted into SQL; credentials do not reach logs.

**Largest saving:** passages are about 14 of the 20 million characters staged, deleted and re-inserted on
every deploy. Sending text only where its hash changed should cut the load from minutes to under one.

### Templates and front end

*Matters today:*
- No security headers; CDN scripts are version-pinned but have no `integrity` attribute.
- Heading anchors land under the sticky nav on all articles (`style.css:634`).
- Contrast below 4.5:1: `.tag-accent` (3.05:1), code comments (3.06:1); the search box border is 1.28:1.
- The search page has no `<h1>`; the 404 page is the framework's bare one.
- KaTeX and highlight.js load synchronously on every page; 258 of 654 articles need neither.
- Static files are sent `no-cache`, so the stylesheet is revalidated on every page view.
- Breadcrumbs cannot wrap; 609 of 654 are wider than a 360 px screen (plausible).
- About 150 lines of unused CSS (29 classes); two rules defined twice.

*Safe only because content is trusted (the security work before contributions open):*
- Raw HTML passes through Markdown (`wiki.py:276-281`), also in captions and reference entries.
- Wikilink labels are not escaped (`wiki.py:257-263`).
- `javascript:` URLs are accepted in Markdown links and in the `source` field.
- Demo scripts load from blob storage without an integrity hash (the manifest already holds each one).
- The search cache is a pickle read before its key is checked (`render_cache.py:155`).
- Index-build regexes are quadratic on hostile input (`search.py:61-63`).

Solid: no `|safe` anywhere, request input is escaped on every route, the instant-search box has correct
ARIA and keyboard handling, every article has a clean heading order, tables and code scroll inside
their boxes.

## Proposed order of work

**Step 1. Hardening (small, independent changes).**
Compression; security headers and integrity hashes; cache headers for static files; a 404 page;
anchor offset, breadcrumb wrapping and contrast; bounded `fold` and `stem` caches; a cap on spelling
correction and "did you mean" instead of silent correction; search pagination and the section filter;
the two bibliography fail-soft gaps; fix and test `restore.py`; the load lock taken inside the
transaction; a guard on imported tables; retry when the database is down; skip deploys for docs-only
changes; record the startup command in the repository.

**Step 2. Capacity.**
Shrink the search index (lazy sentence terms, arrays for positions), then measure. Decide workers and
threads from the plan's memory, with `--preload` so workers share pages. Load passages by hash.
Replace the downloaded instant index with a smaller one or a server-side suggestion endpoint, since it
grows with the content.

**Step 3. Structure, as the first half of the roadmap's content store.**
- One `Site` object owning pages, search index and bibliography, swapped atomically on reload, in place
  of the module globals. Files back it today; the database backs it later. This is the interface the
  content-store design document should define.
- Routes split into blueprints (pages, bibliography, API); the OpenAPI document in its own file.
- `bibliography.py` split along its sections (parse, works, export, enrich, linking), with one schema
  check for overrides and lookup records at load.
- One tokenizer shared by indexing, querying, highlighting and the browser (five hand-synced copies today).
- Template macros for the repeated outline, card grid and breadcrumb.

**Step 4. Before any outside contribution (roadmap: moderation).**
A sanitizer with an allowlist on rendered Markdown, a URL scheme allowlist, escaped link labels,
integrity hashes on demo scripts, length caps before parsing, and a non-executable cache format.

## Limits of this review

- Memory was measured on Windows in a local process that rendered every page; production loads pages
  from the cache and will differ. The worker count and plan size on App Service were not checked.
- The database was reviewed by reading only; no statement was run against any database.
- The browser side was read and rendered through the test client, not exercised in a browser.
- `tools/` beyond `tools/db` (experiments, figures, vault scripts, analysis) was not reviewed.
