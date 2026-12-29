# omnipedia.tech

Personal site (Flask) hosted on Azure App Service as `Omniverse`.

## Commit trailers (attribution, from 2026-11-15)

Every commit that writes or reviews content or code ends with trailers naming who did it, which the
History tab will read (publication rule 1 in `docs/plan.md`):

    Written-by: <model and role, e.g. Claude Opus 5.5 (agent)>
    Reviewed-by: <model and role>          (one line per reviewer; omit if none)
    Co-Authored-By: <the usual attribution line>

Name the model that actually did the work (a subagent's model, not the orchestrator's) and say `(owner)`
for the owner's own work. Commits before this date have no trailers; history built from them says so.

## Deploys

- **Every push to `main` deploys to production** via `.github/workflows/main_omniverse.yml`.
  Work on a branch and open a PR with `gh pr create`; PRs run the build and all tests without
  deploying. Merge only with the user's approval, after the checks pass (`gh pr checks`).
- The smoke test imports the app and requests `/`, `/library`, every page, and the old URLs (`/wiki/`,
  `/research/`, `/academics/`), which must reach their page in one 301. Add other new public pages to it.
- The search tests (`tools/search/test_search.py`, `tools/search/test_parity.py`) also run in CI.
  Every article must be the top search result for its own title, so a new article fails the
  build if its title is not distinctive.
- A push that changes only documentation (files under `docs/` except `review-ledger.tsv` and `review-passes.tsv`, and Markdown at
  the repository root), local tooling (`tools/` outside `tools/db/` and `tools/search/`, which the deploy job runs, and
  `requirements-dev.txt`), or published content while the site reconciles with the store builds and tests but does
  not deploy: `tools/deploy_needed.py` compares with the commit the live site reports at `/api/version`. A manual run
  of the workflow always deploys. The redesign of the workflows is `docs/design/pipeline.md`.
- Hosting: App Service plan B1 (1 CPU, 1.75 GB). The Startup Command is empty, so App Service runs its
  default gunicorn with one worker. Each process uses about 1 GB (pages, search index, bibliography), so
  do not add workers or change the command until the index is smaller (code review, step 2).
- The repository is public: CI fails on a committed path naming a home folder (`C:\Users\<name>`, `/home/<name>/`;
  `tools/check_personal_paths.py`). Write local paths as an environment variable, `Path.home()`, `~/...` or
  `<scratchpad>/...`.
- `tools/` is left out of the deploy (the deploy job checks out the commit and removes it). A newer push cancels an older run of the same pull request; runs of main are never cancelled (a deploy cut short can
  leave no site): deploys queue one at a time, and a deploy runs only for the current head of main.

## Layout

- `app/` — the hosted site. No database; pages are Jinja templates extending `base.html`
  (KaTeX math and highlight.js are loaded globally).
  - Pages: one Library of flat collections (tree migration, release 3; `docs/design/tree-migration.md`). Every page is
    Markdown in `app/content/library/<slug>.md`, served at `/library/<slug>` by `app/wiki.py` (loaded at startup).
    Frontmatter: `title`, `summary`, `tags` (comma-separated, soft labels only, no hierarchy), `type` (`article` or
    `topic`), `parent: <slug>` (every page but a collection), `order:` (collections), `listed: false` (a collection
    kept off `/library`, the home page and `/stats`, such as `about-this-site`; still searched, in the sitemap,
    llms.txt and browse). Body: Markdown, `$...$`/`$$...$$` math (KaTeX), and
    `[[slug]]` or `[[slug|text]]` links; links to unwritten articles render as plain text.
    Every page is covered by the smoke test automatically. A page with three or more `##` sections shows a
    linked outline ("Contents") built from its headings (`app/outline.py`, tests `tools/test_outline.py`), so
    pages never describe their own route in prose.
    Visuals: `{{figure: name.svg | Caption}}`, `{{video: <YouTube id> | Caption}}` and
    `{{demo: name | Caption}}`, each on its own line. Figures are SVGs made by
    `tools/figures/<slug>.py` (shared style in `tools/figures/wikifig.py`, run with the system
    Python, which has matplotlib; a histogram that drops values must declare `dropped=N` and its caption state the count)
    into `app/static/wiki/<slug>/`; demos are plain JS in
    `app/static/wiki/demos/`. CI fails on a missing file. See the style guide's visuals section.
    Figures and demos are served from the public blob container `images` (`app/static_media.py`):
    after adding or changing any, run `.venv/Scripts/python.exe tools/storage/sync_static.py` and
    commit `app/static/wiki/blob-manifest.json`. A file is served from blob only while the manifest
    holds its current hash; until then it falls back to `/static`. Blobs are stored by hash
    (`wiki/<slug>/<first 16 hex>/<name>`, manifest format 2) and never overwritten, so a sync changes nothing live until
    its pull request merges. The manifest is published with the content, with
    the committed hashes of the files (`app/content/.asset-hashes.json`, written by the publisher), so a figure synced
    before its pull request reaches the site through the store without a deploy; an unsynced one deploys
    (`app/static_media.py`, `use_tree`; `tools/deploy_needed.py`). `STATIC_MEDIA_BASE_URL=` (empty)
    serves everything locally.
  - Structure: a collection (`type: topic`, no `parent:`) holds units (`type: topic` pages with `parent:` naming it)
    or pages; each topic page is an overview plus a curated list of `[[links]]` in reading order (planned pages are
    listed before they exist). Breadcrumbs walk the parents: Library / collection / unit / article. No course pages
    and no Academics or Wiki item in the nav. The tree rules (`app/tree_rules.py`, over the raw frontmatter: every page
    in `app/content/library/`, no slug twice, no duplicate keys, no `topic:` or `course:`, one existing topic parent
    that is no old alias, no cycles, every page reaching a root, `listed: false` only on collections, distinct integer
    `order:` on listed collections) run in CI's text check, the publisher and the builder. Tests:
    `tools/test_tree_rules.py`. Old URLs: `/wiki/<slug>` and `/research/<slug>` 301 to `/library/<slug>`, `/wiki`,
    `/research` and `/academics` to `/library`, `/academics/<course>` to the collection it became
    (`COURSE_COLLECTIONS` in `app/routes.py`; ENG 684 to `/library`), all keeping the query string; renamed slugs go
    in `SLUG_ALIASES` there. `section=` is accepted and ignored by the APIs.
    Commits that change only structure or paths can be listed in `app/content/.mechanical-commits` (full commit ids,
    one per line, `#` comments): `app/lastmod.py` skips them for dates and revision counts, and the warehouse loader
    marks their revisions `mechanical` (left out of "Recently updated" on `/stats`). The list is part of the content
    state (manifest field `mechanical_commits`) and published with the tree, so a change to it alone reaches the site
    through the store, without a deploy.
  - Article sources: CSC 790 articles are written from `vault-library/information-retrieval/IR Topic Outlines/`
    and `IR Draft Notes/`. Those notes cite internal course slides and have garbled math; write in
    our own words, cite the textbook and original papers, and verify formulas and numbers.
    Follow `docs/guides/style-guide.md` (draft 1; its open items are in `style-guide-decisions.md`). Write topics in course order, one at a time. Audit each
    new topic with `docs/guides/citation-audit.md` before it ships.
    CSC 742 (Evolutionary Computing) articles come from `vault-library/evolutionary-computation/`
    on the same terms; the plan and known errors in those notes are in `vault-library/evolutionary-computation/ec-wiki-plan.md`.
    MTH 645 (Applied Statistics) articles come from `vault-library/applied-stats/` and MTH 532
    (Abstract Algebra) articles from `vault-library/abstract-algebra/`, on the same terms. Worked
    problems are the site's own, or adapted from a credited source (a textbook's exercise) with new
    numbers; none is presented as homework, and pages do not describe the owner's coursework (that
    belongs on the owner's Coursework page and GitHub; owner, 2026-12-20). Show the path to an answer,
    not only the result: the approach, what was tried and why the method works. Write the solution in
    our own words, and verify every step.
    Their unit plans (topic slugs and planned articles) are in `vault-library/course-plans/` (moved out of the repository 2026-12-25); course texts:
    Pagano, Gauvreau and Mattie, *Principles of Biostatistics* (3rd ed., 2022), and Hungerford,
    *Abstract Algebra: An Introduction* (3rd ed., 2014).
    Experiments for the CS courses live in `tools/experiments/` (seeded; 30 runs, median and IQR);
    the math courses' scripts are in `tools/experiments/applied-statistics/` and `abstract-algebra/`.
  - Library: landing page `/library` (the listed collections, ordered by `order:`). Course material lives in the
    collections `information-retrieval` (CSC 790), `statistics` (MTH 645), `abstract-algebra` (MTH 532) and
    `evolutionary-computation` (CSC 742); unit plans are in `vault-library/course-plans/`. Slugs are
    unique and `[[links]]` cross between collections. Reading notes on papers add
    `date`, `authors`, `source` (URL of the original) to the frontmatter. Notes summarize in our own
    words with short attributed quotes; never republish papers or figures. Sources: Anthropic papers
    in `vault-library/anthropic/Research/` (the `Questions.md` files there are reflections by
    earlier Claude sessions, not the user's writing), the Karpathy GPT walkthrough as
    built in github.com/mdb42/ml-demos (`gpt_text_model/`); the earlier write-up of it was retired by the owner
    (2026-12-20), and the repository and the Language Models from Scratch pages are its record.
  - Artifacts: parked (not deployed) in `tools/artifacts/` until they get a dedicated full-screen
    presentation; see its README. Read every line of an artifact before adding it.
  - Statistics: the home page shows three in-memory counts (articles, collections, works cited) linking to
    `/stats`, which adds unit and per-collection counts (listed collections) and the warehouse figures
    (`app/home_stats.py`, cached by a background thread; omitted when the cache is empty).
  - JSON API for assistants (the user's chatbot): `/api/search?q=&limit=` (pages with their
    best passages) and `/api/page/<slug>?offset=&max_chars=` (a page section by section), described
    for tool use at `/openapi.json`; `/privacy` covers it. Keep the schema in `app/routes.py` in step.
    `/api/browse/<slug>` gives the structure (collections, units, reading order) and
    `/api/page/<slug>?outline=1` or `?section=N` a page's outline or one section (`app/assistant.py`).
    The same as MCP tools at `/mcp` (`app/mcp.py`: stateless Streamable HTTP, JSON responses, no auth;
    search and fetch in the shape ChatGPT plugins expect); its `INSTRUCTIONS` are the assistant's guidance.
    `/api/*` and `/mcp` are limited to 120 requests a minute per client (`app/ratelimit.py`).
    Tests: `tools/test_mcp.py`.
  - Review status (`app/review_status.py`, built at startup): per page, the kinds of review it has had (strongest
    first: verified, source-checked, second-opinion, citations, editorial), when, whether the text changed since
    the latest ledger row (its `review_sha256` against the file's review hash when both exist, else its
    `content_sha256` against the file; null without a hash), the revision count and first
    commit date (`app/content/.revisions.json`, gitignored, written by `app/lastmod.py` with the dates; renames
    followed), and a one-line `summary`. Served as `review` in `/api/page` (full and `?outline=1`), in the MCP
    `fetch` and `page_outline` results, and as one line under each article. Missing files give null fields,
    never a failed startup. The review hash (`review_sha256` there) is the SHA-256 of the file (CRLF as LF) without
    the frontmatter lines `topic`, `parent`, `course` and `order` (none for a malformed or empty block, a line break
    other than `\n` in it, or duplicate keys), so
    moving a page in the tree is not a change; the source hash (`content_sha256`, the whole file) keeps its meaning
    everywhere else (suppression, store, warehouse identity). Tests: `tools/test_review_status.py`.
  - Crawlers and agents (`app/crawlers.py`): `/robots.txt` (all welcome; search, API and bulk files
    disallowed), `/sitemap.xml` (every public page and indexable work, `<lastmod>` from git dates that
    `app/lastmod.py` writes to the gitignored `app/content/.lastmod.json` in CI and deploy; no file, no
    dates), `/llms.txt`. Text is CC BY 4.0 (footer, llms.txt). Bulk export: `tools/storage/export_dump.py`
    (pages as JSONL, bibliography as BibLaTeX and CSL-JSON, manifest, README) into `tools/storage/out/`;
    `--upload` sends it to the `datasets` blob container, only with the user's approval; then set
    `BULK_DOWNLOAD_URL` in `app/crawlers.py`. Tests: `tools/test_crawlers.py`.
  - Responses (`app/responses.py`): gzip for text, security headers with a Content-Security-Policy (a new
    external host for scripts, styles, fonts, images or frames must be added there), `?v=<hash>` on
    `url_for('static', ...)` URLs so they cache for a year, and 404/500 pages (`templates/error.html`).
    CDN files in `base.html` are pinned by version and `integrity` hash; update both together.
    `www.omnipedia.tech` (an App Service custom domain with a managed certificate; DNS in Azure DNS) is
    redirected to `omnipedia.tech` before any route runs: 301 for GET/HEAD, 308 otherwise.
    Tests: `tools/test_responses.py`.
  - Serving state (`app/site.py`, content store step 1): everything derived from content (pages, search, searcher,
    bibliography, guide, review status, counts) is one immutable `Site`, built by `routes.build_site()` and swapped in
    with `activate()`. Handlers call `site()`, which returns the generation the request captured at its start;
    responses carry `X-Content-Generation` and `/api/version` reports it. Artifacts derived on first use go through
    `Site.memo`. `routes.wiki` and the other old names still resolve to the current generation (tools and tests).
    Tests: `tools/test_site.py`.
  - Manifest and identities (`app/manifest.py`, step 3a): the manifest of the working tree (pages with uid and source
    hash, routes, digests of the ledger, bibliography files and wiki static files), its content state, and the build
    identity (all of `app/` but content and static, `requirements.txt`, the dense model). `/api/version` reports
    both with the generation. `app/content/COMPATIBILITY` is raised by hand when content needs newer code (a new
    shortcode or frontmatter field); `SUPPORTED_COMPATIBILITY` in `app/manifest.py` must keep up. Tests:
    `tools/test_manifest.py`.
  - Builder (`app/builder.py`, step 3b): `python app/builder.py OUT [--cache PREV]` builds one generation in its own
    low-priority process (imports never the site) into a directory OUT: render, search and bibliography-parse caches
    and `generation.json` (manifest, identities, timings, peak memory). A watchdog ends it past 850 MB resident or the
    time limit (exit 70/71, `OUT.failed.json`); content above `SUPPORTED_COMPATIBILITY` exits 72; a working tree that
    changes mid-run exits 73; a tree that breaks the tree rules exits 74 (recorded in `OUT.failed.json` like 70/71, not
    retried for the same content and code). OUT is replaced only by a complete build; `--cache PREV` lends pages only from the same
    build identity. `routes.build_site(generation=OUT)` loads it without rendering, ignores one built by other code,
    and with `strict=True` raises `GenerationRefused` rather than build in the worker. Tests: `tools/test_builder.py`.
  - Startup (`app/startup.py`, step 3c): the deploy job runs the builder last (after the dense model, which the build
    identity hashes) into `app/content/.generation` (gitignored) and ships it; a failed build fails the deploy. Startup
    loads it with `strict=True`. Refused on App Service (`WEBSITE_SITE_NAME`), the site answers 503 (except
    `/api/version`, which reports the startup status, static files and the warm-up probe) while the builder runs in a
    background process (one at a time across processes, by flock) into the local temporary directory, then activates
    its output; a resource failure (or a kernel kill) for the same content and code is not retried. Locally, a refused
    generation means an in-process build, as before. `OMNIPEDIA_GENERATION`/`OMNIPEDIA_REBUILT` point startup elsewhere (Dropbox locks a new directory, so the builder's final rename can
    fail inside this repo on Windows: build outside it). Code must not use `site()` at import (it is None while
    unavailable). Tests: `tools/test_startup.py`.
  - Suppression (`app/suppression.py`, step 3d): a redaction suppresses an exact text by its source hash, listed in
    `app/content/suppressed.json` (`{"format": 1, "version": N, "hashes": [...]}`, hashes only; no file, nothing
    suppressed; unreadable fails closed). A mechanical rewrite records each page's previous source hash in
    `app/content/hash-predecessors.json` (`tools/migrate_tree.py`); a redaction of a predecessor holds on the site, in the
    publisher and in the warehouse. Each generation records provenance (a page's own hash and those of every page
    whose title it shows: links, backlinks, topic ancestors, members; `provenance.json`). A redacted page answers 410,
    pages whose provenance includes it 503,
    and while any is affected everything assembled from many pages (search, bibliography, listings, home, sitemap,
    llms.txt, /mcp) answers 503 too and instant search is off; a fix commit that removes the text ends it. Content
    responses carry `Cache-Control: no-cache` and a weak ETag of body, generation and suppression version; the search
    index caches only privately. `/api/version` reports the suppression version. Since step 4 the authoritative
    record is the blob `visibility/suppressed.json` in `store` (only grows; conditional writes as a union) and the git
    file mirrors it; the publisher publishes the union. To redact: `python tools/redact.py <slug or hash> --reason ...`
    (records in the blob directly with `STORE_SAS_URL` in .env, else via the `redact` workflow; writes the mirror for
    the fix commit; reasons only in the gitignored `tools/storage/out/redactions.tsv`; waits until applied). The
    warehouse refuses redacted pages' text (step 4 part 2c). Tests: `tools/test_suppression.py`.
  - Blob provider (step 4, `app/blob_provider.py`, `app/reconcile.py`, `app/tree.py`): git stays the authority. The
    publishing job (`.github/workflows/publish.yml`, no build, on each push to main and hourly) runs
    `tools/storage/publish.py`: content files as `objects/<sha256>`, `manifests/<content state>.json`, and last the
    pointer `current.json` (compare-and-swap, ordered by git ancestry) in the private container `store`, written with
    the `STORE_SAS_URL` secret (skipped while it is absent). On App Service with a managed identity (Storage Blob Data
    Reader on `store`), each worker polls the pointer every 30 s, materializes a new content state into the temporary
    directory, builds it with `builder.py --root` under the same lock and failure rules as startup, and activates it;
    `/api/version` reports `store`. `STORE=off` disables it; `STORE_DIR` uses a local directory (tests, trials).
    A publication whose compatibility this code does not support reaches neither the warehouse nor the builder, and the
    warehouse loader refuses a snapshot above `SUPPORTED_COMPATIBILITY` (the snapshot records it). The publisher refuses a new
    commit while any page's current text is redacted (`unfixed_redactions` in `publish.py`). Reconciliation never goes
    backwards: a pointer behind the deployed commit (first-parent depth, `app/content/.commit-depth` from the deploy) or the active suppression version waits (`behind`). Manifests are `manifests/<sha256>.json`, verified
    by the pointer's `manifest_sha256`. Content-only changes no longer deploy (`SKIP_PUBLISHED_CONTENT` in
    `tools/deploy_needed.py`, on since the publishing test of 2026-12-17): the store serves them in about 25 minutes. A tree with a published
    `manifest.json` builds from it (checked file by file). The blob suppression record is read at startup before the
    first activation and then every 30 s on its own thread; `site.activate` keeps a suppression floor (every record
    read or served, by hashes, not only versions), so no activation from any path serves under less, and a newer
    record applies to the active generation at once (no rebuild); a generation that cannot re-apply serves only fixed
    pages. An unreadable record stops reconciliation. Staleness: `.github/workflows/staleness.yml` (hourly,
    `tools/storage/staleness.py`) opens one issue per category ("Content store: publication|site|redaction|SAS|store", and "Deploy: behind main" when
    a deploy due for main's tip has not happened 90 minutes after the commit that made it due)
    unless one is open: publication over an hour behind main, the site over an hour behind the store or its threads
    stopped, a redaction not applied, or the SAS expiring within 30 days (it was made 2026-12-16 for one year). Tests: `tools/test_blob_provider.py`,
    `tools/test_reconcile.py` (an edit published to a local store served without a deploy).
  - Search: `app/search.py` builds a fielded positional index from the wiki at startup and ranks
    with BM25F (stemmer in `app/porter.py`, query language and parser in `app/query.py`).
    `/search` serves results; `/search-index.json` exports precomputed weights for the instant
    results in `app/static/js/search-core.js`, which must rank like the server (parity test).
    Nothing needs rebuilding when articles change. Tuning queries: `tools/search/queries.tsv`.
    The full results (`/search`, `/api/search`) are hybrid (`app/hybrid.py`): reciprocal rank fusion of BM25F
    and a dense ranking by the pinned MiniLM encoder, run with onnxruntime (`app/dense.py`; passage vectors
    and model files built at deploy by `tools/search/dense_build.py` into the gitignored `app/content/.dense/`).
    The builder writes each generation's own `vectors.npz` (`dense.build_vectors`), reusing every vector whose
    passage text (by hash, the `keys` array) the deploy or a previous generation of the same build identity holds and
    encoding the rest within its own time and memory budget (past it: BM25F for that generation, never a failed
    build), so content published through the store keeps hybrid search. Passages are cut by `app/passages.py` with
    `app/chunker.py` (the warehouse's chunker; `tools/db/chunker.py` loads it), shared with the evaluation.
    Free-text queries only; operators, no BM25F match, `SEARCH_HYBRID=0` or missing files give BM25F alone.
    Instant results stay BM25F. Tests: `tools/search/test_hybrid.py`.
  - Bibliography: `app/bibliography.py` parses every References entry at startup (after search, so
    work pages never enter the search index), groups entries into works, and serves `/bibliography`,
    `/bibliography/<id>`, `/bibliography.bib` (BibLaTeX), `/api/bibliography` and `/api/work/<id>`.
    It adds a link after each References entry at render time; no Markdown changes. Published ids are
    kept in `app/content/bibliography/ids.lock.json` (refresh with `python tools/bibliography/update_lock.py`
    after adding references); reviewed corrections go in `overrides.json` there. A published id whose work the site
    stops citing gets an alias when another work carries its claim, else a `removed` record (reason, date): its pages answer 410. Plan: `docs/design/bibliography.md`.
    The deploy also writes a cache of parsed entries (`.bib-parse-cache.json.gz`, with the render cache), used at
    startup while `bibliography.py` is unchanged; it only saves time.
    Tests: `tools/bibliography/test_bibliography.py` (in CI). `tools/analysis/refs.py` is a report over it.
- `tools/` — local-only development tooling, never deployed.
  - `tools/db/` — the Azure SQL database (Basic tier, T-SQL) and blob storage, reached through
    `APPSETTING_SQL_CONNECTION_STRING` and `APPSETTING_STORAGE_SAS_URL` from `.env` (never print them).
    `inventory.py` (read-only), `backup.py` (every table to the private `backups` container, verified),
    `restore.py` (recovery: rows into a database prepared by `migrate.py`; or `--into X`: copies in schemas
    `X_<schema>` beside the live ones; both verified value by value), `migrate.py` (numbered T-SQL files in
    `migrations/`, recorded in `meta.schema_migrations`). Back up before any migration that drops data.
    `test_backup.py` runs a backup and both restores on local throwaway databases (unit tests only in CI).
    Markdown in git stays the source of truth; schema draft in `docs/design/warehouse-schema.md`.
    `load.py` reconciles `content.*` from the pages at a commit (parsed by `app/wiki.py`, history from
    `git log --follow`, counting a merge whose text of a page matches no parent, so merging main into a
    branch is fine; retiring over 5% of pages needs `--allow-mass-retire`). The load is split: PARSE
    (`load.py`, needs git) and APPLY (`app/warehouse_load.py`, deployed). The deploy job writes the parse
    with `load.py --snapshot` to `app/content/.warehouse-snapshot.json.gz` (gitignored, keyed by commit),
    and on App Service one worker applies it in a background thread at startup, once per commit
    (`sp_getapplock`; skipped if the commit already loaded, if `meta.schema_migrations` is behind the
    repo's latest migration, or after 3 failures; each outcome one log line). `/api/version` reports this process's load as
    `warehouse` (`warehouse_load.status`): `{"configured": false}` where it does not load (locally), else `path`
    (`startup` or `store`), `handoff` (why reconciliation's last hand-off started no load: `reason` one of record
    unknown, older than handed, already done, no snapshot, load running, backing off, published unusable, error;
    `snapshot`; `since`; `error` class), `last` (`status`, `detail`, `commit`, `key`, `at`, `fallback`), `running` and
    `retry`. A published snapshot that ends unreadable or incompatible (final for its key) falls back to the deployed
    one when that is newer than every successful load in the process (`fallback`: `{from, status}`); details are our own
    messages rebuilt from their numbers or an exception's class with a fixed phrase, never connection details. The
    staleness check reports a warehouse that has not loaded the published commit an hour after publication (site). Since store step 4 the publishing job
    also writes each publication's snapshot to the store (`warehouse_sha256` in the pointer), which reconciliation
    hands to the same load (`apply_published`): with a store, reconciliation chooses the newer by commit depth of the
    published and the shipped snapshot (the startup thread is deferred), only while the blob record is known. A load
    is keyed by commit and parser version plus the suppression version (` s<N>`), and refuses the text of redacted
    pages: left out of snapshots, page row blanked, and its derived rows (and works nothing else cites) scrubbed by
    `SCRUB` even after a fix commit removed the page; `load.py` uses the git mirror, united with the blob record when
    STORE_SAS_URL or STORE_DIR is set, or `--suppressed FILE`. Pages, revisions and ledger rows carry the review hash
    beside the source hash (0009); `review.page_review_status` and the reviewed-revision match compare review hashes
    when both sides have one, else source hashes; triggers clear a review hash that an older loader leaves stale, and
    the loader needs schema 0009 whatever the commit (`WL.MIN_SCHEMA`). Once 0010 is applied, each load records its
    commit's first-parent depth on main (`meta.[load].commit_depth`; the snapshot header, else the pointer's or the
    deploy's `.commit-depth`), and a load of an older commit than the latest successful load's is refused under the load
    lock (`older than loaded`, or `not comparable` for the same depth with another commit or an unknown depth; final, no
    row written); a rollback is `load.py --allow-rollback`, and `--backfill-depth` fills earlier loads' depths. Below
    0010 nothing is checked (0010 is in `WL.OPTIONAL_SCHEMA`: a snapshot never waits for it). Migrations are never applied
    automatically: run `migrate.py` by hand, then the next deploy (or `load.py`) loads. Locally `load.py`
    still parses and applies in one command; `--from-snapshot FILE` applies a snapshot. Every page has a uid in
    `app/content/pages.lock.json`: after adding pages run `python tools/db/update_page_lock.py` (CI checks
    it); rename a page by adding the old slug to `SLUG_ALIASES` and rerunning it; retire a removed page with
    `--retire SLUG`. `DB_URL` (env) points every tool at another database and skips `.env`;
    `common.local_url('name')` builds one for local SQL Server Express. `test_load.py` runs the loader's
    acceptance tests on a throwaway local database (skipped without one, as in CI); `test_snapshot.py`
    tests the snapshot and the startup load without a database (in CI). Never test against Azure.
  - `tools/vault/` — scripts that maintain the Obsidian vault. Vault locations live in
    `tools/vault/vault_paths.py`; update it if the vault is reorganized.
  - `tools/analysis/` — content analysis over all pages (corpus model, inventory, link graph,
    references, lint): `.venv/Scripts/python.exe -m tools.analysis all`, reports in the gitignored
    `tools/analysis/out/`. See its README. Lint's `control-characters` and `split-inline-math` checks also run
    first in CI (`tools/analysis/check_text.py`), where either finding fails the build. Review passes are recorded in `docs/review-ledger.tsv`
    (`-m tools.analysis ledger add ...`). Every pass name must first be defined in the pass registry
    `docs/review-passes.tsv` (pass, kind, checks, since, source; one kind per pass, the strongest the evidence
    supports, `editorial` with "scope not recorded" when unknown; a `pass@reviewer` row overrides a pass for one
    reviewer's rows); `ledger add` refuses an undefined pass and writes both hashes (`content_sha256`,
    `review_sha256`); `python -m tools.analysis.rehash_ledger` backfills `review_sha256` from git history. Lint's `opening-length` warns when a page's first
    body paragraph passes 150 words (math spans count as one); a warning, not a CI failure (owner, 2026-12-23: a guide,
    not a hard limit; a condition is never cut to fit).
  - `tools/sources/` — the external data the experiment scripts fetch: `sources.tsv` (URL, scripts, licence, what
    was last seen) and `monitor.py`, run weekly by `.github/workflows/sources.yml` (HEAD requests only; one issue per
    host, "Sources: <host>"). After a reviewed change, `monitor.py --update` and commit the list; add a new source's
    URL to it. `copies.py` keeps private copies of the sources classed copy OK or private only (owner, decision 3,
    2026-12-29) in the private container `sources` (`objects/<sha256>`, never overwritten, read back after upload;
    record `copies.tsv`, committed); after a reviewed change, run it again and commit the record. Tests:
    `tools/sources/test_monitor.py`, `test_copies.py`.
  - `tools/vllm/` — a vLLM server in WSL (Ubuntu, `~/venvs/vllm`) for generation-only experiments, with pinned
    models (`models.json`); `run.py` starts it from Windows under the shared GPU lock. Clients use `127.0.0.1`,
    not `localhost`. Experiments needing probabilities or exact timing keep transformers. See its README.
- `docs/` — plans and records; index in `docs/README.md`. `docs/plan.md` is the one plan (direction,
  publication rules, order of work, open decisions); keep its statuses current in the PR that ships an item.
  Designs in `docs/design/`, guides in `docs/guides/`, dated records in
  `docs/reviews/`. Counts go in the generated `docs/facts.md` (`python tools/facts.py`), never copied into plans.
- Three local Obsidian vaults (gitignored, in Dropbox; split from the old `wiki-vault/` on 2026-12-20). Nothing in
  them is published directly, and the owner reorganizes them freely. Outside reviewers and other model CLIs never
  read any of them.
  - `vault-library/` — preparation notes for the library, one folder per collection or source (`information-retrieval/`
    with `IR Draft Examples/` and `IR Topic Outlines/`, `evolutionary-computation/`, `applied-stats/`,
    `abstract-algebra/`, `data-science/`, `anthropic/`, `transcriptions/`, `citations/`, the compendiums,
    `mo-dese-math/`, `about/` and others). Agents writing content read it. Never search recursively from its root.
  - `vault-academics/` — the owner's schoolwork and records, where they prepare their coursework. Readable as context
    about the owner (owner, 2026-12-21); never a source for library content, and nothing is written into it without
    the owner knowing.
  - `vault-claude/` — Claude's own notes (`dreams.md` and whatever proves useful), curated with the owner. A vault so
    the owner can read and navigate them in Obsidian: write them with `[[links]]` for a human reader.
- `requirements.txt` is production only (pinned). `requirements-dev.txt` adds local tooling deps.

## History

Moved from `mdb42/omniverse-web` (private, archived) to `mdb42/omnipedia` on 2026-12-25. The history was copied with
`git filter-repo` (an old password and credentials, the owner's email and personal paths removed; every commit kept), so
commit ids changed: `tools/storage/commit-map.tsv` maps old to new (read by `tools/storage/commitmap.py` for the store
pointer), and migration 0011 remapped the warehouse's recorded ids.

The tag `archive/sql-wiki` marks the last state with the Azure SQL-backed `/wiki`
(models, API, seed/migration scripts). Its articles were exported to
`vault-library/Omnipedia DB Export/`.
