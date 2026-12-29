# The pipeline redesign

Draft 1, 2026-12-29. The third item in the owner's order of work (2026-12-25: go public, apply the style guide, then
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

Cheapest and safest first. Each ships as its own pull request with its before-and-after numbers.

### 1. Deploy rules (`tools/deploy_needed.py`)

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

A figure is served from blob storage while `app/static/wiki/blob-manifest.json` holds its current hash, and it is
already uploaded before its pull request (`tools/storage/sync_static.py`). The deploy carries one small JSON file
and the SVGs, which are only the fallback copies. If the manifest is published with the content state and
`app/static_media.py` reads it from the active generation, a figure-only change no longer needs a deploy. The
content state already includes a digest of the wiki static files, so a figure change already makes a new state; the
change is to carry the manifest itself, and to fall back to blob for a new figure the deployed `/static` lacks.

Open question for the build: what a page serves for a figure that is in the published manifest but not yet in the
blob container (refuse the state, as the CI smoke test refuses a missing file, is the likely answer).
Compatibility: a new published file means raising `COMPATIBILITY` once.

### 3. Continuous integration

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
  exists, main skips the tests and goes to the deploy decision; otherwise main runs everything, as now. This
  changes what is tested where, so it waits for the owner's view (decision 1).

### 4. Deploy safety

- **Retry once, then probe.** Both kinds of Azure-side failure seen so far (Oryx creating the virtual environment,
  OneDeploy failing to read the runtime) succeeded on a plain rerun, which needed the owner's approval each time. The
  deploy step retries once after a minute. Then a probe waits up to 10 minutes for `/api/version` to report the
  deployed commit and for `/` and one page to answer 200, and fails loudly if they do not.
- **Later, the owner's call (decision 2):** build the package in CI (with `SCM_DO_BUILD_DURING_DEPLOYMENT=false`)
  so Oryx never builds into the live `wwwroot`, or deploy to a staging slot and swap (needs plan S1, which costs
  money). A failure partway through today's Oryx build leaves no site at all, not the old one (2026-12-27). Building
  in CI changes how App Service starts the app, so it needs a trial on a disposable app first, given the one-worker
  memory limit.

### 5. Publishing

- **The snapshot is on the critical path.** `publish.py` builds the warehouse snapshot (about 9 of its 10 minutes)
  before it moves the pointer, so every content change reaches the site 9 minutes later than it could. Two options,
  to be measured first: cache the per-page history between runs, so only changed pages are parsed again; or move the
  pointer first and publish the snapshot after, as a second pointer write. The second changes the store's protocol
  (`warehouse_sha256` in the pointer) and needs its own review.
- **Two merges a few seconds apart** ran two full publishes (2026-12-26). Cancelling the older run is safe only if a
  run cut short leaves nothing a later run trips over (orphan objects are harmless; a manifest the pointer never
  names is never read). Check that, then set `cancel-in-progress: true`.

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

As a pipeline component it reuses what exists: the store's blob access for the copies, the staleness job's issue
pattern for alerts.

### 7. Checks found in content work

- **Figures that drop values.** A histogram with a fixed range silently drops values outside it; one Data Science
  figure hid 357 (part 4). An audit of 47 histograms found 3 more drops that no caption states. A helper in
  `tools/figures/wikifig.py` that counts the values a histogram drops and refuses to draw unless the script declares
  that count turns this into a check at the point where the figure is made. CI cannot see it, because figures are
  built locally.

## What it means for the style-guide passes

The collections still to do under the style guide (Statistics, Abstract Algebra, Evolutionary Computation,
Artificial Intelligence and Anthropic Research) each run as a series of parts, one pull request per part. Today each part waits
about 25 minutes for its PR build. After the merge, it usually waits another 20 for the main build and 15 for a
deploy that can fail and need the owner's approval to rerun. After changes 1-4, a part waits about 10 minutes for its
PR build, then reaches the site through the store in about 25, with no deploy and nothing for the owner to approve
after the merge. The writing and review method does not change.

## Decisions for the owner

1. Change 3's last item: may main skip its tests when the PR build tested the same tree?
2. Change 4's later item: try building the package in CI on a disposable app, or a staging slot (paid), or neither
   for now?
3. Change 6: a private blob container for the source copies. Its size is counted from the files the scripts read
   before this is asked in earnest.
