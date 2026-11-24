# Content store design: review by Claude Fable 5.2 (2026-11-24)

Outside review of draft 6 of `docs/content-store-design.md`, run by the owner with extended reasoning and
pasted into the session; kept verbatim apart from this heading. What was adopted is recorded in the design's
review log (section 18 of draft 7).

---

I'll check the Azure and GitHub behaviours the design leans on first, since the document asks for sources, then give you the review.

**Verdict.** The core of draft 6 holds: a manifest read in one snapshot, immutable generations, content-addressed artifacts and a full-rebuild index are the right shape for 900 to 5,000 pages on B1. The problems are at the edges. The two git edges still replay where serving now reconciles, several stated contracts contradict each other, and code deploys are not covered. I would also reorder the migration so the content freeze ends much sooner.

## Findings that should change the draft

**1. The bridge cannot get past a refused commit (§11, Q5).** The draft says the fix is a new commit and the bridge resumes from the checkpoint. Resuming resubmits the refused commit first, and it is immutable, so it is refused again. Refusals will not only be validator bugs:
- Door checks consult store state (routes, aliases, ancestry) that CI cannot see.
- A commit that adds a shortcode and content using it reaches the bridge in seconds, but the code that accepts it deploys 25 to 40 minutes later.
- Every deploy restarts the site, so the bridge will see 5xx responses that are transient, not refusals.

The fix is to apply principle 3 to the bridge:
- Read the store's manifest, hash the tree at HEAD, and submit the difference as one changeset.
- Carry an `expected_checkpoint` that the publication transaction compares and swaps, so duplicates and overlapping runs are harmless.
- Retry on 5xx and timeouts; stop and alert only on 4xx.
- Run after the deploy job when a push touches code.
- Derive renames from the GUID lock file, never from git's rename detection.

The cost is that commits landing between two runs collapse into one revision. The phase B export can reconcile the same way if you choose current-content export; then nothing replays `publication_event`, and "gap-free" can relax to "monotonic".

**2. Change detection misses reviews and bibliography (§7.1, Q1).** The poll watches `seq` and `visibility_version`, but the manifest also carries `review_state_version` and `bibliography_identity_version`. A review-only change moves neither watched value, so test 6 cannot pass as specified. As far as I can tell, review records also have no way in after cutover: §6 has no review endpoint and the bridge carries only content. With about four ledger rows per page, reviews are your most frequent publication, and they would still need a deploy.

The fix is one row, `meta.store(state_token)`, set to `NEWID()` by every transaction that changes anything the manifest reads. Instances compare it for equality, not order.

**3. Redaction can be blocked by a failed build, and undone by a restore (§7.3 vs §10, Q4).**
- **Blocked.** Under all-or-nothing, an instance that cannot build keeps serving its current generation. If the pending change is a redaction of the current revision, the text stays live while the build is broken, because the visibility check uses the old generation's version. Suppress first, then rebuild: on a new visibility version, apply a request-time suppression set (page unavailable, filtered from search and snippets), then build.
- **Window.** Persist that set as a small blob written at redaction time and applied at every startup level. This closes most of the accepted window. It also removes the urgency from "delete every snapshot and write a new one", which can leave zero snapshots if the deletion runs first.
- **Undone.** Key the redaction ledger by `source_sha256` and refuse matching submissions at the door. Otherwise a database restore followed by the bridge republishing recreates the text under a new `revision_id` that the reapplied ledger does not match.
- **Phase A.** §10 item 5 points to §11, which covers only phase B. In phase A the text is in `main` by construction, and the bundled fallback still has it. This needs a written procedure: fix commit first, then redact, then decide on history rewriting, which also moves the bridge checkpoint.
- **Missing from the six effects.** The warehouse's derived passage rows; contributor-controlled text outside the body (title, summary, edit summary, `name_as_given`, slugs and aliases); and error text copied into `ops.apply_failure` and GitHub issues.

**4. The rendered-body key omits bibliography links (§7.4, §9.1, Q3).** §1 says each References entry gets a link to the work's page, and that link is inside the body. A work merge, or a new page that changes a grouping or a work-page association, changes those links on other pages with no source change. Either render entries with a placeholder keyed by the entry's hash and resolve it per request, like backlinks, or put each entry's resolved work in the key. Also check for any shortcode whose output depends on other pages.

**5. Hierarchy has two homes (§1, §5).** Frontmatter carries `topic`, `course` and `order`; the schema carries `parent_page_id`, `sort_order` and `move`/`reorder` events with no revision. A phase B `/move` leaves the stored source, the exported file and the level-4 fallback with stale frontmatter. I would make frontmatter the only home:
- A move is a new revision, and the columns are derived inside the publication transaction.
- Add a `body_sha256`, so a metadata-only revision does not orphan reviews tied to the full-file hash.

**6. Code deploys are not covered (§7.4, §9.3).** A deploy that changes the renderer, analyzer or encoder version invalidates every artifact of that kind and makes the newest snapshot incompatible. Startup then falls through to a rebuild from SQL on B1. You get 230 seconds by default, and at most 1,800, before App Service fails the start attempt. A full re-encode of about 94,000 passages at 5,000 pages will not fit in that. Three changes:
- Separate "can this code serve this snapshot" from "would this code produce these artifacts", so a new deploy serves the old generation while it rebuilds.
- Run the builder in CI against the live manifest as a deploy gate. This also catches a renderer change that makes an accepted revision unbuildable, which would otherwise leave nothing to activate.
- Derive the versions from a hash of the module source and pinned dependencies, or guard manual versions with a golden-corpus output hash.

## Simplifications (Q7)

- **One builder program.** Make it a pure function from (manifest, sources, cache directory) to a generation directory, run as a low-priority subprocess.
  - The server keeps the single vCPU for requests.
  - Rebuild memory goes back to the OS at exit. An in-process rebuild in CPython tends to ratchet resident memory through fragmentation, which is what test 21 would trip on.
  - The same program is the CI gate, the recovery path and, with an empty cache, the oracle.
- **Memoize instead of tracking dependencies.** Each reconcile, recompute every page's keys from the manifest plus a small per-revision extraction (outgoing slugs, reference entries, shortcodes), and build the misses.
  - At 5,000 pages this is cheap, and there is no affected set to get wrong. Dangling links that later resolve are handled without a reverse index.
  - Define keys over inputs (source hash, resolved link tuple, versions). "Fields as the analyzer sees them" requires doing the analysis to learn the key.
- **Make the bundle the cache.**
  - §9.2's bundle has no token records, so a restored instance can serve but its first publish needs thousands of small downloads or a full re-analysis. Add the token records and a passage-key index.
  - Per-artifact blob uploads can then go, along with their garbage collection and purge rules.
  - Do not store one file per passage vector; reuse rows from the previous generation's matrix by key.
- **Defer two things.** Refresh the warehouse nightly, since it shares 5 DTUs and the 10-second lock with publication. Leave redaction purge automation until the History endpoints ship.

## Sequencing

Step 3 already yields a git-authoritative site that reconciles. If the no-build Actions job uploads the manifest and changed files to a private blob and the instance reconciles from that, goal 1 is delivered before any SQL work. The manifest provider (file, blob, SQL) is the seam.

- **The freeze can end after step 3, not step 6.** Step 4's shadow validation needs SQL to follow a moving git anyway, so the bridge in shadow mode is the import, run incrementally.
- **Phase A rollback is cheaper than §14 says.** The bridge is the only writer, so git already holds everything; rolling back means switching the provider back. This holds only if owner API calls that bypass git are limited to redaction.

## Remaining questions

- **Q1.** Yes, this is the right model. One addition: the manifest and the sources are separate reads, so re-check the token before logging a build failure.
- **Q2.** Sound. The table is missing tag, browse and sitemap listings, and member titles and summaries. Check whether today's index includes member-list text on topic pages; moving it to request time would change rankings.
- **Q6.** Point-in-time restore gives you a copy that still contains the old epoch value. The new epoch therefore exists only if a runbook step sets it, and the equality token in finding 2 makes a missed step harmless. Address revisions publicly by `(page_uid, source_sha256)`, since ids minted after the restore point will be reissued differently. Add a table naming each authoritative table's second copy and its maximum loss.
- **Q8.** Yes, with four additions:
  - Keep today's Python-object index as the independent search oracle; a same-code oracle only proves incremental equals full.
  - Check that the model, the SQL manifest and a fold of `publication_event` agree. This is the only test of invariant 6.
  - Add fault rules: kill the builder, restore the database, deliver twice, restart from a snapshot.
  - Compare vectors by key or tolerance; do not assume onnxruntime output is byte-identical across machines.

## Platform behaviour I checked

- **Lock return codes.** A wait that ends in a grant comes back as 1, and every failure code is negative (−1 timeout, −2 cancelled, −3 deadlock victim, −999 bad call). So "success" must mean `>= 0`.
- **Isolation defaults.** Azure SQL Database ships with both row-versioning options switched on, while a stock SQL Server install has them off. Set both on the Express test database or the tests exercise different locking.
- **Restore.** Basic-tier databases get a one-week backup window. Azure hands you the recovered copy as a second database on the same server, so cutover means repointing the app.
- **Firewall.** An IP rule cannot tell your app from a neighbour's, because the outbound pool belongs to the whole deployment's worker family. Ticking "Allow Azure services" would widen access to other customers' subscriptions. Once SQL holds key hashes, consider managed-identity auth and a VNet rule; I did not verify which options B1 supports.
- **Bridge concurrency.** GitHub's default is to drop a waiting run when a newer one queues behind the run in progress. That is fine for a reconciling bridge. An opt-in `queue: max` setting added in May 2026 lifts the limit to as many as 100 waiting runs.
- **Export commits.** They will be invisible to push-triggered CI if the job authenticates with the built-in `GITHUB_TOKEN`. A `[skip ci]` marker covers the case where you switch to another token.
- **KaTeX.** The server-side sanitizer does not cover browser rendering. The settings that matter are `trust` (leave it false), `maxExpand` and `maxSize`. Published advisories show the expansion limit has been bypassed before, so pin and update the version.

## Measure before step 2

- **`/tmp` filesystem type** (`findmnt -T /tmp`). One community lab write-up places `/tmp` on the container's writable overlay layer, but I found no Microsoft statement. If it is tmpfs, memory-mapped files there are RAM.
- **Memory.** Read anonymous versus file-backed memory from the cgroup's `memory.stat`, not resident size alone; mapped index pages are reclaimable but still count as resident.
- **Database size.** About 34 KB per page, times 5,000 pages, times eight revisions, is roughly 1.4 GB before the warehouse copies. That is not "well inside 2 GB". Storing source compressed, with the hash over the canonical bytes, restores the margin.
- **Byte determinism.** Build the same generation twice and compare. Gzip headers, `.npz` zip entries and tar metadata can embed timestamps, which would make the divergent-instances check raise false alarms.
