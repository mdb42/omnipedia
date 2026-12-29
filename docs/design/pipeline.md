# The pipeline redesign

Draft 2, 2026-12-29: changes 1-4 shipped (#16-#20, merged 2026-12-29); the owner's decisions recorded (below); the
fixes from Claude Opus 5.6's review of draft 1 (2026-12-29) added, fix 1 shipped with this draft (#21), fix 3 (#22) and fix 2 after it. The third item in the owner's order of work (2026-12-25: go public, apply the style guide, then
redesign the pipeline). Covers the GitHub Actions workflows (`.github/workflows/`), the deploy decision
(`tools/deploy_needed.py`), and one new pipeline component, source monitoring, which the owner held for this design
(2026-12-27).

## Motive and measure

**Motive:** less waiting between a finished change and the live site, and fewer deploys that can fail. Cost no longer
drives it: standard runners are free for public repositories, and the repository has been public since 2026-12-26.

**Measures**, each read from the Actions API (`gh api repos/mdb42/omnipedia/actions/runs`, with per-job and per-step
times) after the next five merges and again 30 days after the last change here ships:

| Measure | Baseline (2026-12-25 to 12-28) | Target |
|---|---|---|
| Pull request build, wall clock | 20-32 min (median about 25, seven runs) | at most 12 |
| Documentation-only change, PR build plus main build | 25-32 + 29 min | under 5 in all |
| Merge to live, for a content part (pages, scripts, figures) | about 35-45 min when it deploys, plus any failed deploy and its rerun | about 25, the store's path, with no deploy |
| Merges that redeploy the app | 11 of the 14 since the move | code, requirements and workflow changes only |
| Deploys that failed on the Azure side | 3 of 11 (#7, #9, #14), one with an outage of over half an hour | none left unrecovered: each failure retried once, then reported |

A design meets its motive only if these numbers move on real work (a style-guide part touching pages, scripts,
figures, the ledger and the bibliography lock), not only on a test edit. The content store passed its publishing test
and still left most content parts deploying, because each part also changed experiment scripts and figures. That
miss is why this design measures real work.

## Where the time goes

The merge of #15 (the Data Science collection page: nine files, all content and documentation), 2026-12-28:

| Run | Wall clock | Largest steps |
|---|---:|---|
| Build job (on main) | 20.4 min | blob provider tests 4.5 min, warehouse snapshot 3.7, search tests 3.5, builder tests 2.3, render cache tests 1.7 |
| Deploy job | 14.7 min | the deploy to Azure 9.6 min, the snapshot, dense index and generation 4.9 |
| Publish job | 10.2 min | `publish.py` 9.9 min, almost all of it the warehouse snapshot's parse of git history |

Not in this table, and to be measured before change 5 gets its target: the site's own build of a published state on
App Service (about 12 minutes in the publishing test, `content-store.md`: publication 10 plus build 12, live 23 after
the merge), so the 25-minute target for content is what the store already achieved, and publishing time, which varies
(about 4.6 min for #20 and 6.9 for #16 on 2026-12-29, not 10). After a deploy, the wait until the probe passes is also
real time: for #20, 7.1 minutes after the Azure step, about 1.5 of them with the site answering nothing.

The build job runs every step in one sequence on one runner. The main build repeats the PR build's tests on a tree
that is usually identical. The deploy ran although nothing in #15 needed it. Its own check found the site building
the very content it was deciding about, and counted that as "the store is not live" (below, change 1).

Why the 14 merges since the move deployed or did not (`tools/deploy_needed.py` output, replayed against the new rule):

| Reason | Merges | Under change 1 | Under change 2 |
|---|---|---|---|
| Experiment scripts or their data under `tools/experiments/` | #4, #10, #12 | skip | skip |
| The site was building the published content when checked | #15 | skip | skip |
| The site did not answer `/api/version` at the check | #5 | skip (its changes need no deploy) | skip |
| Figures and `blob-manifest.json` | #9, #13, #14 | deploy | skip |
| Code (`app/routes.py`) | #7 | deploy | deploy |
| The workflow file | #11 | deploy | deploy |
| Documentation or published content only (correctly skipped) | #2, #6 | skip | skip |
| Merged seconds before #4, shipped in its deploy | #3 | skip | skip |
| The first deploy after the move | #1 | deploy | deploy |

## Changes, in order

Cheapest and safest first. Each ships as its own pull request. Changes 1-4 merged within about a minute of each other,
so their effects are measured together, not one by one.

### 1. Deploy rules (`tools/deploy_needed.py`)

Shipped in #16.

- **Local tooling never deploys.** `tools/` is removed before the deploy, and the deploy job runs only
  `tools/db/` (the warehouse snapshot) and `tools/search/` (the dense index and the query files the snapshot reads). A
  change anywhere else in `tools/`, or to `requirements-dev.txt`, changes nothing the site runs.
- **A site building a published state counts as reconciling with the store.** Publishing takes about 10 minutes
  and the build job about 20, so when the deploy check runs, the site is often still building the commit being
  decided (status `building`). The rule accepted only `current`, so the content of #15 deployed twice over: through
  the store and through a deploy. `building` now counts as live too. A build that then fails is the same case as a
  `current` site whose next build fails, and the staleness check reports it within the hour.

Saves about 15 minutes of deploy, and one chance of an Azure-side failure, on half the recent merges. Risk: a change
in `tools/` outside `db/` and `search/` that the deploy job starts to use later. The job's own step list is the
contract, and the test names both folders.

### 2. Figures through the store

Shipped in #19: the publisher adds the committed hashes of the wiki static files (`app/content/.asset-hashes.json`), and
a build of a published tree serves a file from blob while the published manifest holds that hash
(`static_media.use_tree`).

A figure is served from blob storage while `app/static/wiki/blob-manifest.json` holds its current hash, and it is
already uploaded before its pull request (`tools/storage/sync_static.py`). The deploy carries one small JSON file
and the SVGs, which are only the fallback copies. If the manifest is published with the content state and
`app/static_media.py` reads it from the active generation, a figure-only change no longer needs a deploy. The
content state already includes a digest of the wiki static files, so a figure change already makes a new state; the
change is to carry the manifest itself, and to fall back to blob for a new figure the deployed `/static` lacks.

Answered in the build: nothing in the publish path checks that a manifest entry's blob exists. The manifest is
written only by `sync_static.py`, after it uploads each file and checks it, so an entry implies the upload; a
hand-edited manifest is the gap. `COMPATIBILITY` was not raised: older code ignores the extra published file and
serves figures by its deployed hashes, which only delays a figure, never breaks a page. The review's fix 2 (below)
changes where the blobs live; the gap is closed there, by checking each new path before the manifest names it.

### 3. Continuous integration

Shipped in #17 (the fast first job and four parallel test groups; the PR build took 9.8-11.5 min on the first runs).
The documentation fast path compared a push with the commit before it, which the review found unsafe (fix 1, below).

- **One fast job first** (about 1 minute): the text and tree check, the personal-paths check, and a changed-files
  check. A documentation-only change (the same rule as the deploy: `docs/` except the ledger and registry, and
  Markdown at the root) ends there. None of the skipped tests reads those files.
- **The tests in parallel jobs** of about equal length: the store (builder, startup, suppression, blob provider,
  reconciliation, manifest, site), the app (caches, dense index, smoke, responses, outline, crawlers, MCP, search,
  review status, tree), and the warehouse and bibliography (snapshot, page lock, load, backup, bibliography, static
  media). Each job installs from the pip cache. Expected wall clock: about 10 minutes, the longest job, instead of
  the sum. Which tests need the render cache or the dense index is checked when the jobs are split, not assumed.
- **Main reuses the PR's result when the trees match.** A PR build tests the merge of the PR into main. If main has
  not moved before the merge, the merge commit's tree is the same tree. The PR build's last step records the tree
  hash (a tiny artifact named `tested-<tree>`, kept 7 days), and the main build looks it up by name. If it
  exists, main skips the tests and goes to the deploy decision; otherwise main runs everything, as now. Not yet
  (decision 1).

### 4. Deploy safety

Shipped in #18 and #20 (a request timing out during the restart is one failed probe, not the end of the step).

- **Retry once, then probe.** Both kinds of Azure-side failure seen so far (Oryx creating the virtual environment,
  OneDeploy failing to read the runtime) succeeded on a plain rerun, which needed the owner's approval each time. The
  deploy step retries once after a minute. Then a probe waits up to 15 minutes (30 tries, 30 s apart) for `/api/version` to report the
  deployed commit and for `/` and one page to answer 200, and fails loudly if they do not.
- **Neither for now (decision 2):** build the package in CI (with `SCM_DO_BUILD_DURING_DEPLOYMENT=false`)
  so Oryx never builds into the live `wwwroot`, or deploy to a staging slot and swap (needs plan S1, which costs
  money). A failure partway through today's Oryx build leaves no site at all, not the old one (2026-12-27). Building
  in CI changes how App Service starts the app, so it needs a trial on a disposable app first, given the one-worker
  memory limit. Revisit if a deploy fails twice in a row or leaves the site down; then try the CI build on a
  disposable app before paying for a slot.

**Measured (2026-12-29, the deploy of #30).** The deploy step returned at 15:31; the old commit kept answering for
about 4 minutes (probes 1-7), then nothing answered for one to two minutes (probe 8: no response) while the app
restarted, and the new commit answered at 15:37. So most of a deploy's probe time is App Service's own swap and cold
start, and each code deploy leaves the site unanswering for a minute or two. Only a slot swap (decision 2) would close
that gap; it is a datum for that decision, not a failure.

### 5. Publishing

- **The snapshot is on the critical path.** `publish.py` builds the warehouse snapshot (about 9 of its 10 minutes)
  before it moves the pointer, so every content change reaches the site 9 minutes later than it could. Two options,
  to be measured first: cache the per-page history between runs, so only changed pages are parsed again; or move the
  pointer first and publish the snapshot after, as a second pointer write. The second changes the store's protocol
  (`warehouse_sha256` in the pointer) and needs its own review.
- **Two merges a few seconds apart** ran two full publishes (2026-12-26). Cancelling the older run is safe only if a
  run cut short leaves nothing a later run trips over (orphan objects are harmless; a manifest the pointer never
  names is never read). Check that, then set `cancel-in-progress: true`.
- **A documentation-only merge still runs a full publish**: `publish.py` reuses the snapshot only when the pointer
  names the same commit, so every new commit parses again. The "under 5 min in all" measure above leaves this out.
- Before choosing between the two options, measure the publish (it varies) and the site's build, and give this change
  its own target.

**Measured (2026-12-29).** The Publish step took 5.5-9 minutes on the pushes of the day (334-528 s); the snapshot was
237 s of one of them in CI and 155 s locally, and the page dates 0.5 s. A profile of the snapshot: about two thirds
waiting on one `git log --follow` per page (970), one third rendering every page. One run (c67c48f9) failed on a single
dropped connection to the store (a HEAD of one object), with no retry.

**Part 1, shipped: the snapshot reuses earlier work, and reads retry.**
- `tools/db/load.py --cache DIR` keeps the page histories and a render cache between runs; the publishing job restores
  and saves the directory with `actions/cache` (`publish.py --cache`). A page's history at a commit equals its history
  at a cached commit P when P is an ancestor and no commit in P..commit lists its path (with `file_history`'s own
  `--diff-merges=combined`), so only touched pages are read again; a cache of another parser version, or from a commit
  that is not an ancestor, is not used. The render cache is the site's own (`app/render_cache.py`).
- Verified on the real history: snapshots of HEAD built from caches at f437470d (3 pages read again), d2690798 (530
  read again, 3 renames between) and HEAD itself are identical to one built without a cache, apart from the header's
  `built_at`. Locally 155 s without a cache, 52 s for a typical merge, 32 s with the cache at HEAD. Tests:
  `tools/db/test_snapshot.py` (HistoryCache: merges that combine and that take one side, a rename, a cache not an
  ancestor, another parser version).
- `HttpStore` retries a read (GET, HEAD) whose connection fails, twice, after 2 and 5 seconds; never a write, since a
  conditional PUT whose answer was lost would return as a conflict.

In CI (2026-12-29): the first run after the merge had no cache (parse 337 s, Publish step 363 s); the next, from its
cache, read every page history from the cache (parse 38.5 s, Publish step 136 s).

**Part 2, shipped: a newer publish run cancels an older one** (`cancel-in-progress: true` in `publish.yml`). Checked
first: every run publishes the tip of main; everything `BP.publish` writes before the pointer is named by its hash
(objects, the warehouse snapshot, the manifest), so a run cut short leaves only blobs nothing reads; the pointer is one
conditional write, last, so it happened or it did not. A cancelled run saves no cache, and the next restores the one
before (time only); the hourly run makes up a lost run.

**Part 3, shipped: the site's own build, measured where it runs.** `/api/version` reports the last build
reconciliation activated as `store.last_build`: its detail ("rebuilt in N s", or loaded from another worker's build)
and the builder's stage timings, peak memory and pages lent by the previous generation (`generation.json`). The next
content change measures it.

**The pointer-first option: parked.** It would move the pointer before the snapshot and add the snapshot in a second
conditional write (only while the pointer still names the same commit, after the redaction recheck again), with the
warehouse hand-off waiting on a pointer without one. It saved most when the snapshot took 4-6 minutes; with part 1 the
snapshot of a typical merge takes about 40 seconds, so it would now save under a minute of the store's latency, for a
protocol change. Reconsider if the measurements show the snapshot again a large share of a content change's wait.

Still open: the measurement of the site's build (after the next content change).

Noted while measuring: the first publish in CI (a cold cache, git 2.56) counted 7131 revisions where local snapshots of the same content (git 2.49, with and without the
cache) count 7136. No content changed between the commits compared, so it is a difference in how the two git versions
follow renames, older than the cache; the history cache keys on the parser version, not the git version, so a cache
carries whichever count built it. To look into before revision counts are relied on.

### 6. Source monitoring (a new component)

The experiment scripts fetch public data: 48 scripts name a URL; 29 fetch from real hosts (CDC 27 references, Hugging
Face 11, raw GitHub 8, Census, USGS, BLS and others). Three ways a source can change, and how each surfaces today:
the URL breaks (loud, but only on a run without a local cache); the bytes change while the parsed table does not
(silent, and wording about the file goes stale); the table changes (caught by the scripts' asserts of the published
numbers, which 264 of 277 page scripts have). The weekly deaths export (CDC `3yf8-kanr`, 410 since 2026-12-22) was
found only because a fresh worktree had no cache. The owner's inputs (2026-12-27):

- **Stored copies** of the files that published numbers depend on, keyed by SHA-256, in a private blob container,
  with the shared loaders falling back to them when the source refuses. A page's numbers then stay reproducible after
  the source moves.
- **A committed source list** (`tools/sources/sources.tsv`: URL, scripts, last status, byte hash for small files,
  checked date) and a weekly scheduled job that fetches each with a HEAD or a small range request, reads the
  `Deprecation` and `Sunset` headers, and opens one issue per host on a change ("Sources: <host>"), as the staleness
  check does. It downloads no large dumps and is never part of a build or deploy.
- **Byte and shape checks in the shared loaders** (`distdata`, `dsdata`, `statdata`, `ratedata`, `survdata`): the
  byte hash beside today's table hash, so case 2 is seen, not only case 3.

From the review: check each source's licence before storing a copy, and store only files that published numbers
depend on. A HEAD request gives no byte hash, so the list records ETag, Last-Modified and Content-Length, and hashes
only files actually fetched. Private copies make results reproducible for the owner, not for readers; pages claim no
more than that.

As a pipeline component it reuses what exists: the store's blob access for the copies, the staleness job's issue
pattern for alerts.

**Part 1, shipped: the inventory, the source list and the monitor.**
- The inventory (`docs/reviews/2026-12-29-source-inventory.md`): 68 sources, 3.05 GB of known size, six files 2.47 GB
  of it; by licence 60 copy OK (2.97 GB), 4 private copy only (25 MB), 4 to check before copying (59 MB), none
  refused; model weights (27.9 GB) apart. It is the input to decision 3, which waits on the owner.
- `tools/sources/sources.tsv`: 77 rows (multi-file sources split into their files), each with its scripts, licence,
  classification and what was recorded (status, ETag, Last-Modified, length, date). Four are not checkable (two query
  APIs, a paged rows API, 1,636 HELM objects pinned by generation elsewhere); two sources that answer each request
  with a new tag or date compare their status only, and the five on GitHub Pages their status and length (its ETag and
  Last-Modified differ between edge servers, as a trial run from CI showed).
- `tools/sources/monitor.py` and `.github/workflows/sources.yml` (Mondays): one HEAD per source (a one-byte GET where
  HEAD is refused), retried once on a dropped connection, a 429 or a 5xx (which are never recorded); a Deprecation or
  Sunset header is always reported; one issue per host ("Sources: <host>") unless one is open. 73 sources take about
  20 seconds. `--update` records what was seen, after a change is reviewed. Tests: `tools/sources/test_monitor.py`
  (in CI's checks job).

**Part 2, shipped: byte checks in the shared loaders.** Most already pin the file's own bytes (`statdata`, `ratedata`'s
Census file, `dsdata`, `survdata`); the CDC weekly deaths export was pinned only by a five-column table, while
`dsdata.weekly_deaths_raw()` hands scripts all 30 columns. `distdata` now pins its bytes too: the raw reader refuses a
changed file, and the table, whose published numbers are pinned already, warns. The CDC WONDER queries stay pinned by
their canonical tables (a query response has no stable bytes).

**Part 3, shipped: the copies (decision 3 taken: the copy-OK and private-only sources; owner, 2026-12-29).**
`tools/sources/copies.py` copies every source the list classes `copy OK` or `copy OK, private only` into the private
container `sources` in the storage account the backups use: each file once, by its SHA-256 (`objects/<sha256>`, written
with no overwrite, read back and hashed after the upload), with the committed record `tools/sources/copies.tsv` (url,
hash, bytes, origin, date), also written to the container. A download whose length differs from the reviewed length is
refused; a source whose bytes change later gets a second row and the first copy stays. The CDC weekly export (new
bytes on every request) is copied from its local cache, which must hold the bytes `distdata` pins. Left out: the
USGS query (its extract is committed) and the three sources with no fixed file (CDC WONDER queries, the Wikipedia API,
the MT-Bench rows API), whose loaders pin parsed tables or commit the text. The four sources needing a licence check
and the model weights are not copied. First run (2026-12-29): 64 sources, 2,990,218,457 bytes, all read back by hash and matched against the listing. An anonymous request for a blob or the listing answers 404.
Tests: `tools/sources/test_copies.py` (a directory in place of the container; in CI's checks job).

### 7. Checks found in content work

- **Figures that drop values.** A histogram with a fixed range silently drops values outside it; one Data Science
  figure hid 357 (part 4). An audit of 47 histograms found 3 more drops that no caption states. A helper in
  `tools/figures/wikifig.py` that counts the values a histogram drops and refuses to draw unless the script declares
  that count turns this into a check at the point where the figure is made. CI cannot see it, because figures are
  built locally.

  **Shipped:** `wikifig` wraps `Axes.hist` (so `plt.hist` too) in every script that imports it, which is every figure
  script. A histogram whose bins leave out any finite value raises unless the call declares the exact count
  (`dropped=N`), and `save` raises unless the figure's caption on its page states that count, as digits or a word (the
  audit's lesson: a comment in the script is not a declaration the reader sees). The four known drops are declared: 49
  in asymptotics-of-the-mle (its caption already said so), and 7, 3 and 1 in one-way-anova, probability-distributions and
  welch-t-test, whose captions gained the sentences drafted on 2026-12-28. All 15 figure scripts with histograms and the
  one experiment script run clean, and their SVGs are byte-identical. Tests: `tools/figures/test_wikifig.py` (system
  Python, which has matplotlib).

### Fixes from the review of draft 1

Claude Opus 5.6 reviewed draft 1 against main at 5b5b0942 (2026-12-29; relayed by the owner). Each finding was
confirmed in the code before it was taken up. In order:

1. **A documentation push could deploy untested code.** The test decision compared a push with the commit before it;
   the deploy decision compares with the commit the live site runs. A code commit whose run was cancelled (as the runs
   of #16, #17 and #19 were, by the merges after them), followed by a documentation commit: the tests were skipped,
   and the deploy shipped the code. **Fixed with draft 2:** a push to main compares with the live commit for both
   decisions (`tools/ci_scope.py --live`, since replaced by `--push`, below; the site not answering, or a live commit that is not an ancestor, runs the
   tests), and the deploy job refuses to deploy after skipped tests. `tools/test_ci_scope.py` replays the sequence in
   a throwaway repository.
2. **Synced figures change the live page before review.** `sync_static.py` overwrites `wiki/<slug>/<name>` in place,
   before the pull request, with a year of `immutable` caching; the `?v=<hash>` query selects no version. So the live
   page can show a new figure beside the old text, even for a pull request never merged; a rollback gets the new bytes;
   and caches can hold new bytes under an old hash's URL. Older than this redesign, but change 2 leans on it.
   **Fixed:** a blob's path names its hash (`wiki/<slug>/<first 16 hex>/<name>`, `blob_name` in `app/static_media.py`),
   and the sync writes each blob once (`overwrite=False`), keeps an existing one only if it holds the same bytes, and
   checks every blob by a public GET before the manifest names it, which also closes the missing-blob gap of change 2.
   The manifest moved to format 2, its entries under a new key (`objects`), so code that knows only format 1 (the site
   until the deploy, a build of an older publication) reads it as empty and serves `/static`, never a wrong blob, and
   `COMPATIBILITY` needs no raise; format 1 manifests read as empty in the new code, and their figures deploy
   (`tools/deploy_needed.py`). The 773 existing files were copied to their new paths, and checked again with
   `--force`, before the pull request; the old paths are left in place for cached and older pages.
3. **A push can cancel a deploy partway through.** The workflow's concurrency group cancels in-progress runs of main
   too, deploy job included, and a failure partway through Oryx can leave no site. **Fixed:** only pull request runs
   cancel older ones (each run of main has its own group, keyed by run id); the deploy job has its own group
   (`production-deploy`) that queues and never cancels a started deploy, and GitHub replaces a waiting deploy with a
   newer waiting one; the newest-commit check stays, so an older deploy that starts skips itself. Every run of main
   now finishes its tests, which costs nothing on a public repository, and a newer commit's tests no longer wait
   for an older run.

### From the review of fix 2, and a follow-up on fix 1

Claude Opus 5.6 reviewed fix 2 (#23, at 2f3ecd3b) and found nothing blocking; #23 merged on its own. Its findings:

- **A. A newer deploy can be dropped by an older one.** GitHub keeps one waiting job per concurrency group and cancels
  the waiting one when another queues, which is not always the older commit: with X deploying, A and B merged close
  together and B's tests finishing first, A's deploy replaces B's waiting one, then skips itself as not the newest, and
  B never deploys. From reading, not reproduced. **Detected since:** the hourly staleness check runs the deploy
  decision for the tip of main against the live commit and opens "Deploy: behind main" when the first commit that made
  a deploy due is over 90 minutes old (`deploy_problems` in `tools/storage/staleness.py`); it also catches a failed or
  otherwise lost deploy. Until then, merges a few minutes apart. Prevention (the skipping job confirming the newer
  deploy is still alive) is not done.
- **B. An unsynced new figure is briefly missing** (older than these changes; low): pages publish before the deploy
  that brings the figure to `/static`. `test_static_media.py` reports unsynced figures but passes; failing the pull
  request would enforce "sync before the pull request". Later, with a figure change.
- **A kept blob's headers are not checked**, only its bytes: an SVG stored with the wrong `Content-Type` would pass and
  not render. Compare `Content-Type` in the same GET. Later, with a figure change.
- **C. Undoing fix 2 later**: new figures exist only at hashed paths, so a revert after figures have changed needs a sync
  by the old code first, or its manifest names blobs with older bytes. A revert soon after the merge is safe.
- **Fix 1's documentation fast path rarely fires on main.** The live commit moves only on a deploy, and content now
  reaches the site without one, so live..HEAD usually holds pages and every documentation push runs the full tests.
  **Changed:** a push to main tests when the push itself (`before..HEAD`) changes more than documentation, or the
  deploy decision for HEAD against the live commit says a deploy is due, or the site does not answer
  (`tools/ci_scope.py --push`); the guard stays. It gives up re-testing content whose own run on main was cancelled or
  failed, which publishing never waited for and the pull request tested. Tests: the four cases of the follow-up, in a
  throwaway repository (`tools/test_ci_scope.py`).

## What it means for the style-guide passes

The collections still to do under the style guide (Statistics, Abstract Algebra, Evolutionary Computation,
Artificial Intelligence and Anthropic Research) each run as a series of parts, one pull request per part. Today each part waits
about 25 minutes for its PR build. After the merge, it usually waits another 20 for the main build and 15 for a
deploy that can fail and need the owner's approval to rerun. After changes 1-4, a part waits about 10 minutes for its
PR build, then reaches the site through the store in about 25, with no deploy and nothing for the owner to approve
after the merge. The writing and review method does not change.

## Decisions (owner, 2026-12-29)

1. Main skips its tests when the PR build tested the same tree (change 3): **not yet.** Publishing does not wait for
   main's tests, so it would speed up only the merges that deploy, now few. If taken up later, accept a result only
   from a successful run of this workflow whose head repository is this one: on a public repository a fork's pull
   request can upload an artifact of the same name.
2. Build the package in CI on a disposable app, or a staging slot (change 4): **neither for now**, with the trigger
   above.
3. A private blob container for source copies (change 6): **yes, once the total size and each source's licence are
   confirmed.**
