# Content store design: review by Gemini (three rounds, 2026-11-24)

Outside review of `docs/content-store-design.md`, obtained by the owner and pasted into the session; kept
verbatim apart from headings. Round 1 reviewed draft 3; round 2 answered follow-up questions on draft 4; round 3 reviewed draft 7. What
was adopted is recorded in the design's review log (section 18).

## Round 1, on draft 3

### High-Level Assessment

The overall architecture—Azure SQL as the authoritative store, Blob Storage for derived artifacts, an immutable in-memory/mmap `Site` view swapped atomically, and Git as an export—is well-matched to your constraints. It solves the CI bottleneck cleanly and keeps the serving path decoupled from database and storage outages.

There are, however, **three subtle correctness bugs** in the current draft (SQL `IDENTITY` commit ordering, dense-search masking, and the Git bidirectional sync loop) and **one major complexity trap** (building a custom Lucene-style segmented index before you need it).

### Critical Bugs & Edge Cases

#### 1. SQL Server `IDENTITY` Gap / Out-of-Order Commit Bug (`content.publish_event`)

In Azure SQL, `IDENTITY` values are allocated *before* a transaction commits. If Transaction A allocates `seq = 100` and Transaction B allocates `seq = 101`, Transaction B can commit first. If the poller runs `WHERE seq > 99` at that instant, it sees `101`, applies it, and advances its watermark to `101`. When Transaction A commits `100` a millisecond later, the poller permanently skips it.

* **Fix:** Acquire an exclusive transaction-scoped application lock (`EXEC sp_getapplock @Resource = 'publish_event_seq', @LockMode = 'Exclusive', @LockOwner = 'Transaction'`) inside the publish transaction before inserting into `content.publish_event`. This serializes publishes (fine at your write volume) and guarantees `seq` commits strictly in order with no gaps.

#### 2. Poison-Pill Skip Breaks the Consistency Hash (Section 12)

Section 12 states that if a revision fails to apply, the instance records the error, skips it, and continues—*and* that a mismatch in the running hash of applied revision IDs triggers a reload from snapshot. Skipping a failed revision will immediately cause a hash mismatch, putting the instance into an infinite snapshot-reload loop.

* **Fix:** Hash the `seq` values *processed* (including quarantined/skipped events, tracked in a local dead-letter list) rather than only *applied* revision IDs, or halt polling on an apply failure and alert rather than silently skipping.

#### 3. Dense Search Missing a Passage Deletion Mask (Section 8)

Section 8 specifies a deletion mask for base *documents* in BM25F, and mentions adding delta passages to an in-memory array for dense search, but does not mention masking out the *old passages* of edited or retired pages in the base dense array. Without a passage-level deletion mask, an edited page's old passages will continue to rank in hybrid RRF search until the next base rebuild.

#### 4. Bidirectional Git Sync Loop (Section 10)

Having Git PRs publish to the API *and* a nightly job export back to `main` creates a classic sync loop:

* A PR merges to `main` (Commit A) → publish tool sends it to the store → nightly export sees a new revision and commits it *again* to `main` (Commit B), duplicating history.
* If the nightly export pushes to `main` while an agent has an open PR, it will trigger merge conflicts or stale merge bases.
* **Fix:** Either (a) have the nightly export skip revisions with `origin = 'git-pr'` (since they are already in `main`), or (b) **cleaner:** export to a dedicated `content-export` branch (or separate mirror repo) during the transition so the export never collides with PRs on `main`. Once all authoring moves to the API, you can switch the export target if desired.

### Direct Answers to Section 13 Questions

#### 1. Store as truth vs. Git as truth

**Option A is the right call.** Once you want zero-CI publishing and eventual external/agent contributors, Git-as-truth forces you to either give the web app repo write access or run CI on every edit. Making Git a nightly export loses nothing important—you still get readable diffs, offline backups, and full history—as long as you avoid the sync loop noted above.

#### 2. Exact BM25F over segments

The statistics correction in Section 8 is **almost complete, but misses three things**:

1. **Ghost terms in spelling & prefix expansion:** If a term only existed in a masked base document, its corrected `df` is `0`. Your bigram spelling index and prefix expander must filter out terms where `corrected_df == 0`, or they will suggest/expand to terms that return zero documents.
2. **Deterministic tie-breaking:** Editing a page moves it from `base` (old internal `doc_id`) to `delta` (new `doc_id`). If two documents tie on BM25F or RRF score, tie-breaking must use a stable key (`page_id` or `slug`), never the internal segment `doc_id`, or the parity test will fail.
3. **Title bonus & phrase checks:** These are per-document and unaffected by segmentation, provided the delta segment uses the exact same tokenization, stop-word position logic, and field-weight constants.

#### 3. Dependency tracking (Affected Set)

Section 7 covers most of it, but wikis commonly miss:

* **Slug renames:** If Page P is renamed (`old-slug` → `new-slug`), pages linking to `[[old-slug]]` should be re-rendered so their `href` points directly to `/new-slug` rather than bouncing through an alias redirect.
* **Backlinks ("What links here") & tag/category counts:** If rendered into pages or API responses, these depend on inbound links and tags of other pages.
* **Bibliography metadata drift:** If Page A and Page B cite the same work, and an edit to Page A changes the work's canonical title or grouping, Page B's rendered reference link text may change.

#### 4. Where the base rebuild runs

**Run it in a scheduled GitHub Actions job** (nightly, plus an optional `workflow_dispatch` trigger if the delta exceeds 200 pages).

* *Not in-process on B1:* 1 vCPU and 1.75 GB RAM leaves no headroom for a rebuild without starving live requests or risking an OOM kill.
* *Not on your workstation:* Violates the "no regular hand-holding" constraint; if the machine is off or asleep, snapshots go stale.

#### 5. Polling every 30 seconds on 5-DTU Azure SQL

**Acceptable.** One indexed `SELECT TOP 100 ... WHERE seq > @seq` every 30 seconds is 2 queries/minute—well under 1% of 5 DTUs. Since Azure SQL Basic does not auto-pause, polling adds no cost. Combining 30-second polling with an immediate local trigger on `POST /api/revisions` is much simpler and more reliable than adding pub/sub or webhooks.

#### 6. Memory mapping on App Service Linux (B1)

* **Never mmap on `/home`.** It is an Azure Files SMB/CIFS network share; `mmap` there will be slow and prone to stale file handle errors.
* **Use `/tmp` (local container disk).** It supports `mmap` natively and is fast, with several GB available on B1. Treat it as **ephemeral**—it is wiped on restarts, deploys, and host moves, which fits your cold-start-from-Blob-Storage design.

#### 7. The transition path

See **Critical Bug #4** above. The transition is safe *only* if the nightly export does not write back to `main` while PRs are still merging to `main`. Export to a separate branch during the transition, or skip `origin = 'git-pr'` revisions in the exporter.

#### 8. Simplicity: What can be deferred?

**The custom segmented BM25F index (Section 8) is the biggest complexity risk in this document.**
At 890 pages (and even 5,000 pages), your 240 MB index memory is a *Python object overhead* problem, not a scale problem. Before building a Lucene-style base + delta + deletion-mask + forward-index engine:

* **Consider a simpler Step 2/3:** Store each page's *pre-tokenized* term lists/positions in a compact format (e.g., SQLite or flat binary). On a publish, update that one page's tokenized record, and rebuild the flat numpy index arrays in memory. At 1,000–5,000 pages, rebuilding flat arrays from pre-tokenized data takes a few seconds, guarantees 100% exact BM25F/spelling/prefix parity with zero deletion-mask math, and cuts your implementation and testing surface in half.
* If profiling shows a full array rebuild takes too long (>5s) or spikes RAM too high on B1, *then* add the delta segment.

#### 9. What is missing for later steps (Identity, Moderation, History)

Four small schema/API additions now will prevent painful migrations later:

1. **Separate `identity.api_key` table:** Storing `key_hash` directly on `identity.contributor` prevents zero-downtime key rotation and multi-key agents. A 1-to-many `api_key` table (with `created_at`, `revoked_at`, `last_used_at`) is trivial to add now.
2. **Revision redaction (for public wiki safety):** "History is never rewritten" works until an external user submits spam, PII, or copyrighted text. Add `visibility varchar(10) DEFAULT 'public'` (e.g., `public` | `redacted`) and `redacted_reason` to `page_revision` so moderators can hide content from the API, History tab, and Git export without breaking foreign keys or `seq`.
3. **Idempotency keys on `POST /api/revisions`:** AI agents retry on network timeouts. Supporting an `Idempotency-Key` header prevents duplicate `pending` revisions or false `409` conflicts on retry.
4. **Contributor status:** Add `status` (`active` | `suspended`) to `identity.contributor` separate from `retired_at` so you can temporarily freeze a misbehaving agent or account.

### Concrete Changes to Adopt

* Add `sp_getapplock` (or a locked sequence row) to the publish transaction to prevent out-of-order `IDENTITY` commits.
* Add a passage-level deletion mask to dense search (if keeping segments), filter `corrected_df == 0` in spelling/prefix expansion, and tie-break by `page_id`.
* Decouple the nightly Git export from `main` during the PR transition (use a separate branch or skip `git-pr` revisions).
* Target `/tmp` (never `/home`) for local mmap files and treat it as ephemeral.
* Run base rebuilds in a scheduled GitHub Actions job, not in-process on B1.
* Add `identity.api_key`, `page_revision.visibility`, and `Idempotency-Key` support to the initial schema/API.

## Round 2, answers to follow-up questions on draft 4

### 1. Exporting to `main` vs. a Separate Branch

Keeping the export on `main` is safe during the transition because every revision has `origin = 'git-pr'` and is skipped—the exporter is effectively a no-op until API-origin revisions begin.

Once `origin = 'api'` revisions exist alongside open PRs, there are two small races to handle:

* **Push race:** If a PR merges to `main` during the few seconds the nightly export is committing and pushing, the exporter's `git push` will be rejected as non-fast-forward. Have the exporter run `git pull --rebase` and retry the push (up to 3 times).
* **Stale PR base:** If an API edit changes a page while a PR touching that same page is open, your PR check catches it—just make sure the PR check compares against the store's current `content_sha256` via the API, not just `main`, so it catches edits made *before* the nightly export runs.

### 2. Stop-and-Retry vs. Skipping

**Stop-and-retry with central quarantine is the right trade for a one-owner site.** Automatic quarantine is dangerous here: if a code bug breaks `apply()` for every revision, auto-quarantine would silently skip every publish while you sleep and advance `seq` as if nothing happened.

Two additions will make this design much safer:

1. **Add an alert channel.** Without a notification (e.g., a webhook to Discord/Slack, an email, or an automated GitHub Issue created when `content.apply_failure` records a new `(seq)`), a 1-day freeze can quietly become a 2-week freeze.
2. **Fix a subtle recovery trap in Section 7:** Draft 4 says *"a moderator fixes it by publishing a corrected revision or redacting the bad one; the stuck instance then applies both and moves on."* If `seq = 50` fails to render and the fix is at `seq = 51`, applying events sequentially will still choke on `seq = 50`. Either:
   * **Coalesce events per `page_id` within a batch** so the instance only renders/tokenizes the *latest* revision of that page in the batch (so `51` supersedes `50`), **or**
   * Require the moderator to also insert a `content.quarantine` row for `seq = 50`.

### 3. Full Array Rebuild: Estimates & Pitfalls

At 900 pages (~1.7M posting integers = ~6.8 MB as `int32`) and 5,000 pages (~9.5M integers = ~38 MB as `int32`):

| Metric | 900 pages | 5,000 pages |
| --- | --- | --- |
| **Rebuild time (1 vCPU, vectorized numpy)** | ~0.3 – 1.5 s | ~2 – 6 s |
| **Final array size on `/tmp` (mmap)** | ~15 – 30 MB | ~80 – 150 MB |
| **Transient peak RAM during rebuild** | ~50 – 80 MB | ~250 – 400 MB |

**Implementation pitfalls to avoid:**

* **No JSON token records:** Parsing JSON for 5,000 pages on every publish will dominate rebuild time and spike RAM. Store per-page token records as compact binary buffers (e.g., `.npz`, raw `int32` structs, or msgpack).
* **No ragged arrays for positions:** Use CSR-style (Compressed Sparse Row) flat arrays—one contiguous `int32` array for all delta-coded positions, plus an `int32`/`int64` `pos_offsets` array of length `num_postings + 1`.
* **Avoid per-rebuild string-to-ID hashing:** If token records store raw term strings, building the global term dictionary across 5,000 pages in Python dicts will be the bottleneck. Maintain a persistent global vocabulary (assigning stable `term_id` integers when a page is tokenized) so the rebuild only concatenates and sorts integer arrays (`np.concatenate` + `np.argsort` or counting-sort via `np.bincount`/`np.cumsum`).
* **Bigram spelling index:** Build it only from the *active vocabulary* (terms with `df > 0`), which is ~50k–150k unique terms—not the 9.5M postings. This takes well under 100 ms.

### 4. The `/tmp` Claim on App Service Linux B1

To be transparent: I don't have live web access here to cite the exact Azure documentation URL, and **"several GB" should be verified on your live instance rather than assumed.**

What is standard for Azure App Service Linux (Docker-based):

* `/tmp` lives on the container's local ephemeral writable layer (separate from `/home`, which is Azure Files SMB) and is wiped on restarts, deploys, and host moves.
* B1 plans provide a local container disk quota (historically ~10 GB total shared with the OS/container image), so the free space in `/tmp` depends on your image size. **Verify it directly** by running `df -h /tmp` via SSH/Kudu on your B1 instance.
* **Shared across workers:** Yes—all gunicorn workers inside the same container share `/tmp`. With 1 worker today there is no contention; if you ever add workers, write to unique temp directories and swap atomically so workers don't clobber each other.
* **When `/tmp` fills:** Writes fail with `ENOSPC`. If the container's writable layer fills completely, the app crashes and App Service may recycle the container. Always delete the previous array directory immediately after swapping the `Site` view, and clean up orphaned temp directories on startup.

### 5. `sp_getapplock` + `MAX(seq) + 1` on Azure SQL Basic

* **Deadlock / lock-escalation risk:** Negligible. `sp_getapplock` only serializes *writers* on a logical resource name (`'publish'`). Polling readers (`SELECT TOP 100 ... WHERE seq > @seq ORDER BY seq`) do not acquire the applock.
* **`READ COMMITTED SNAPSHOT` (RCSI):** Yes, it matters—and **Azure SQL Database enables RCSI by default**. Under RCSI, readers read the last committed row version and never block on or deadlock with an in-flight publish transaction. (Verify `is_read_committed_snapshot_on = 1` in `sys.databases` during migration.)
* **Two small T-SQL details:**
  1. Handle an empty table with `ISNULL(MAX(seq), 0) + 1`.
  2. Make `seq` the clustered primary key so `MAX(seq)` is an instant single-page seek rather than a table scan.

### 6. The Firewall Gap & Snapshot Generation

Reading the store through the site's authenticated API is **completely sound for the nightly Git export** (it only fetches newly published revisions—small payloads, minimal load).

For **snapshots**, however, having GitHub Actions fetch all pages and re-run the analyzer/MiniLM encoder duplicates work your App Service instance *already did*:

* Because your running instance already writes per-revision rendered HTML, token records, and passage vectors to Blob Storage as it applies events, **the snapshot is mostly just a JSON manifest** pointing to the current blob hashes plus the serialized bibliography state.
* **Simpler pattern:** Have the running site itself write `snapshots/<seq>.json` and update `snapshots/current.json` to Blob Storage once a day (or every N events) when idle. Writing a manifest takes milliseconds and ~1 MB of RAM—no CPU/RAM spike on B1—and eliminates the entire snapshot-building GitHub Actions job.

### 7. Redaction After Export

A **1-day export lag** plus manual history rewriting (`git filter-repo` + force push) as a break-glass exception is **acceptable and pragmatic**.

* For spam and accidental bad edits, moderation + a 1-day lag catches almost everything.
* For PII or legal takedowns, even a 7-day lag won't guarantee you catch a report that arrives a month later—so you will always need the manual rewrite escape hatch regardless.
* Excluding new contributors from export adds state and edge cases to the exporter for very little benefit, since new contributors are already gated by moderation before publishing.

## Round 3, on draft 7

Draft 7 is a major step forward. Moving to state reconciliation everywhere, memoized keys, a single pure-function builder process, bundles-as-cache, and the manifest-provider seam (delivering no-build publishing at step 4) eliminates almost all of the operational complexity from earlier drafts.

There is **one real design bug** in Draft 7 (unordered `state_token` vs. bundle ordering), **one GitHub Actions assumption to correct**, and a few practical details to tighten.

### Real Bugs & Missing Details

#### 1. `state_token = NEWID()` breaks "newer-only" bundle writes (Sections 5 & 9.2)

Section 9.2 states that `bundles/current.json` is updated *"only if the new bundle's generation is newer in the same epoch"*. However, Section 5 defines `state_token` as `NEWID()` (a random UUID). Random UUIDs have no ordering—if the deploy gate and the running instance both build bundles in the same epoch, neither can tell which `state_token` is newer.

* **Fix:** Replace `state_token uniqueidentifier` with a monotonic `state_version bigint` incremented by 1 inside the `publication` applock on every state-changing transaction. You keep exact equality checks *and* get a strict ordering (`new.state_version > old.state_version`) within each `store_epoch`.

#### 2. GitHub Actions concurrency is not enabled by default (Section 11)

Section 11 states *"GitHub's default concurrency drops a waiting run when a newer one queues behind a running one."* By default, GitHub Actions runs push workflows in parallel without a concurrency group.

* **Fix:** Explicitly add a `concurrency:` block to the bridge workflow YAML with `cancel-in-progress: false` (so an in-flight API call isn't killed mid-request, while only the latest queued run is kept). Verify in the GitHub Actions docs under "Using concurrency" or by pushing two commits back-to-back in a test repo.

#### 3. Double MiniLM RAM footprint in the builder subprocess (Section 9.1)

Because the serving process loads MiniLM (`onnxruntime`, ~100 MB anonymous RAM per Appendix A) to encode user search queries, spawning the builder subprocess will load a *second* copy of MiniLM (~100 MB) plus a second Python runtime (~40 MB) inside the same 1.75 GB container cgroup.

* **Fix:** **Lazy-load MiniLM in the builder**—only initialize the encoder if there is at least one uncached passage key. Reconciles triggered by reviews, renames, retirements, or metadata-only edits will then never pay the ~100 MB encoder overhead.

#### 4. Cache headers on redacted responses (Section 10)

The list of touched data for redaction is thorough, but if HTML pages or `/api/page/<slug>` send long-lived `Cache-Control` headers, downstream caches or proxies can continue serving redacted text. Keep `Cache-Control` short (or `no-cache` with `ETag` keyed by `X-Content-Generation`) on content endpoints.

### Answers to Section 16 Questions

#### 1. Memoized keys (7.3)

**Complete and cheap enough.** Recomputing a few hundred thousand hashes at 5,000 pages will take tens of milliseconds in Python.

* **One key input to verify:** Confirm whether a page's *own* canonical slug (or `page_uid`) ever enters its rendered body HTML (e.g., self-referencing anchors, relative asset URLs, or footnote IDs). If it does, include the page's own canonical slug in the rendered body key; otherwise a rename of a page won't invalidate its own body.

#### 2. The builder as a separate process on App Service (9.1)

The design is sound—returning heap memory to the OS on exit is a real win on a 1.75 GB plan. Two things to measure directly on your B1 container before step 2:

* **Cgroup memory accounting:** Both gunicorn and the builder share the same cgroup limit. Measure `memory.current` and `memory.stat` (`anon` vs `file`) during a concurrent query load + builder run (especially when MiniLM is loaded in both processes).
* **Process limits & `nice`:** Check `ulimit -u` (max processes) and confirm `nice -n 10` is permitted inside the container (unprivileged users can always lower priority with positive `nice` values, so this should work, but verify in SSH/Kudu).

#### 3. Code deploys (9.3)

Splitting **format version** (can I read this?) from **production version** (would I produce this?) with the CI deploy gate is very clean and solves the App Service startup timeout problem. Even if a content publish happens *while* the deploy gate is running, the new code starts immediately from the gate's bundle and reconciles the delta in the background.

#### 4. Suppression first (Section 10)

The remaining window (restarting while *both* Blob Storage and SQL are unreachable) is completely acceptable for a one-owner site, especially since old-revision endpoints fail closed. Aside from HTTP `Cache-Control` headers (noted above), the list of touched data is complete.

#### 5. The reconciling bridge (Section 11)

The compare-and-swap on `expected_checkpoint` against `HEAD` is solid and cannot lose or duplicate changes once the workflow has an explicit `concurrency:` group (`cancel-in-progress: false`).

* **One edge case:** When multiple commits collapse into a single bridge run, make sure the credit extraction collects trailers from *all* commits in `expected_checkpoint..HEAD` that touched a given file, not just `HEAD`'s commit message.

#### 6. The blob provider (Step 4)

**Yes—this is the single best addition in Draft 7.** It delivers Goal 1 (no-build publishing) and unblocks new content weeks earlier, while keeping Git as the sole authority and avoiding any premature SQL risk.

#### 7. Simplicity: what can still be dropped?

* **Drop `state_token` (UUID) in favor of `state_version` (bigint):** Simpler *and* fixes the bundle ordering bug.
* **Keep the `publication_event` fold oracle lightweight:** Since nothing in production replays `publication_event`, don't let the fold logic grow into a second production codebase—keep it strictly as a small test helper.
* Everything else in Draft 7 earns its keep.
